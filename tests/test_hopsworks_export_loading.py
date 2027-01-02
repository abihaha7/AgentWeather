"""Trusted pre-exported Hopsworks source loading tests."""

from __future__ import annotations

import argparse
import builtins
import hashlib
import json
import pickle
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

import scripts.train_horizon_bundles as trainer
from src.features.training_adapter import load_training_sources


@pytest.fixture(scope="module")
def sources():
    return load_training_sources()


def _write_export(tmp_path, frames):
    path = tmp_path / "hopsworks_sources.pkl"
    with path.open("wb") as stream:
        pickle.dump(frames, stream, protocol=pickle.HIGHEST_PROTOCOL)
    manifest = path.with_name(path.name + ".manifest.json")
    manifest.write_text(
        json.dumps({"sha256": hashlib.sha256(path.read_bytes()).hexdigest()}),
        encoding="utf-8",
    )
    return path


def _frames(sources):
    return {
        "weather": sources.weather.copy(),
        "aqi": sources.aqi.copy(),
        "uv": sources.uv.copy(),
    }


def test_external_export_bypasses_worker(
    monkeypatch,
    tmp_path,
    sources,
):
    path = _write_export(tmp_path, _frames(sources))
    original_import = builtins.__import__

    def reject_checkpoint_sink(name, *args, **kwargs):
        if name == "src.storage.hopsworks_checkpoint_sink":
            pytest.fail("checkpoint sink imported for external export")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", reject_checkpoint_sink)
    monkeypatch.setattr(
        trainer.subprocess,
        "run",
        lambda *args, **kwargs: pytest.fail("worker was called"),
    )

    loaded = trainer._load_hopsworks_sources(path)

    pd.testing.assert_frame_equal(loaded.weather, sources.weather)
    pd.testing.assert_frame_equal(loaded.aqi, sources.aqi)
    pd.testing.assert_frame_equal(loaded.uv, sources.uv)


def test_existing_worker_path_still_exports(monkeypatch, tmp_path, sources):
    worker = tmp_path / "export.py"
    worker.write_text("", encoding="utf-8")
    python = tmp_path / "python.exe"
    python.write_text("", encoding="utf-8")
    monkeypatch.setattr(trainer, "HOPSWORKS_SOURCE_WORKER", worker)
    monkeypatch.setattr(trainer, "_hopsworks_worker_python", lambda: python)
    called = {}
    from src.storage import hopsworks_checkpoint_sink

    expected_timeout = hopsworks_checkpoint_sink.WORKER_TIMEOUT_SECONDS

    def fake_run(command, **kwargs):
        called["command"] = command
        called["timeout"] = kwargs["timeout"]
        with open(command[-1], "wb") as stream:
            pickle.dump(
                _frames(sources),
                stream,
                protocol=pickle.HIGHEST_PROTOCOL,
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

    loaded = trainer._load_hopsworks_sources()

    assert called["command"][0] == str(python)
    assert called["timeout"] == expected_timeout == 180
    pd.testing.assert_frame_equal(loaded.weather, sources.weather)


def test_missing_file_and_manifest(tmp_path, sources):
    with pytest.raises(FileNotFoundError, match="export not found"):
        trainer._load_hopsworks_export(tmp_path / "missing.pkl")

    path = tmp_path / "no-manifest.pkl"
    path.write_bytes(pickle.dumps(_frames(sources)))
    with pytest.raises(FileNotFoundError, match="manifest not found"):
        trainer._load_hopsworks_export(path)


def test_checksum_verified_before_unpickle(monkeypatch, tmp_path, sources):
    path = _write_export(tmp_path, _frames(sources))
    manifest = path.with_name(path.name + ".manifest.json")
    manifest.write_text(json.dumps({"sha256": "0" * 64}), encoding="utf-8")
    monkeypatch.setattr(
        trainer.pickle,
        "load",
        lambda stream: pytest.fail("pickle.load called before checksum"),
    )

    with pytest.raises(ValueError, match="checksum"):
        trainer._load_hopsworks_export(path)


def test_invalid_manifest_checksum(tmp_path, sources):
    path = _write_export(tmp_path, _frames(sources))
    manifest = path.with_name(path.name + ".manifest.json")
    manifest.write_text(json.dumps({"sha256": "not-a-hash"}), encoding="utf-8")

    with pytest.raises(ValueError, match="sha256 is invalid"):
        trainer._load_hopsworks_export(path)


def test_invalid_pickle_and_wrong_top_level_type(tmp_path, sources):
    invalid = tmp_path / "invalid.pkl"
    invalid.write_bytes(b"not-a-pickle")
    invalid_manifest = invalid.with_name(invalid.name + ".manifest.json")
    invalid_manifest.write_text(
        json.dumps({"sha256": hashlib.sha256(invalid.read_bytes()).hexdigest()}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="pickle is invalid"):
        trainer._load_hopsworks_export(invalid)

    wrong = _write_export(tmp_path, list(_frames(sources)))
    with pytest.raises(ValueError, match="exactly weather, aqi and uv"):
        trainer._load_hopsworks_export(wrong)


@pytest.mark.parametrize(
    "mutation",
    [
        lambda frames: frames.pop("uv"),
        lambda frames: frames.__setitem__("extra", frames["uv"]),
    ],
    ids=["missing-key", "extra-key"],
)
def test_export_rejects_wrong_keys(tmp_path, sources, mutation):
    frames = _frames(sources)
    mutation(frames)

    with pytest.raises(ValueError, match="exactly weather, aqi and uv"):
        trainer._load_hopsworks_export(
            _write_export(tmp_path, frames)
        )


@pytest.mark.parametrize(
    ("mutation", "match"),
    [
        (lambda frames: frames.__setitem__("uv", []), "nonempty DataFrame"),
        (
            lambda frames: frames.__setitem__("uv", frames["uv"].iloc[:0]),
            "nonempty DataFrame",
        ),
        (
            lambda frames: frames["uv"].__setattr__(
                "columns",
                ["timestamp_utc"] * len(frames["uv"].columns),
            ),
            "columns must be unique",
        ),
        (
            lambda frames: frames.__setitem__(
                "uv",
                frames["uv"].drop(columns=["timestamp_utc"]),
            ),
            "missing timestamp_utc",
        ),
    ],
    ids=["not-dataframe", "empty", "duplicate-columns", "missing-time"],
)
def test_export_rejects_invalid_frames(
    tmp_path,
    sources,
    mutation,
    match,
):
    frames = _frames(sources)
    mutation(frames)

    with pytest.raises(ValueError, match=match):
        trainer._load_hopsworks_export(
            _write_export(tmp_path, frames)
        )


@pytest.mark.parametrize(
    ("mutation", "match"),
    [
        (
            lambda frame: frame.__setitem__(
                "timestamp_utc",
                frame["timestamp_utc"].dt.tz_localize(None),
            ),
            "timezone-aware UTC",
        ),
        (
            lambda frame: frame.__setitem__(
                "timestamp_utc",
                frame["timestamp_utc"].dt.tz_convert("Europe/London"),
            ),
            "timezone-aware UTC",
        ),
        (
            lambda frame: frame.__setitem__(
                "timestamp_utc",
                frame["timestamp_utc"].to_list()[::-1],
            ),
            "ordered",
        ),
        (
            lambda frame: frame.__setitem__(
                "timestamp_utc",
                frame["timestamp_utc"].to_list()[:10]
                + [frame["timestamp_utc"].iloc[9]]
                + frame["timestamp_utc"].to_list()[11:],
            ),
            "unique",
        ),
    ],
    ids=["naive", "non-utc", "unordered", "duplicate"],
)
def test_export_rejects_invalid_timestamps(
    tmp_path,
    sources,
    mutation,
    match,
):
    frames = _frames(sources)
    mutation(frames["weather"])

    with pytest.raises(ValueError, match=match):
        trainer._load_hopsworks_export(
            _write_export(tmp_path, frames)
        )


def test_external_export_accepts_microsecond_timestamps_after_pickle(
    tmp_path,
    sources,
):
    frames = _frames(sources)
    for frame in frames.values():
        frame["timestamp_utc"] = (
            frame["timestamp_utc"].dt.as_unit("us")
        )

    loaded = trainer._load_hopsworks_export(
        _write_export(tmp_path, frames)
    )

    for name in ("weather", "aqi", "uv"):
        values = getattr(loaded, name)["timestamp_utc"]
        timestamps = pd.DatetimeIndex(values)
        assert str(values.dtype) == "datetime64[us, UTC]"
        assert timestamps.is_unique
        assert timestamps.is_monotonic_increasing
        assert (
            timestamps[1:] - timestamps[:-1]
            == pd.Timedelta(hours=1)
        ).all()


def test_external_export_rejects_missing_hour(tmp_path, sources):
    frames = _frames(sources)
    frames["weather"] = frames["weather"].drop(index=100).reset_index(
        drop=True
    )

    with pytest.raises(ValueError, match="continuous hourly"):
        trainer._load_hopsworks_export(
            _write_export(tmp_path, frames)
        )


@pytest.mark.parametrize(
    ("validator_name", "source_name"),
    [
        ("inspect_era5_targets", "weather"),
        ("inspect_aqi_targets", "aqi"),
        ("inspect_uv_targets", "uv"),
    ],
)
def test_all_canonical_source_validators_are_invoked(
    monkeypatch,
    tmp_path,
    sources,
    validator_name,
    source_name,
):
    seen = []
    original = getattr(trainer, validator_name)
    monkeypatch.setattr(
        trainer,
        validator_name,
        lambda frame: (seen.append(source_name), original(frame))[1],
    )

    trainer._load_hopsworks_export(
        _write_export(tmp_path, _frames(sources))
    )

    assert seen == [source_name]


def test_external_and_worker_exports_have_matching_hashes(
    monkeypatch,
    tmp_path,
    sources,
):
    external_path = _write_export(tmp_path, _frames(sources))
    external = trainer._load_hopsworks_export(external_path)

    worker_path = tmp_path / "worker.pkl"
    worker_path.write_bytes(external_path.read_bytes())
    worker = tmp_path / "export.py"
    worker.write_text("", encoding="utf-8")
    python = tmp_path / "python.exe"
    python.write_text("", encoding="utf-8")
    monkeypatch.setattr(trainer, "HOPSWORKS_SOURCE_WORKER", worker)
    monkeypatch.setattr(trainer, "_hopsworks_worker_python", lambda: python)
    def fake_run(command, **kwargs):
        Path(command[-1]).write_bytes(worker_path.read_bytes())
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
    generated = trainer._load_hopsworks_sources()

    assert trainer._hopsworks_source_hashes(external) == (
        trainer._hopsworks_source_hashes(generated)
    )


def test_local_source_rejects_external_export_path(tmp_path, sources):
    path = _write_export(tmp_path, _frames(sources))

    with pytest.raises(ValueError, match="requires --source hopsworks"):
        trainer._load_sources(
            "local",
            with_hashes=True,
            hopsworks_export_path=path,
        )


def test_export_provenance_and_hashes_are_reported(
    monkeypatch,
    tmp_path,
    sources,
    capsys,
):
    path = _write_export(tmp_path, _frames(sources))
    monkeypatch.setattr(
        trainer,
        "_load_hopsworks_export",
        lambda export_path: sources,
    )
    args = argparse.Namespace(
        metric=["temperature"],
        lead=[1],
        source="hopsworks",
        hopsworks_export_path=path,
        execute=False,
        save_bundles=False,
        bundle_version=1,
        artifact_root=Path("unused"),
        lstm_epochs=1,
        lstm_batch_size=1,
        sarimax_maxiter=1,
        skip_lstm=False,
        skip_sarimax=False,
        report_dir=tmp_path / "reports",
    )

    assert trainer.run(args) == 0
    output = capsys.readouterr().out
    plan, _ = json.JSONDecoder().raw_decode(output)
    assert plan["hopsworks_export_path"] == str(path)
    assert plan["hopsworks_export_sha256"] == hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    _, hashes = trainer._load_sources(
        "hopsworks",
        with_hashes=True,
        hopsworks_export_path=path,
    )
    assert set(hashes) == {"weather", "aqi", "uv"}
