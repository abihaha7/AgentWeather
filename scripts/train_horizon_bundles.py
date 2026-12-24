"""Controlled local training entry point for direct-horizon bundles."""

from __future__ import annotations

import argparse
import builtins
import json
import os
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
from src.features.training_adapter import (
    load_training_sources,
    load_training_sources_with_hashes,
)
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
                "exception_type": _safe_exception_type(lead.bundle_failure.exception_type),
                "message": "[redacted]",
                "cleanup_exception_type": (
                    _safe_exception_type(lead.bundle_failure.cleanup_exception_type)
                    if lead.bundle_failure.cleanup_exception_type is not None else None
                ),
            }
            if lead.bundle_failure is not None else None
        ),
        "promoted": lead.promoted,
        "operationally_eligible": lead.operationally_eligible,
        "candidate_operational_eligibility": dict(lead.candidate_operational_eligibility),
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
    destination = directory / f"{lead.metric}_t{lead.horizon:02d}{suffix}.json"
    temporary = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=directory, delete=False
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
    if isinstance(exception_type, type) and issubclass(exception_type, Exception):
        return name
    return "Exception"


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Prepare or explicitly execute local AgentWeather "
            "direct-horizon bundle training. No Hopsworks connection "
            "or registry operation is performed."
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
    metrics = tuple(dict.fromkeys(args.metric))
    leads = tuple(dict.fromkeys(args.lead or HORIZONS))
    plan = {
        "execute": args.execute,
        "metrics": metrics,
        "leads": leads,
        "bundle_version": args.bundle_version,
        "save_bundles": args.save_bundles,
        "hopsworks": "disabled",
        "registry": "disabled",
        "lstm_enabled": not args.skip_lstm,
        "sarimax_research_enabled": not args.skip_sarimax,
        "native_thread_limits": dict(_CONTROLLED_THREAD_LIMITS),
        "random_forest_n_jobs": 1,
    }
    print(json.dumps(plan, indent=2))
    if not args.execute:
        print("DRY PLAN ONLY: no training, artifact write, or cloud operation.")
        return 0

    report_dir = getattr(args, "report_dir", None)
    lead_report_callback = None
    if report_dir is not None:
        sources, hashes = load_training_sources_with_hashes()
        run_id = uuid4().hex
        run_dir = report_dir / run_id
        configuration = {
            **plan,
            "lstm_epochs": args.lstm_epochs,
            "lstm_batch_size": args.lstm_batch_size,
            "sarimax_maxiter": args.sarimax_maxiter,
        }
        run_dir.mkdir(parents=True, exist_ok=False)

        def persist_lead(lead: HorizonLeadReport) -> None:
            _write_lead_report(run_dir, run_id, configuration, hashes, lead)

        lead_report_callback = persist_lead
    else:
        sources = load_training_sources()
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
                        "exception_type": _safe_exception_type(report.bundle_failure.exception_type),
                        "message": "[redacted]",
                        "cleanup_exception_type": (
                            _safe_exception_type(report.bundle_failure.cleanup_exception_type)
                            if report.bundle_failure.cleanup_exception_type is not None else None
                        ),
                    }
                    if report.bundle_failure is not None else None
                ),
                "callback_failures": [
                    {
                        "horizon": failure.horizon,
                        "promotion_status": failure.promotion_status,
                        "exception_type": _safe_exception_type(failure.exception_type),
                        "message": "[redacted]",
                    }
                    for failure in report.callback_failures
                ],
                "saved_artifact": str(report.saved_artifact)
                if report.saved_artifact is not None
                else None,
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
        and (not args.save_bundles or report["saved_artifact"] is not None)
        for report in reports
    ) else 1


def main() -> int:
    return run(parse_arguments())


if __name__ == "__main__":
    raise SystemExit(main())
