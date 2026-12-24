"""Build a separate versioned NASA POWER UV target candidate."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.features.forecast_feature_policy import FEATURE_POLICIES
from src.features.uv_candidate import (
    UV_METHOD_VERSION,
    UV_SOURCE_COLUMN,
    UV_TARGETS,
    build_uv_candidate,
    inspect_uv_targets,
    plan_uv_split,
    validate_uv_snapshot,
)


SOURCE = ROOT / "data" / "historical" / "uv" / "london_nasa_power_uv_2023_2025.csv"
SOURCE_METADATA = SOURCE.with_suffix(".metadata.json")
DEFAULT_OUTPUT_DIR = ROOT / "data" / "historical" / "forecasting" / "uv_candidate_v1"
OUTPUT_NAME = "london_nasa_power_uv_2023_2024_v1.csv"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_candidate(
    source_path: Path = SOURCE,
    metadata_path: Path = SOURCE_METADATA,
) -> tuple[pd.DataFrame, dict[str, object]]:
    source_hash = sha256(source_path)
    metadata_hash = sha256(metadata_path)
    source_metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if source_metadata.get("sha256_csv") != source_hash:
        raise ValueError("NASA POWER UV snapshot does not match its recorded SHA-256")
    snapshot = pd.read_csv(source_path, engine="python")
    snapshot = validate_uv_snapshot(snapshot, source_metadata)
    period = (
        (snapshot["timestamp_utc"] >= pd.Timestamp("2023-01-01T00:00:00Z"))
        & (snapshot["timestamp_utc"] < pd.Timestamp("2025-01-01T00:00:00Z"))
    )
    source_period = snapshot.loc[period, ["timestamp_utc", "uv_index"]].rename(
        columns={"uv_index": UV_SOURCE_COLUMN}
    ).reset_index(drop=True)
    candidate = build_uv_candidate(source_period, source_metadata)
    qa = inspect_uv_targets(candidate)
    split = plan_uv_split(candidate, FEATURE_POLICIES["uv"])
    years = candidate["timestamp_utc"].dt.year

    provenance: dict[str, object] = {
        "dataset_name": OUTPUT_NAME,
        "method_version": UV_METHOD_VERSION,
        "classification": "NASA POWER gridded satellite/model-derived estimate; not a London station observation",
        "source_dataset": str(source_path.resolve()),
        "source_dataset_sha256": source_hash,
        "source_metadata_sha256": metadata_hash,
        "source_provenance": source_metadata,
        "historical_period_utc": {
            "start_inclusive": "2023-01-01T00:00:00Z",
            "end_exclusive": "2025-01-01T00:00:00Z",
        },
        "timestamp_handling": {
            "stored_convention": source_metadata["timestamp_utc"],
            "target_alignment": "target lead h uses the source value at timestamp_utc + h hours",
            "additional_shift_applied": False,
            "physical_interval_boundaries_independently_verified": False,
        },
        "missing_values": "Preserved as missing; no imputation",
        "feature_policy": "UV model inputs remain calendar-only; NASA POWER and Open-Meteo UV values are not model features",
        "row_count": len(candidate),
        "valid_source_values": qa.valid_source_values,
        "missing_source_values": qa.missing_source_values,
        "source_values_by_year": {
            str(year): int(candidate.loc[years == year, UV_SOURCE_COLUMN].notna().sum())
            for year in (2023, 2024)
        },
        "target_counts": {
            target: qa.target_coverage[target].present for target in UV_TARGETS
        },
        "usable_t24_targets": qa.target_coverage[UV_TARGETS[-1]].present,
        "complete_24_hour_windows": qa.complete_windows,
        "split": {
            "training_origins": "2023-01-01T00:00:00Z through 2023-12-30T23:00:00Z",
            "embargo_origins": "2023-12-31T00:00:00Z through 2023-12-31T23:00:00Z",
            "validation_origins": "2024-01-01T00:00:00Z through 2024-12-30T23:00:00Z",
            "embargo_hours": 24,
            "complete_training_windows": split.train_windows,
            "complete_validation_windows": split.validation_windows,
        },
    }
    if sha256(source_path) != source_hash or sha256(metadata_path) != metadata_hash:
        raise ValueError("NASA POWER source files changed during candidate generation")
    return candidate, provenance


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--candidate-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="New candidate directory; existing directories are rejected",
    )
    args = parser.parse_args()
    output_dir = args.candidate_dir.resolve()
    if output_dir.exists():
        raise FileExistsError(f"Candidate directory already exists: {output_dir}")
    candidate, metadata = build_candidate()
    output_dir.mkdir(parents=True, exist_ok=False)
    output_path = output_dir / OUTPUT_NAME
    with output_path.open("x", encoding="utf-8", newline="") as handle:
        candidate.to_csv(handle, index=False)
    metadata["dataset_sha256_csv"] = sha256(output_path)
    metadata_path = output_path.with_suffix(".metadata.json")
    with metadata_path.open("x", encoding="utf-8") as handle:
        json.dump(metadata, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    print(json.dumps({
        "dataset": str(output_path),
        "metadata": str(metadata_path),
        "dataset_sha256_csv": metadata["dataset_sha256_csv"],
        "valid_source_values": metadata["valid_source_values"],
        "usable_t24_targets": metadata["usable_t24_targets"],
        "complete_training_windows": metadata["split"]["complete_training_windows"],
        "complete_validation_windows": metadata["split"]["complete_validation_windows"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
