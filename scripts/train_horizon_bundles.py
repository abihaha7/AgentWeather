
"""Controlled training entry point for direct-horizon bundles."""

from __future__ import annotations

import argparse
import builtins
import hashlib
import json
import os
import pickle
import subprocess
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any
from uuid import uuid4


_CONTROLLED_THREAD_LIMITS = {
    "OPENBLAS_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "TF_NUM_INTRAOP_THREADS": "1",
    "TF_NUM_INTEROP_THREADS": "1",
}


def configure_native_thread_limits() -> None:
    """Set process-local limits before numerical libraries are imported."""
    for name, value in _CONTROLLED_THREAD_LIMITS.items():
        os.environ[name] = value


configure_native_thread_limits()

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.features.multihorizon_contract import HORIZONS, METRIC_SPECS
from src.features.historical_qa import (
    inspect_aqi_targets,
    inspect_era5_targets,
)
from src.features.training_adapter import (
    TrainingSources,
    load_training_sources,
    load_training_sources_with_hashes,
)
from src.features.training_split_policy import FIXED_2023_2024_V1
from src.features.uv_candidate import inspect_uv_targets

HOPSWORKS_SOURCE_WORKER = PROJECT_ROOT / "scripts" / "export_hopsworks_training_sources.py"
from src.models.horizon_training import (
    HorizonLeadReport,
    train_metric_horizon_bundle,
)


def _json_safe(value: Any) -> Any:
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if hasattr(value, "_asdict"):
        return _json_safe(value._asdict())
    if hasattr(value, "__dataclass_fields__"):
        return _json_safe(asdict(value))
    return value


def _dataframe_sha256(frame: Any) -> str:
    """Hash a reconstructed DataFrame, including its schema and index."""
    import pandas as pd

    schema = {
        "columns": [str(column) for column in frame.columns],
        "dtypes": [str(dtype) for dtype in frame.dtypes],
        "index_dtype": str(frame.index.dtype),
        "index_names": [
            str(name) if name is not None else None
            for name in frame.index.names
        ],
        "columns_name": (
            str(frame.columns.name)
            if frame.columns.name is not None
            else None
        ),
    }

    digest = hashlib.sha256()
    digest.update(
        json.dumps(
            schema,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    )
    digest.update(
        pd.util.hash_pandas_object(
            frame,
            index=True,
            categorize=True,
        ).to_numpy(dtype="uint64").tobytes()
    )
    return digest.hexdigest()


def _hopsworks_source_hashes(sources: Any) -> dict[str, str]:
    """Create deterministic hashes for the exact reconstructed sources."""
    return {
        "weather": _dataframe_sha256(sources.weather),
        "aqi": _dataframe_sha256(sources.aqi),
        "uv": _dataframe_sha256(sources.uv),
    }


def _hopsworks_worker_python() -> Path:
    """Choose the existing Windows venv or the current Actions interpreter."""

    from src.storage.hopsworks_checkpoint_sink import HOPSWORKS_PYTHON

    if HOPSWORKS_PYTHON.is_file():
        return HOPSWORKS_PYTHON
    return Path(sys.executable).resolve()


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_hopsworks_frames(frames: Any) -> TrainingSources:
    import pandas as pd

    expected_keys = {"weather", "aqi", "uv"}
    if not isinstance(frames, dict) or set(frames) != expected_keys:
        raise ValueError(
            "Hopsworks export must contain exactly weather, aqi and uv."
        )

    validated = {}
    for name in ("weather", "aqi", "uv"):
        frame = frames[name]
        if not isinstance(frame, pd.DataFrame) or frame.empty:
            raise ValueError(f"Hopsworks {name} source must be a nonempty DataFrame.")
        if not frame.columns.is_unique:
            raise ValueError(f"Hopsworks {name} source columns must be unique.")
        if "timestamp_utc" not in frame.columns:
            raise ValueError(f"Hopsworks {name} source is missing timestamp_utc.")

        try:
            timestamps = pd.to_datetime(
                frame["timestamp_utc"],
                utc=True,
                errors="raise",
            )
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(
                f"Hopsworks {name} timestamps are invalid."
            ) from exc
        if timestamps.isna().any():
            raise ValueError(f"Hopsworks {name} timestamps cannot be missing.")
        original = pd.DatetimeIndex(timestamps)
        parsed_from_source = [
            pd.Timestamp(value)
            for value in frame["timestamp_utc"]
        ]
        if any(
            timestamp.tzinfo is None
            or timestamp.utcoffset() != pd.Timedelta(0)
            for timestamp in parsed_from_source
        ):
            raise ValueError(
                f"Hopsworks {name} timestamps must be timezone-aware UTC."
            )
        if original.has_duplicates:
            raise ValueError(f"Hopsworks {name} timestamps must be unique.")
        if not original.is_monotonic_increasing:
            raise ValueError(f"Hopsworks {name} timestamps must be ordered.")
        if not original.equals(
            pd.date_range(
                original[0],
                periods=len(original),
                freq="h",
                tz="UTC",
            )
        ):
            raise ValueError(
                f"Hopsworks {name} timestamps must be continuous hourly."
            )

        copied = frame.copy()
        copied["timestamp_utc"] = timestamps
        validated[name] = copied

    inspect_era5_targets(validated["weather"])
    inspect_aqi_targets(validated["aqi"])
    inspect_uv_targets(validated["uv"])
    return TrainingSources(
        weather=validated["weather"],
        aqi=validated["aqi"],
        uv=validated["uv"],
    )


def _load_hopsworks_export(path: str | Path) -> TrainingSources:
    """Checksum-verify, then safely load a trusted workflow export."""

    export_path = Path(path)
    if not export_path.is_file():
        raise FileNotFoundError(f"Hopsworks export not found: {export_path}")
    manifest_path = export_path.with_name(export_path.name + ".manifest.json")
    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Hopsworks export manifest not found: {manifest_path}"
        )
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(
            f"Hopsworks export manifest is invalid: {manifest_path}"
        ) from exc
    if not isinstance(manifest, dict):
        raise ValueError("Hopsworks export manifest must be a JSON object.")
    expected = manifest.get("sha256")
    if (
        not isinstance(expected, str)
        or len(expected) != 64
        or any(character not in "0123456789abcdefABCDEF" for character in expected)
    ):
        raise ValueError("Hopsworks export manifest sha256 is invalid.")
    actual = _file_sha256(export_path)
    if actual != expected.lower():
        raise ValueError(
            "Hopsworks export checksum does not match its manifest."
        )
    with export_path.open("rb") as stream:
        try:
            payload = pickle.load(stream)
        except Exception as exc:
            raise ValueError("Hopsworks export pickle is invalid.") from exc
    return _validate_hopsworks_frames(payload)


def _load_hopsworks_sources(
    export_path: str | Path | None = None,
) -> TrainingSources:
    """Retrieve validated Hopsworks sources in the dedicated environment."""
    if export_path is not None:
        return _load_hopsworks_export(export_path)
    from src.storage.hopsworks_checkpoint_sink import WORKER_TIMEOUT_SECONDS

    worker_python = _hopsworks_worker_python()
    if not worker_python.is_file():
        raise FileNotFoundError(
            f"Hopsworks Python environment not found: {worker_python}"
        )

    if not HOPSWORKS_SOURCE_WORKER.is_file():
        raise FileNotFoundError(
            f"Hopsworks source worker not found: {HOPSWORKS_SOURCE_WORKER}"
        )

    temporary = tempfile.NamedTemporaryFile(
        prefix="agentweather_hopsworks_sources_",
        suffix=".pkl",
        delete=False,
    )
    payload_path = Path(temporary.name)
    temporary.close()

    try:
        completed = subprocess.run(
            [str(worker_python), str(HOPSWORKS_SOURCE_WORKER), str(payload_path)],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
            timeout=WORKER_TIMEOUT_SECONDS,
            check=False,
        )

        if completed.returncode != 0:
            raise RuntimeError(
                "Hopsworks source worker failed. "
                f"Return code: {completed.returncode}."
            )

        output_lines = [
            line.strip()
            for line in completed.stdout.splitlines()
            if line.strip()
        ]
        if not output_lines:
            raise RuntimeError("Hopsworks source worker returned no response.")

        try:
            response = json.loads(output_lines[-1])
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "Hopsworks source worker returned invalid JSON."
            ) from exc

        if not isinstance(response, dict) or response.get("ok") is not True:
            error_type = (
                response.get("error_type", "UnknownError")
                if isinstance(response, dict)
                else "InvalidResponse"
            )
            raise RuntimeError(
                f"Hopsworks source export failed: {error_type}"
            )

        result = response.get("result")
        if not isinstance(result, dict):
            raise RuntimeError("Hopsworks source export result is invalid.")
        if result.get("operation") != "export" or result.get("status") != "written":
            raise RuntimeError("Hopsworks source export status is unexpected.")
        if not payload_path.is_file() or payload_path.stat().st_size == 0:
            raise RuntimeError("Hopsworks source payload is missing or empty.")

        with payload_path.open("rb") as stream:
            frames = pickle.load(stream)
        return _validate_hopsworks_frames(frames)

    finally:
        payload_path.unlink(missing_ok=True)


def _load_sources(
    source: str,
    *,
    with_hashes: bool,
    hopsworks_export_path: str | Path | None = None,
) -> tuple[Any, dict[str, str] | None]:
    """Load the selected training source without changing its contents."""
    if source == "local":
        if hopsworks_export_path is not None:
            raise ValueError(
                "--hopsworks-export-path requires --source hopsworks."
            )
        if with_hashes:
            sources, hashes = load_training_sources_with_hashes()
            return sources, hashes
        return load_training_sources(), None

    if source == "hopsworks":
        sources = _load_hopsworks_sources(hopsworks_export_path)
        hashes = _hopsworks_source_hashes(sources) if with_hashes else None
        return sources, hashes

    raise ValueError(f"Unsupported training source: {source}")


def _lead_summary(lead: HorizonLeadReport) -> dict[str, Any]:
    lead_failure = None
    if lead.lead_failure is not None:
        lead_failure = {
            "stage": lead.lead_failure.stage,
            "exception_type": _safe_exception_type(
                lead.lead_failure.exception_type
            ),
            "message": "[redacted]",
        }
    return {
        "horizon": lead.horizon,
        "selected_family": lead.selected_family,
        "candidate_selected": lead.selected_family is not None,
        "promotion_status": lead.promotion_status,
        "serialization_status": lead.serialization_status,
        "bundle_failure": (
            {
                "stage": lead.bundle_failure.stage,
                "exception_type": _safe_exception_type(
                    lead.bundle_failure.exception_type
                ),
                "message": "[redacted]",
                "cleanup_exception_type": (
                    _safe_exception_type(
                        lead.bundle_failure.cleanup_exception_type
                    )
                    if lead.bundle_failure.cleanup_exception_type is not None
                    else None
                ),
            }
            if lead.bundle_failure is not None
            else None
        ),
        "promoted": lead.promoted,
        "operationally_eligible": lead.operationally_eligible,
        "candidate_operational_eligibility": dict(
            lead.candidate_operational_eligibility
        ),
        "candidate_families": sorted(lead.candidate_families),
        "candidate_failures": {
            family: (
                f"{_safe_exception_type(failure.partition(':')[0])}: [redacted]"
            )
            for family, failure in lead.candidate_failures.items()
        },
        "lead_failure": lead_failure,
        "research_selection": lead.research_selection,
        "operational_selection": lead.operational_selection,
        "validation_metrics": lead.validation_metrics,
        "baseline_metrics": lead.baseline_metrics,
        "baseline_context": lead.baseline_context,
        "baseline_version": lead.baseline_version,
        "training_boundaries": lead.training_boundaries,
    }


def _write_lead_report(
    directory: Path,
    run_id: str,
    configuration: dict[str, Any],
    hashes: dict[str, str],
    lead: HorizonLeadReport,
) -> None:
    task = METRIC_SPECS[lead.metric].task
    expected = (
        ["logistic_regression", "random_forest"]
        if task == "classification"
        else ["ridge", "random_forest"]
    )
    if configuration["lstm_enabled"]:
        expected.append("lstm")
    if configuration["sarimax_research_enabled"] and task == "regression":
        expected.append("sarimax")

    summary = _lead_summary(lead)
    report = {
        "schema_version": 1,
        "run_id": run_id,
        "metric": lead.metric,
        "target": lead.target_column,
        "configuration": configuration,
        "dataset_sha256": hashes,
        "expected_candidate_families": expected,
        "evaluation_complete": (
            lead.lead_failure is None
            and not lead.candidate_failures
            and set(lead.candidate_families) == set(expected)
            and lead.research_selection is not None
        ),
        **summary,
    }
    content = json.dumps(
        _json_safe(report), indent=2, sort_keys=True, allow_nan=False
    ) + "\n"
    suffix = ".pending" if lead.promotion_status == "pending" else ""
    destination = directory / (
        f"{lead.metric}_t{lead.horizon:02d}{suffix}.json"
    )
    temporary = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=directory,
        delete=False,
    )
    temporary_path = Path(temporary.name)
    try:
        with temporary:
            temporary.write(content)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.link(temporary_path, destination)
    finally:
        temporary_path.unlink()


def _safe_exception_type(name: str) -> str:
    exception_type = getattr(builtins, name, None)
    if isinstance(exception_type, type) and issubclass(
        exception_type, Exception
    ):
        return name
    return "Exception"


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Prepare or explicitly execute AgentWeather direct-horizon "
            "bundle training using local or read-only Hopsworks sources. "
            "No Model Registry operation is performed."
        )
    )
    parser.add_argument(
        "--metric",
        action="append",
        choices=tuple(METRIC_SPECS),
        required=True,
        help="Metric to evaluate. Repeat for multiple metrics.",
    )
    parser.add_argument(
        "--lead",
        action="append",
        type=int,
        choices=HORIZONS,
        help=(
            "Exact lead to evaluate. Repeat as needed. "
            "Omit only when intentionally evaluating all 24 leads."
        ),
    )
    parser.add_argument(
        "--source",
        choices=("local", "hopsworks"),
        default="local",
        help=(
            "Training source. Hopsworks is read-only; "
            "local CSV sources remain the default."
        ),
    )
    parser.add_argument(
        "--hopsworks-export-path",
        type=Path,
        help=(
            "Trusted checksum-manifested Hopsworks source pickle. "
            "Requires --source hopsworks."
        ),
    )
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--save-bundles", action="store_true")
    parser.add_argument(
        "--report-dir",
        type=Path,
        help="Opt in to immutable per-lead JSON reports under this directory.",
    )
    parser.add_argument("--bundle-version", type=int, default=1)
    parser.add_argument(
        "--artifact-root",
        type=Path,
        default=Path("artifacts") / "bundles",
    )
    parser.add_argument("--lstm-epochs", type=int, default=40)
    parser.add_argument("--lstm-batch-size", type=int, default=64)
    parser.add_argument("--sarimax-maxiter", type=int, default=100)
    parser.add_argument("--skip-lstm", action="store_true")
    parser.add_argument("--skip-sarimax", action="store_true")
    return parser.parse_args()


def _validate_arguments(args: argparse.Namespace) -> None:
    source = getattr(args, "source", "local")
    hopsworks_export_path = getattr(args, "hopsworks_export_path", None)
    if source not in ("local", "hopsworks"):
        raise ValueError("--source must be local or hopsworks")
    if (
        source == "local"
        and getattr(args, "hopsworks_export_path", None) is not None
    ):
        raise ValueError(
            "--hopsworks-export-path requires --source hopsworks."
        )
    if args.bundle_version < 1:
        raise ValueError("--bundle-version must be at least 1")
    if args.lstm_epochs < 1:
        raise ValueError("--lstm-epochs must be positive")
    if args.lstm_batch_size < 1:
        raise ValueError("--lstm-batch-size must be positive")
    if args.sarimax_maxiter < 1:
        raise ValueError("--sarimax-maxiter must be positive")
    if args.save_bundles and not args.execute:
        raise ValueError("--save-bundles requires --execute")


def run(args: argparse.Namespace) -> int:
    """Dry-plan by default and run only with explicit execution."""
    _validate_arguments(args)

    source = getattr(args, "source", "local")
    hopsworks_export_path = getattr(args, "hopsworks_export_path", None)
    metrics = tuple(dict.fromkeys(args.metric))
    leads = tuple(dict.fromkeys(args.lead or HORIZONS))

    plan = {
        "split_policy": FIXED_2023_2024_V1.report(),
        "execute": args.execute,
        "source": source,
        "metrics": metrics,
        "leads": leads,
        "bundle_version": args.bundle_version,
        "save_bundles": args.save_bundles,
        "hopsworks": (
            "selected_read_only" if source == "hopsworks" else "not_used"
        ),
        "hopsworks_export_path": (
            str(hopsworks_export_path)
            if hopsworks_export_path is not None
            else None
        ),
        "hopsworks_export_sha256": (
            json.loads(
                hopsworks_export_path.with_name(
                    hopsworks_export_path.name + ".manifest.json"
                ).read_text(encoding="utf-8")
            ).get("sha256")
            if hopsworks_export_path is not None
            and hopsworks_export_path.with_name(
                hopsworks_export_path.name + ".manifest.json"
            ).is_file()
            else None
        ),
        "registry": "disabled",
        "lstm_enabled": not args.skip_lstm,
        "sarimax_research_enabled": not args.skip_sarimax,
        "native_thread_limits": dict(_CONTROLLED_THREAD_LIMITS),
        "random_forest_n_jobs": 1,
    }

    print(json.dumps(plan, indent=2))
    if not args.execute:
        print(
            "DRY PLAN ONLY: no training, artifact write, "
            "or cloud operation."
        )
        return 0

    report_dir = getattr(args, "report_dir", None)
    lead_report_callback = None

    if report_dir is not None:
        sources, hashes = _load_sources(
            source,
            with_hashes=True,
            hopsworks_export_path=hopsworks_export_path,
        )

        run_id = uuid4().hex
        run_dir = report_dir / run_id
        configuration = {
            **plan,
            "source_hash_method": (
                "source_csv_bytes_sha256"
                if source == "local"
                else "pandas_hash_pandas_object_sha256_with_schema"
            ),
            "lstm_epochs": args.lstm_epochs,
            "lstm_batch_size": args.lstm_batch_size,
            "sarimax_maxiter": args.sarimax_maxiter,
        }
        run_dir.mkdir(parents=True, exist_ok=False)

        def persist_lead(lead: HorizonLeadReport) -> None:
            _write_lead_report(
                run_dir,
                run_id,
                configuration,
                hashes,
                lead,
            )

        lead_report_callback = persist_lead
    else:
        sources, _ = _load_sources(
            source,
            with_hashes=False,
            hopsworks_export_path=hopsworks_export_path,
        )

    reports = []
    for metric in metrics:
        report = train_metric_horizon_bundle(
            metric,
            sources,
            horizons=leads,
            bundle_version=args.bundle_version,
            lstm_epochs=args.lstm_epochs,
            lstm_batch_size=args.lstm_batch_size,
            sarimax_maxiter=args.sarimax_maxiter,
            include_lstm=not args.skip_lstm,
            include_sarimax=not args.skip_sarimax,
            random_forest_n_jobs=1,
            artifact_root=(
                args.artifact_root if args.save_bundles else None
            ),
            **(
                {"lead_report_callback": lead_report_callback}
                if lead_report_callback is not None
                else {}
            ),
        )
        reports.append(
            {
                "metric": report.metric,
                "complete": report.complete,
                "bundle_status": report.bundle_status,
                "serialization_status": report.serialization_status,
                "bundle_failure": (
                    {
                        "stage": report.bundle_failure.stage,
                        "exception_type": _safe_exception_type(
                            report.bundle_failure.exception_type
                        ),
                        "message": "[redacted]",
                        "cleanup_exception_type": (
                            _safe_exception_type(
                                report.bundle_failure.cleanup_exception_type
                            )
                            if report.bundle_failure.cleanup_exception_type
                            is not None
                            else None
                        ),
                    }
                    if report.bundle_failure is not None
                    else None
                ),
                "callback_failures": [
                    {
                        "horizon": failure.horizon,
                        "promotion_status": failure.promotion_status,
                        "exception_type": _safe_exception_type(
                            failure.exception_type
                        ),
                        "message": "[redacted]",
                    }
                    for failure in report.callback_failures
                ],
                "saved_artifact": (
                    str(report.saved_artifact)
                    if report.saved_artifact is not None
                    else None
                ),
                "leads": [
                    _lead_summary(lead)
                    for lead in report.leads
                ],
            }
        )

    print(json.dumps(_json_safe(reports), indent=2))
    return 0 if all(
        report["complete"]
        and report["bundle_failure"] is None
        and not report["callback_failures"]
        and (
            not args.save_bundles
            or report["saved_artifact"] is not None
        )
        for report in reports
    ) else 1


def main() -> int:
    return run(parse_arguments())


if __name__ == "__main__":
    raise SystemExit(main())
