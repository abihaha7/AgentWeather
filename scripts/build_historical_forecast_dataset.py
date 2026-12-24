"""Build the verified Phase 1 historical forecasting dataset."""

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

from src.features.historical_dataset import (  # noqa: E402
    add_features_and_targets,
    merge_cams_official_cell,
    merge_uv_reference,
    read_era5,
    validate_hourly_timeline,
)


ERA5_PATH = ROOT / "data" / "historical" / "weather" / "london_era5_hourly_2023_2025.csv"
CAMS_ROOT = ROOT / "data" / "raw" / "cams_test"
UV_PATH = ROOT / "data" / "historical" / "uv" / "london_nasa_power_uv_2023_2025.csv"
UV_METADATA = UV_PATH.with_suffix(".metadata.json")
OUTPUT_DIR = ROOT / "data" / "historical" / "forecasting"
OUTPUT_CSV = OUTPUT_DIR / "london_historical_forecasting_2023_2025.csv"
OUTPUT_METADATA = OUTPUT_DIR / "london_historical_forecasting_2023_2025.metadata.json"
REPORT_JSON = ROOT / "reports" / "historical_dataset_coverage.json"
REPORT_MD = ROOT / "reports" / "historical_dataset_coverage.md"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_dataset() -> tuple[pd.DataFrame, dict]:
    era5 = read_era5(ERA5_PATH)
    validate_hourly_timeline(era5)
    uv_metadata = json.loads(UV_METADATA.read_text(encoding="utf-8"))
    if sha256(UV_PATH) != uv_metadata["sha256_csv"]:
        raise ValueError("NASA UV snapshot does not match its metadata checksum")
    frame = merge_cams_official_cell(era5, CAMS_ROOT)
    del era5
    frame = merge_uv_reference(frame, UV_PATH)
    frame = add_features_and_targets(frame)
    if frame["timestamp_utc"].duplicated().any():
        raise ValueError("Duplicate timestamps in final dataset")
    if len(frame) != 26304:
        raise ValueError(f"Final row count mismatch: {len(frame)}")
    return frame, {
        "dataset_name": "london_historical_forecasting_2023_2025",
        "dataset_version": "1.0.0",
        "location": {
            "location_id": "London",
            "latitude": 51.5072,
            "longitude": -0.1276,
        },
        "timezone": "UTC",
        "display_timezone": "Europe/London",
        "row_count": len(frame),
        "timestamp_range": {
            "first": frame["timestamp_utc"].min().isoformat(),
            "last": frame["timestamp_utc"].max().isoformat(),
        },
        "sources": {
            "era5": {
                "path": str(ERA5_PATH.relative_to(ROOT)),
                "classification": "reanalysis",
                "sha256": sha256(ERA5_PATH),
            },
            "cams": {
                "root": str(CAMS_ROOT.relative_to(ROOT)),
                "classification": "CAMS-derived reanalysis",
                "grid_row": 215,
                "grid_column": 248,
                "coverage": "2023-01-01 through 2024-12-31",
                "variable_names": {
                    "PM2.5": "pm2p5",
                    "PM10": "pm10",
                    "O3": "o3",
                    "SO2": "so2",
                    "NO2": "no2",
                },
            },
            "uv": {
                "path": str(UV_PATH.relative_to(ROOT)),
                "metadata_path": str(UV_METADATA.relative_to(ROOT)),
                **uv_metadata,
            },
        },
        "aqi_method": {
            "name": "CAMS-derived partial five-pollutant US EPA AQI estimate",
            "not_official_measurement": True,
            "not_daily_aqi": True,
            "pm25": "12-hour NowCast; at least 9 valid observations and 2 of the latest 3",
            "pm25_breakpoints": "EPA pre-2024 breakpoints before 2024-05-06 UTC; revised breakpoints thereafter",
            "other_breakpoints": "2018 EPA table before 2024-05-06 UTC; May 2024 EPA table thereafter",
            "pm10": "24-hour mean; at least 18 finite observations",
            "o3": "maximum of the latest eight rolling 8-hour means, each with at least 6 values, and the current 1-hour high pathway",
            "so2": "current 1-hour index below 305 ppb; completed UTC day uses 24-hour high pathway or 200 fallback",
            "no2": "latest valid 1-hour concentration",
            "gas_conversion": "24.45 L/mol at 25 C and 1 atmosphere; NO2 46.0055, SO2 64.066, O3 48.0 g/mol; exact input-float arithmetic before EPA truncation; CAMS source reference conditions not independently verified",
            "above_500": "extend the slope of the highest breakpoint segment ending at AQI 500; no cap",
            "omitted_pollutant": "CO; composite uses only available five-pollutant subindices",
            "authoritative_references": [
                "https://www.govinfo.gov/content/pkg/CFR-2025-title40-vol6/pdf/CFR-2025-title40-vol6-part58.pdf",
                "https://aqs.epa.gov/aqsweb/documents/codetables/aqi_breakpoints.html",
                "https://www.airnow.gov/sites/default/files/2020-05/aqi-technical-assistance-document-sept2018.pdf",
                "https://nepis.epa.gov/Exe/ZyPURL.cgi?Dockey=P101AP0Q.TXT",
            ],
            "project_adaptations": [
                "Hourly project estimate; not a regulatory daily AQI or measured station AQI.",
                "PM10 uses a trailing 24-hour mean with at least 18 finite values.",
                "O3 uses the maximum of the latest eight 8-hour rolling means with at least six observations and current 1-hour high pathway; not the EPA ozone NowCast or daily maximum.",
                "SO2 high 24-hour pathway and daily fallback are available only after the UTC day is complete.",
                "The composite is partial and does not include CO.",
            ],
        },
        "uv": {
            "source_status": "nasa_power_retrospective_reference_only",
            "uv_index": "retrospective hourly reference; not available as a forecast-time feature",
            "target_uv_index_t24": "retrospective NASA UV Index at exactly t+24",
            "missing_values": uv_metadata["missing_values"],
            "imputation": "none",
        },
        "forecast_only": {
            "timestamp_count": 24,
            "first": "2025-12-31T00:00:00+00:00",
            "last": "2025-12-31T23:00:00+00:00",
        },
    }


def coverage_report(frame: pd.DataFrame, metadata: dict) -> tuple[dict, str]:
    missing = frame.isna().sum()
    percentages = (missing / len(frame) * 100).round(4)

    target_columns = [
        "target_temperature_t24_c",
        "target_precipitation_t24_mm",
        "target_humidity_t24_pct",
        "target_uv_index_t24",
        "target_wind_speed_t24_kmh",
        "target_wind_direction_t24_deg",
        "target_aqi_estimate_t24",
        "target_precipitation_accumulated_t1_to_t24_mm",
        "target_rain_any_hour_t1_to_t24",
    ]

    target_availability = {}
    for year in (2023, 2024, 2025):
        year_frame = frame[frame["timestamp_utc"].dt.year == year]
        target_availability[str(year)] = {
            column: int(year_frame[column].notna().sum())
            for column in target_columns
        }

    cams_availability = {}
    for year in (2023, 2024, 2025):
        year_frame = frame[frame["timestamp_utc"].dt.year == year]
        cams_availability[str(year)] = {
            column: int(year_frame[column].notna().sum())
            for column in (
                "cams_pm25_ug_m3",
                "cams_pm10_ug_m3",
                "cams_o3_ug_m3",
                "cams_so2_ug_m3",
                "cams_no2_ug_m3",
            )
        }

    aqi_availability = {}
    for year in (2023, 2024, 2025):
        year_frame = frame[frame["timestamp_utc"].dt.year == year]
        aqi_availability[str(year)] = {
            column: int(year_frame[column].notna().sum())
            for column in (
                "epa_pm25_subindex",
                "epa_pm10_subindex",
                "epa_o3_subindex",
                "epa_so2_subindex",
                "epa_no2_subindex",
                "epa_aqi_estimate",
            )
        }

    payload = {
        "dataset": metadata,
        "missingness": {
            column: {
                "missing": int(missing[column]),
                "percent": float(percentages[column]),
            }
            for column in frame.columns
        },
        "target_availability": target_availability,
        "cams_availability": cams_availability,
        "aqi_availability": aqi_availability,
        "forecast_only_rows": {
            "count": 24,
            "timestamps": [
                timestamp.isoformat()
                for timestamp in frame["timestamp_utc"].iloc[-24:]
            ],
        },
    }

    lines = [
        "# Historical Dataset Coverage Report",
        "",
        f"- Rows: {len(frame)}",
        f"- Timestamp range: {frame['timestamp_utc'].min().isoformat()} to "
        f"{frame['timestamp_utc'].max().isoformat()}",
        "- CAMS grid: official `(215,248)` only",
        "- UV: NASA POWER retrospective gridded reference only; not a forecast-time feature",
        "",
        "## Target availability",
        "",
    ]
    for year, columns in target_availability.items():
        lines.append(f"### {year}")
        for column, count in columns.items():
            lines.append(f"- `{column}`: {count}")
        lines.append("")

    lines.extend([
        "## Forecast-only rows",
        "",
        "- 2025-12-31 00:00 UTC through 2025-12-31 23:00 UTC",
        "- No complete exact `t+24h` or next-24-hour precipitation window",
        "",
        "## CAMS availability",
        "",
    ])
    for year, columns in cams_availability.items():
        lines.append(f"### {year}")
        for column, count in columns.items():
            lines.append(f"- `{column}`: {count}")
        lines.append("")

    lines.extend([
        "## CAMS-derived EPA AQI availability",
        "",
    ])
    for year, columns in aqi_availability.items():
        lines.append(f"### {year}")
        for column, count in columns.items():
            lines.append(f"- `{column}`: {count}")
        lines.append("")

    lines.extend([
        "## Missingness",
        "",
    ])
    for column in frame.columns:
        lines.append(
            f"- `{column}`: {int(missing[column])} missing "
            f"({float(percentages[column]):.4f}%)"
        )

    return payload, "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    output_choice = parser.add_mutually_exclusive_group(required=True)
    output_choice.add_argument(
        "--candidate-dir",
        type=Path,
        help="Create a new directory for candidate outputs without replacing existing files",
    )
    output_choice.add_argument(
        "--replace-canonical",
        action="store_true",
        help="Explicitly replace the canonical dataset, metadata, and coverage reports",
    )
    args = parser.parse_args()
    if args.candidate_dir is not None:
        output_dir = args.candidate_dir.resolve()
        if output_dir.exists():
            raise FileExistsError(f"Candidate directory already exists: {output_dir}")
    frame, metadata = build_dataset()
    if args.candidate_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=False)
        output_csv = output_dir / OUTPUT_CSV.name
        output_metadata = output_dir / OUTPUT_METADATA.name
        report_json = output_dir / REPORT_JSON.name
        report_md = output_dir / REPORT_MD.name
    else:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
        output_csv, output_metadata = OUTPUT_CSV, OUTPUT_METADATA
        report_json, report_md = REPORT_JSON, REPORT_MD

    frame.to_csv(output_csv, index=False, chunksize=1024)

    data_sha256 = sha256(output_csv)
    metadata["dataset_sha256_csv"] = data_sha256
    output_metadata.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    report, markdown = coverage_report(frame, metadata)
    report_json.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    report_md.write_text(markdown, encoding="utf-8")

    print(
        json.dumps(
            {
                "dataset": str(output_csv),
                "metadata": str(output_metadata),
                "coverage_json": str(report_json),
                "coverage_markdown": str(report_md),
                "row_count": len(frame),
                "columns": len(frame.columns),
                "sha256": data_sha256,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
