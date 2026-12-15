"""Promote the validated ERA5 London historical weather extract to the canonical dataset."""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SOURCE_CSV = ROOT / "data" / "validation" / "era5_full_period" / "era5_full_period_hourly.csv"
PROMOTED_CSV = ROOT / "data" / "historical" / "weather" / "london_era5_hourly_2023_2025.csv"
PROMOTED_METADATA = (
    ROOT / "data" / "historical" / "weather" / "london_era5_hourly_2023_2025.metadata.json"
)
VALIDATION_REPORT = ROOT / "reports" / "source_availability" / "era5_full_period_validation.json"

EXPECTED_COLUMNS = [
    "valid_time_utc",
    "temperature_2m",
    "precipitation",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
]
YEAR_COUNTS = {"2023": 8760, "2024": 8784, "2025": 8760}
EXPECTED_TOTAL_ROWS = sum(YEAR_COUNTS.values())


def compute_sha256(path: Path) -> str:
    """Return the SHA-256 checksum for a file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_validation_extract(csv_path: Path = SOURCE_CSV) -> dict:
    """Validate that the already retrieved ERA5 extract matches the approved hourly requirements."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Validation extract not found: {csv_path}")

    dataframe = pd.read_csv(csv_path)
    if list(dataframe.columns) != EXPECTED_COLUMNS:
        raise ValueError(
            "Validation extract columns do not match the approved ERA5 set: "
            f"{list(dataframe.columns)}"
        )

    actual_timestamps = pd.to_datetime(dataframe["valid_time_utc"], utc=True)
    expected_index = pd.date_range(
        start="2023-01-01T00:00:00Z",
        end="2025-12-31T23:00:00Z",
        freq="h",
        tz="UTC",
    )
    missing_timestamps = expected_index.difference(actual_timestamps)
    duplicate_timestamps = actual_timestamps[actual_timestamps.duplicated()].unique()

    if len(duplicate_timestamps):
        raise ValueError(f"Duplicate timestamps found in validation extract: {duplicate_timestamps}")
    if len(missing_timestamps):
        raise ValueError(
            "Missing hourly timestamps found in validation extract: "
            f"{missing_timestamps[:10].tolist()}"
        )
    if len(dataframe) != EXPECTED_TOTAL_ROWS:
        raise ValueError(
            f"Validation extract row count mismatch: expected {EXPECTED_TOTAL_ROWS}, got {len(dataframe)}."
        )

    numeric_columns = EXPECTED_COLUMNS[1:]
    for column in numeric_columns:
        numeric = pd.to_numeric(dataframe[column], errors="coerce")
        if numeric.isna().any():
            raise ValueError(f"Missing values detected in {column}.")
        finite_values = np.isfinite(numeric.to_numpy(dtype=float, na_value=np.nan))
        if not finite_values.all():
            raise ValueError(f"Invalid or infinite numeric values detected in {column}.")

    per_year = {}
    for year, count in YEAR_COUNTS.items():
        year_mask = actual_timestamps.dt.year == int(year)
        per_year[year] = int(year_mask.sum())
        if per_year[year] != count:
            raise ValueError(f"Year {year} count mismatch: expected {count}, got {per_year[year]}.")

    summary = {
        "source_file": str(csv_path),
        "expected_total_rows": EXPECTED_TOTAL_ROWS,
        "actual_total_rows": int(len(dataframe)),
        "expected_year_counts": YEAR_COUNTS,
        "actual_year_counts": per_year,
        "first_timestamp_utc": actual_timestamps.min().isoformat(),
        "last_timestamp_utc": actual_timestamps.max().isoformat(),
        "duplicate_timestamps": [ts.isoformat() for ts in duplicate_timestamps],
        "missing_timestamp_count": int(len(missing_timestamps)),
        "columns": EXPECTED_COLUMNS,
    }
    return summary


def promote_era5_dataset(
    source_path: Path = SOURCE_CSV,
    target_path: Path = PROMOTED_CSV,
    metadata_path: Path = PROMOTED_METADATA,
) -> tuple[Path, Path, str]:
    """Copy the validated ERA5 extract into the canonical historical dataset and write metadata."""
    validation = validate_validation_extract(source_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_path, target_path)

    report_payload = {}
    if VALIDATION_REPORT.exists():
        report_payload = json.loads(VALIDATION_REPORT.read_text(encoding="utf-8"))

    retrieval_time = None
    if report_payload:
        retrieval_time = report_payload.get("api_availability", {}).get("retrieval_time_utc")

    variable_units = {
        "temperature_2m": "°C",
        "precipitation": "mm",
        "relative_humidity_2m": "%",
        "wind_speed_10m": "km/h",
        "wind_direction_10m": "degrees",
    }
    checksum = compute_sha256(target_path)
    metadata = {
        "dataset_name": "london_era5_hourly_2023_2025",
        "dataset_version": "1.0.0",
        "source": {
            "name": "Open-Meteo Historical Weather API",
            "endpoint": "https://archive-api.open-meteo.com/v1/archive",
            "model_selection": "era5",
            "data_classification": "reanalysis",
            "is_direct_station_observation": False,
            "notes": "ERA5 is a gridded reanalysis product, not a London station observation.",
        },
        "location": {
            "city": "London",
            "country": "United Kingdom",
            "latitude": 51.5072,
            "longitude": -0.1276,
        },
        "historical_period": {
            "start_date": "2023-01-01",
            "end_date": "2025-12-31",
            "timezone": "UTC",
            "display_timezone": "Europe/London",
        },
        "variables": [
            {"name": variable, "unit": variable_units[variable]} for variable in EXPECTED_COLUMNS[1:]
        ],
        "row_count": validation["actual_total_rows"],
        "per_year_row_counts": validation["actual_year_counts"],
        "validation": {
            "source_extract": str(source_path),
            "validation_report": str(VALIDATION_REPORT),
            "retrieval_time_utc": retrieval_time,
            "promotion_time_utc": datetime.now(timezone.utc).isoformat(),
            "checksum_sha256": checksum,
            "expected_total_rows": EXPECTED_TOTAL_ROWS,
            "expected_year_counts": YEAR_COUNTS,
            "first_timestamp_utc": validation["first_timestamp_utc"],
            "last_timestamp_utc": validation["last_timestamp_utc"],
            "duplicate_timestamps": validation["duplicate_timestamps"],
            "missing_timestamp_count": validation["missing_timestamp_count"],
        },
        "limitations": [
            "ERA5 is a reanalysis product and will not match direct in-situ station observations exactly.",
            "This dataset provides the historical weather training source for the approved London 2023-2025 period only.",
            "AQI, UV Index, and rain probability remain separate targets and are not approved through this weather dataset.",
        ],
        "checksum_sha256": checksum,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return target_path, metadata_path, checksum


if __name__ == "__main__":
    promoted_csv, promoted_metadata, checksum = promote_era5_dataset()
    print(
        json.dumps(
            {
                "promoted_csv": str(promoted_csv),
                "metadata_path": str(promoted_metadata),
                "sha256": checksum,
                "row_count": EXPECTED_TOTAL_ROWS,
            },
            indent=2,
        )
    )
