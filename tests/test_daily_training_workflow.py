"""Static and unit tests for the daily training Actions workflow."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import scripts.train_horizon_bundles as trainer


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "daily_training.yml"
METRICS = {
    "aqi",
    "temperature",
    "precipitation",
    "rain_probability",
    "humidity",
    "uv_index",
    "wind_speed",
    "wind_direction",
}


def _workflow_text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _workflow():
    return yaml.safe_load(_workflow_text())


def test_daily_training_workflow_has_only_manual_trigger():
    text = _workflow_text()

    assert "workflow_dispatch:" in text
    assert "schedule:" not in text
    assert "cron:" not in text


def test_daily_training_workflow_contains_exact_metric_matrix():
    workflow = _workflow()
    train = workflow["jobs"]["train"]

    assert set(train["strategy"]["matrix"]["metric"]) == METRICS
    assert train["strategy"]["max-parallel"] == 1
    assert workflow["permissions"]["contents"] == "read"


def test_prepare_job_exports_sources_once_and_uploads_manifest():
    jobs = _workflow()["jobs"]
    prepare = jobs["prepare-sources"]
    text = _workflow_text()

    assert prepare["runs-on"] == "ubuntu-latest"
    assert prepare["timeout-minutes"] == 180
    assert text.count("-m scripts.export_hopsworks_training_sources") == 1
    assert "hopsworks_sources.pkl.manifest.json" in text
    assert "name: agentweather-hopsworks-training-sources" in text
    assert "uses: actions/upload-artifact@v4" in text


def test_train_job_depends_on_preparation_and_uses_downloaded_export():
    train = _workflow()["jobs"]["train"]
    text = _workflow_text()

    assert train["needs"] == "prepare-sources"
    assert "uses: actions/download-artifact@v4" in text
    assert "name: agentweather-hopsworks-training-sources" in text
    assert (
        '--hopsworks-export-path "prepared-sources/hopsworks_sources.pkl"'
        in text
    )
    assert text.count("-m scripts.export_hopsworks_training_sources") == 1


def test_train_matrix_does_not_receive_hopsworks_secrets():
    workflow = _workflow()
    prepare = workflow["jobs"]["prepare-sources"]
    train = workflow["jobs"]["train"]

    def env_text(job):
        return json.dumps(job, sort_keys=True)

    prepare_text = env_text(prepare)
    train_text = env_text(train)
    for secret in (
        "HOPSWORKS_HOST",
        "HOPSWORKS_PROJECT",
        "HOPSWORKS_API_KEY",
    ):
        assert secret in prepare_text
        assert secret not in train_text


def test_matrix_limits_and_timeout_are_preserved():
    train = _workflow()["jobs"]["train"]

    assert train["strategy"]["max-parallel"] == 1
    assert train["strategy"]["fail-fast"] is False
    assert train["timeout-minutes"] == 180


def test_daily_training_command_has_safe_flags_and_all_horizons():
    text = _workflow_text()

    assert 'scripts.train_horizon_bundles' in text
    assert '--metric "${{ matrix.metric }}"' in text
    assert "--source hopsworks" in text
    assert "--execute" in text
    assert "--report-dir" in text
    assert "--save-bundles" not in text
    assert "--lead " not in text
    assert "register" not in text.lower()
    assert "promot" not in text.lower()


def test_reports_are_uploaded_even_after_failure():
    workflow = _workflow()
    train = workflow["jobs"]["train"]
    report_steps = [
        step
        for step in train["steps"]
        if step.get("uses") == "actions/upload-artifact@v4"
    ]

    assert len(report_steps) == 1
    assert report_steps[0]["if"] == "always()"
    assert report_steps[0]["with"]["name"] == (
        "daily-training-${{ matrix.metric }}"
    )


def test_hopsworks_worker_uses_current_interpreter_without_windows_venv(
    monkeypatch,
    tmp_path,
):
    from src.storage import hopsworks_checkpoint_sink

    monkeypatch.setattr(
        hopsworks_checkpoint_sink,
        "HOPSWORKS_PYTHON",
        tmp_path / "missing" / "python.exe",
    )
    assert trainer._hopsworks_worker_python() == Path(sys.executable).resolve()


def test_hopsworks_worker_preserves_existing_windows_interpreter(
    monkeypatch,
    tmp_path,
):
    from src.storage import hopsworks_checkpoint_sink

    existing = tmp_path / "python.exe"
    existing.write_text("", encoding="utf-8")
    monkeypatch.setattr(
        hopsworks_checkpoint_sink,
        "HOPSWORKS_PYTHON",
        existing,
    )

    assert trainer._hopsworks_worker_python() == existing


def test_hopsworks_source_load_invokes_selected_current_interpreter(
    monkeypatch,
    tmp_path,
):
    current = tmp_path / "current-python.exe"
    current.write_text("", encoding="utf-8")
    captured = {}

    monkeypatch.setattr(trainer, "_hopsworks_worker_python", lambda: current)
    worker = tmp_path / "worker.py"
    worker.write_text("", encoding="utf-8")
    monkeypatch.setattr(trainer, "HOPSWORKS_SOURCE_WORKER", worker)
    monkeypatch.setattr(
        trainer,
        "_validate_hopsworks_frames",
        lambda frames: trainer.TrainingSources(
            weather=frames["weather"],
            aqi=frames["aqi"],
            uv=frames["uv"],
        ),
    )

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["timeout"] = kwargs["timeout"]
        import pandas as pd
        with open(command[-1], "wb") as handle:
            import pickle
            pickle.dump(
                {
                    "weather": pd.DataFrame({"timestamp_utc": [1]}),
                    "aqi": pd.DataFrame({"timestamp_utc": [1]}),
                    "uv": pd.DataFrame({"timestamp_utc": [1]}),
                },
                handle,
            )
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps({
                "ok": True,
                "result": {
                    "operation": "export",
                    "status": "written",
                },
            }),
            stderr="",
        )

    monkeypatch.setattr(trainer.subprocess, "run", fake_run)

    sources = trainer._load_hopsworks_sources()

    assert captured["command"][0] == str(current)
    assert captured["timeout"] == 180
    assert len(sources.weather) == 1


def test_training_dependencies_are_explicitly_pinned():
    text = (ROOT / "requirements-hopsworks.txt").read_text()

    assert "hopsworks[python]==5.2.5" in text
    assert "tensorflow==2.22.0" in text
    assert "keras==3.16.0" in text
    assert "scikit-learn==1.7.2" in text
    assert "statsmodels==0.14.5" in text
    assert "pyarrow==26.0.1" in text
