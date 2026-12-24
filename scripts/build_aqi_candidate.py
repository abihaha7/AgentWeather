"""Build a separate versioned AQI candidate from the preserved canonical CSV."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build_historical_forecast_dataset import sha256  # noqa: E402
from src.features.aqi_candidate import (  # noqa: E402
    AQI_METHOD_VERSION, AQI_TARGETS, POLLUTANTS, build_aqi_candidate,
)
from src.features.historical_qa import inspect_aqi_targets, plan_aqi_split  # noqa: E402


SOURCE = ROOT / "data" / "historical" / "forecasting" / "london_historical_forecasting_2023_2025.csv"
SOURCE_METADATA = SOURCE.with_suffix(".metadata.json")
DATASET_NAME = "london_cams_aqi_2023_2024_v1.csv"


def build_candidate(source: Path, source_metadata: Path) -> tuple[pd.DataFrame, dict]:
    metadata = json.loads(source_metadata.read_text(encoding="utf-8"))
    source_hash = sha256(source)
    if source_hash != metadata["dataset_sha256_csv"]:
        raise ValueError("Canonical dataset does not match its recorded SHA-256")
    columns = ["timestamp_utc", *(column for column, _ in POLLUTANTS.values())]
    original = pd.read_csv(source, usecols=columns, engine="python")
    times = pd.to_datetime(original["timestamp_utc"], utc=True, errors="raise")
    period = (times >= pd.Timestamp("2023-01-01", tz="UTC")) & (times < pd.Timestamp("2025-01-01", tz="UTC"))
    candidate = build_aqi_candidate(original.loc[period].copy())
    expected_times = pd.date_range("2023-01-01", "2025-01-01", inclusive="left", freq="h", tz="UTC")
    if not pd.DatetimeIndex(candidate["timestamp_utc"]).equals(expected_times):
        raise ValueError("Canonical CAMS inputs do not cover the complete 2023-2024 hourly timeline")
    qa = inspect_aqi_targets(candidate)
    plan = plan_aqi_split(candidate, AQI_TARGETS, ("hour",))
    if sha256(source) != source_hash:
        raise ValueError("Canonical dataset changed during candidate generation")
    years = candidate["timestamp_utc"].dt.year
    provenance = {
        "dataset_name": DATASET_NAME,
        "method_version": AQI_METHOD_VERSION,
        "source_dataset": str(source.resolve()),
        "source_dataset_sha256": source_hash,
        "source_cams": metadata["sources"]["cams"],
        "timezone": "UTC",
        "timestamp_convention": "CAMS valid time; no interval shift; interval boundaries unverified",
        "breakpoints": "May 2024 EPA tables throughout 2023-2024",
        "gas_conversion": "24.45 L/mol at 25 C and 1 atmosphere; CAMS reference conditions unverified",
        "classification": "project-specific five-pollutant CAMS-derived research estimate; not official EPA AQI or a station observation",
        "eligibility_rule": "all five current inputs and all five subindices must be valid; no imputation",
        "rows": len(candidate),
        "eligible_by_year": {
            str(year): int(candidate.loc[years == year, "epa_aqi_strict_eligible"].sum())
            for year in (2023, 2024)
        },
        "invalid_inputs": qa.invalid_inputs,
        "target_counts": {name: qa.target_coverage[name].present for name in AQI_TARGETS},
        "complete_24_hour_windows": qa.complete_windows,
        "split": {
            "training": "2023-01-01T00:00:00Z through 2023-12-30T23:00:00Z",
            "embargo": "2023-12-31T00:00:00Z through 2023-12-31T23:00:00Z",
            "validation": "2024-01-01T00:00:00Z through 2024-12-31T23:00:00Z; valid targets end in 2024",
            "training_complete_windows": len(plan.train_inputs),
            "validation_complete_windows": len(plan.validation_inputs),
            "embargoed_origins": plan.embargoed_rows,
        },
        "feature_policy": "calendar only; retrospective CAMS and AQI are not issuance-time features",
    }
    return candidate, provenance


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-dir", required=True, type=Path, help="New output directory; existing paths are rejected")
    args = parser.parse_args()
    output_dir = args.candidate_dir.resolve()
    if output_dir.exists():
        raise FileExistsError(f"Candidate directory already exists: {output_dir}")
    candidate, metadata = build_candidate(SOURCE, SOURCE_METADATA)
    output_dir.mkdir(parents=False, exist_ok=False)
    output = output_dir / DATASET_NAME
    with output.open("x", encoding="utf-8", newline="") as handle:
        candidate.to_csv(handle, index=False)
    metadata["dataset_sha256_csv"] = sha256(output)
    metadata_path = output.with_suffix(".metadata.json")
    with metadata_path.open("x", encoding="utf-8") as handle:
        json.dump(metadata, handle, indent=2)
        handle.write("\n")
    print(json.dumps({"dataset": str(output), "metadata": str(metadata_path), **metadata}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
