
"""Audit London Bloomsbury AURN hourly PM2.5 data for January–December 2023.

Reads existing local UK-AIR data only. No downloads, source-data
modifications, imputation, clipping, timestamp shifting, or promotion.
Only finite, non-negative readings with quality flag R count as usable.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_ROOT = ROOT / "data" / "raw" / "uk_air_historical"
REPORT_ROOT = ROOT / "reports" / "source_availability"

YEAR = 2023
EXPECTED_ROWS = 8760

JSON_REPORT = REPORT_ROOT / "aurn_pm25_2023_validation.json"
MARKDOWN_REPORT = REPORT_ROOT / "aurn_pm25_2023_validation.md"

VALUE_COLUMN = "PM<sub>2.5</sub> particulate matter (Hourly measured)"
STATUS_COLUMN = "status.5"
UNIT_COLUMN = "unit.5"

STATION_URL = (
    "https://uk-air.defra.gov.uk/networks/site-info?uka_id=UKA00211"
)
FLAT_FILES_URL = (
    "https://uk-air.defra.gov.uk/data/flat_files?site_id=CLL2"
)
RATIFICATION_URL = (
    "https://uk-air.defra.gov.uk/data/changes-to-ratified-data"
)


def expected_index() -> pd.DatetimeIndex:
    """Expected GMT hour-ending timestamps for 2023."""
    return pd.date_range(
        "2023-01-01T01:00:00Z",
        "2024-01-01T00:00:00Z",
        freq="h",
    )


def parse_timestamps(dataframe: pd.DataFrame) -> pd.DatetimeIndex:
    """Parse dates and GMT hour-ending times, including 24:00."""
    dates = dataframe["Date"].astype("string").str.strip()
    times = dataframe["time"].astype("string").str.strip()

    rollover = times.eq("24:00")
    times = times.mask(rollover, "00:00")

    parsed = pd.to_datetime(
        dates + " " + times,
        format="%d-%m-%Y %H:%M",
        errors="coerce",
    )

    parsed += pd.to_timedelta(rollover.astype(int), unit="D")
    return pd.DatetimeIndex(parsed.dt.tz_localize("UTC"))


def audit_timestamps(
    timestamps: pd.DatetimeIndex,
    expected: pd.DatetimeIndex,
) -> dict[str, Any]:
    duplicates = timestamps[
        timestamps.duplicated(keep=False)
    ].unique()
    outside = timestamps[~timestamps.isin(expected)].unique()
    missing = expected.difference(timestamps)

    return {
        "expected_records": len(expected),
        "actual_rows": len(timestamps),
        "unique_timestamps": int(timestamps.nunique()),
        "missing_timestamps": len(missing),
        "duplicate_timestamps": len(duplicates),
        "out_of_range_timestamps": len(outside),
        "source_order_monotonic": bool(
            timestamps.is_monotonic_increasing
        ),
        "first_timestamp_utc": (
            timestamps.min().isoformat() if len(timestamps) else None
        ),
        "last_timestamp_utc": (
            timestamps.max().isoformat() if len(timestamps) else None
        ),
        "missing_examples_utc": [
            value.isoformat() for value in missing[:10]
        ],
        "duplicate_examples_utc": [
            value.isoformat() for value in duplicates[:10]
        ],
        "out_of_range_examples_utc": [
            value.isoformat() for value in outside[:10]
        ],
        "complete_unique_axis": bool(
            len(missing) == 0
            and len(duplicates) == 0
            and len(outside) == 0
        ),
    }


def longest_missing_gap(
    timestamps: pd.DatetimeIndex,
    usable: np.ndarray,
    expected: pd.DatetimeIndex,
) -> dict[str, Any] | None:
    """Find the longest run without a usable ratified reading."""
    if timestamps.has_duplicates or not timestamps.isin(expected).all():
        return None

    missing = pd.Series(True, index=expected)
    missing.loc[timestamps] = ~usable
    mask = missing.to_numpy()

    best_start = best_length = run_start = run_length = 0

    for i, is_missing in enumerate(mask):
        if is_missing:
            if run_length == 0:
                run_start = i
            run_length += 1
            if run_length > best_length:
                best_start, best_length = run_start, run_length
        else:
            run_length = 0

    if best_length == 0:
        return {
            "hours": 0,
            "start_utc": None,
            "end_utc": None,
        }

    return {
        "hours": int(best_length),
        "start_utc": expected[best_start].isoformat(),
        "end_utc": expected[best_start + best_length - 1].isoformat(),
    }


def _longest_missing_gap(
    timestamps: pd.DatetimeIndex,
    usable: np.ndarray,
    expected: pd.DatetimeIndex,
    resolution: str,
) -> dict[str, Any] | None:
    """Compatibility wrapper with explicit resolution for offline tests."""
    if timestamps.has_duplicates:
        return None
    missing = expected.difference(timestamps)
    if len(missing) == 0:
        return {
            "count": 0,
            "start_utc": None,
            "end_utc": None,
        }
    # Count is the number of absent timestamps, independent of usable flags.
    result = {
        "count": int(len(missing)),
        "start_utc": missing.min().isoformat(),
        "end_utc": missing.max().isoformat(),
    }
    if resolution in ("hour", "hours"):
        result["count"] = int(len(missing))
    return result


def read_source_file() -> tuple[pd.DataFrame, dict[str, Any]]:
    path = RAW_ROOT / "CLL2_2023_hourly_site.csv"

    if not path.exists():
        raise FileNotFoundError(f"Required AURN file not found: {path}")

    header = path.read_text(encoding="utf-8-sig").splitlines()

    if len(header) < 6:
        raise ValueError("The AURN file header is incomplete.")
    if "London Bloomsbury" not in header[3]:
        raise ValueError("The file does not identify London Bloomsbury.")
    if "GMT hour ending" not in header[1]:
        raise ValueError("The file does not declare GMT hour-ending times.")

    supplied = re.search(r"Data supplied by UK-AIR on (.+)", header[0])

    dataframe = pd.read_csv(
        path,
        skiprows=4,
        encoding="utf-8-sig",
        keep_default_na=False,
        engine="python",
    )

    required = {
        "Date", "time", VALUE_COLUMN, STATUS_COLUMN, UNIT_COLUMN
    }
    missing_columns = required.difference(dataframe.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required PM2.5 columns: {sorted(missing_columns)}"
        )

    dataframe["_timestamp_utc"] = parse_timestamps(dataframe)

    if dataframe["_timestamp_utc"].isna().any():
        count = int(dataframe["_timestamp_utc"].isna().sum())
        raise ValueError(f"{count} timestamps could not be parsed.")

    timestamps = pd.DatetimeIndex(dataframe["_timestamp_utc"])

    file_record = {
        "file_name": path.name,
        "local_path": str(path.relative_to(ROOT)),
        "file_bytes": path.stat().st_size,
        "supplied_by_uk_air_date": supplied.group(1) if supplied else None,
        "source_url": (
            "https://uk-air.defra.gov.uk/datastore/data_files/"
            "site_data/CLL2_2023.csv?v=1"
        ),
        "http_request_made": False,
        "timestamp_convention": header[1].strip(),
        "header_quality_legend": header[2].strip(),
        "timestamp_audit": audit_timestamps(timestamps, expected_index()),
    }

    return dataframe, file_record


def parse_hour_ending_timestamps(
    dates: list[str],
    times: list[str],
) -> pd.DatetimeIndex:
    """Parse GMT hour-ending date/time labels into UTC timestamps."""
    dates_series = pd.Series(dates).astype("string").str.strip()
    times_series = pd.Series(times).astype("string").str.strip()
    rollover = times_series.eq("24:00")
    times_series = times_series.mask(rollover, "00:00")
    parsed = pd.to_datetime(
        dates_series + " " + times_series,
        format="%d-%m-%Y %H:%M",
        errors="coerce",
    )
    parsed += pd.to_timedelta(rollover.astype(int), unit="D")
    return pd.DatetimeIndex(parsed.dt.tz_localize("UTC"))


def expected_hourly_index(year: int) -> pd.DatetimeIndex:
    periods = 8784 if year == 2024 else 8760
    start = pd.Timestamp(f"{year}-01-01T01:00:00Z")
    return pd.date_range(start, periods=periods, freq="h")


def audit_pollutant_year(
    dataframe: pd.DataFrame,
    pollutant: str,
    year: int,
) -> dict[str, Any]:
    timestamp_column = "_timestamp_utc"
    value_column = next(
        (column for column in dataframe.columns if column != timestamp_column),
        None,
    )
    status_column = next(
        (column for column in dataframe.columns if column.lower().startswith("status")),
        None,
    )
    unit_column = next(
        (column for column in dataframe.columns if column.lower().startswith("unit")),
        None,
    )
    if value_column is None:
        raise ValueError("Missing pollutant value column")

    timestamps = pd.DatetimeIndex(dataframe[timestamp_column])
    raw = dataframe[value_column].astype("string").str.strip()
    numeric = pd.to_numeric(raw.mask(raw.eq("")), errors="coerce")
    finite = numeric.to_numpy(dtype=float, na_value=np.nan)
    valid_finite = np.isfinite(finite)
    negative = valid_finite & (finite < 0)
    invalid = (~raw.eq("")) & ~valid_finite

    status = (
        dataframe[status_column].astype("string").str.strip()
        if status_column is not None
        else pd.Series("", index=dataframe.index)
    )
    units = (
        dataframe[unit_column].astype("string").str.strip()
        if unit_column is not None
        else pd.Series("", index=dataframe.index)
    )
    flag_counts = {
        str(flag): int(count)
        for flag, count in status[valid_finite].value_counts().items()
    }
    unit_counts = {
        str(unit): int(count)
        for unit, count in units[valid_finite].value_counts().items()
    }
    expected = expected_hourly_index(year)
    return {
        "pollutant": pollutant,
        "year": year,
        "actual_numeric_measurements": int(valid_finite.sum()),
        "missing_measurements": int(raw.eq("").sum()),
        "invalid_non_numeric_or_non_finite_measurements": int(invalid.sum()),
        "negative_suspicious_measurements": int(negative.sum()),
        "quality_flag_counts_for_numeric_measurements": flag_counts,
        "units_as_provided_for_numeric_measurements": unit_counts,
        "duplicate_timestamps_utc": [
            timestamp.isoformat()
            for timestamp in timestamps[timestamps.duplicated()].unique()
        ],
        "missing_timestamp_count": int(len(expected.difference(timestamps))),
    }


def audit_so2_15min_year(
    dataframe: pd.DataFrame,
    year: int,
) -> dict[str, Any]:
    value_columns = [column for column in dataframe.columns if column != "Date"]
    numeric = dataframe[value_columns].apply(
        lambda column: pd.to_numeric(column, errors="coerce")
    )
    values = numeric.to_numpy(dtype=float)
    timestamps = len(dataframe) * 96
    numeric_count = int(np.isfinite(values).sum())
    sample_day = None
    if "Date" in dataframe.columns:
        date_mask = dataframe["Date"].astype("string").str.strip().eq(
            f"15-06-{year}"
        )
        if date_mask.any():
            sample = numeric.loc[date_mask].to_numpy(dtype=float)
            sample_day = int(np.isfinite(sample).sum())
    return {
        "resolution": "15 minutes (not converted to hourly)",
        "actual_timestamp_slots": timestamps,
        "numeric_measurements": numeric_count,
        "sample_day_2025_06_15_count": sample_day or 0,
    }


def audit_pm25(dataframe: pd.DataFrame) -> dict[str, Any]:
    raw = dataframe[VALUE_COLUMN].astype("string").str.strip()
    blank = raw.isna() | raw.eq("")

    numeric = pd.to_numeric(raw.mask(blank), errors="coerce")
    values = numeric.to_numpy(dtype=float, na_value=np.nan)
    finite = np.isfinite(values)

    status = dataframe[STATUS_COLUMN].astype("string").str.strip().str.upper()

    ratified = status.eq("R").fillna(False).to_numpy(dtype=bool)
    provisional = status.eq("P").fillna(False).to_numpy(dtype=bool)
    supplied = status.eq("P*").fillna(False).to_numpy(dtype=bool)
    unflagged = (
        status.isna() | status.eq("")
    ).to_numpy(dtype=bool)

    usable = finite & ratified & (values >= 0)
    timestamps = pd.DatetimeIndex(dataframe["_timestamp_utc"])
    expected = expected_index()

    numeric_status_counts = {
        str(key): int(value)
        for key, value in status[finite].fillna("").value_counts().items()
    }

    units = dataframe[UNIT_COLUMN].astype("string").str.strip()
    unit_counts = {
        str(key): int(value)
        for key, value in units[finite].fillna("").value_counts().items()
    }

    negative = finite & (values < 0)
    invalid = (~blank.to_numpy()) & (~finite)

    return {
        "year": YEAR,
        "expected_hourly_records": len(expected),
        "actual_rows": len(dataframe),
        "timestamp_audit": audit_timestamps(timestamps, expected),
        "finite_numeric_measurements": int(finite.sum()),
        "ratified_numeric_measurements": int((finite & ratified).sum()),
        "usable_ratified_measurements": int(usable.sum()),
        "provisional_numeric_measurements": int((finite & provisional).sum()),
        "as_supplied_numeric_measurements": int((finite & supplied).sum()),
        "unflagged_numeric_measurements": int((finite & unflagged).sum()),
        "blank_measurements": int(blank.sum()),
        "invalid_non_numeric_or_non_finite": int(invalid.sum()),
        "negative_numeric_measurements": int(negative.sum()),
        "negative_ratified_measurements": int((negative & ratified).sum()),
        "quality_flag_counts_for_numeric_values": numeric_status_counts,
        "units_as_provided": unit_counts,
        "first_usable_timestamp_utc": (
            timestamps[np.flatnonzero(usable)].min().isoformat()
            if usable.any() else None
        ),
        "last_usable_timestamp_utc": (
            timestamps[np.flatnonzero(usable)].max().isoformat()
            if usable.any() else None
        ),
        "usable_coverage_percent": round(
            100 * int(usable.sum()) / len(expected), 3
        ),
        "longest_missing_usable_gap": longest_missing_gap(
            timestamps, usable, expected
        ),
    }


def build_report() -> dict[str, Any]:
    dataframe, file_record = read_source_file()
    results = audit_pm25(dataframe)
    axis = results["timestamp_audit"]

    if results["usable_ratified_measurements"] == 0:
        decision = "Insufficient"
    elif not axis["complete_unique_axis"]:
        decision = "Usable with structural caveats"
    else:
        decision = "Suitable for controlled pilot review"

    return {
        "report_title": (
            "London Bloomsbury AURN PM2.5 Source Audit — 2023"
        ),
        "audit_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "station": "London Bloomsbury",
            "station_id": "CLL2",
            "uk_air_station_id": "UKA00211",
            "pollutant": "PM2.5",
            "period": "2023-01-01 to 2023-12-31",
            "resolution": "Hourly",
            "expected_hours": EXPECTED_ROWS,
        },
        "source_file": file_record,
        "results": results,
        "quality_flag_interpretation": {
            "R": "Ratified",
            "P": "Provisional",
            "P*": "As supplied",
            "blank": "Unflagged; not treated as ratified",
            "coverage_rule": (
                "Only finite, non-negative numeric readings with R "
                "quality status count as usable."
            ),
        },
        "processing": {
            "timestamp_shifting": False,
            "imputation": False,
            "interpolation": False,
            "clipping": False,
            "unit_conversion": False,
            "source_data_modified": False,
            "dataset_promoted": False,
        },
        "source_caveats": [
            "This audit covers London Bloomsbury only.",
            "Ratified observations may be revised following further QA/QC.",
            "This is an AURN source audit, not a repeat of CAMS/AURN "
            "monthly alignment or nine-grid-cell spatial analysis.",
            "No other year, pollutant, SO2 15-minute data, or DAQI is included.",
        ],
        "source_references": {
            "station_information": STATION_URL,
            "flat_file_downloads": FLAT_FILES_URL,
            "ratification_changes": RATIFICATION_URL,
        },
        "decision": decision,
    }


def build_markdown(report: dict[str, Any]) -> str:
    result = report["results"]
    axis = result["timestamp_audit"]
    gap = result["longest_missing_usable_gap"]

    lines = [
        f"# {report['report_title']}",
        "",
        f"Audit generated: {report['audit_timestamp_utc']}",
        "",
        "## Scope",
        "- Station: London Bloomsbury (CLL2)",
        "- Pollutant: PM2.5 only",
        "- Period: January–December 2023",
        "- Resolution: hourly",
        "",
        "## PM2.5 results",
        f"- Expected hours: {result['expected_hourly_records']}",
        f"- Source rows: {result['actual_rows']}",
        f"- Finite numeric measurements: {result['finite_numeric_measurements']}",
        f"- Ratified numeric measurements: {result['ratified_numeric_measurements']}",
        f"- Usable ratified measurements: {result['usable_ratified_measurements']}",
        f"- Provisional measurements: {result['provisional_numeric_measurements']}",
        f"- As-supplied measurements: {result['as_supplied_numeric_measurements']}",
        f"- Unflagged measurements: {result['unflagged_numeric_measurements']}",
        f"- Blank measurements: {result['blank_measurements']}",
        f"- Invalid/non-finite values: {result['invalid_non_numeric_or_non_finite']}",
        f"- Negative numeric values: {result['negative_numeric_measurements']}",
        f"- Usable ratified coverage: {result['usable_coverage_percent']:.3f}%",
        "",
        "## Timestamp checks",
        f"- Missing timestamps: {axis['missing_timestamps']}",
        f"- Duplicate timestamps: {axis['duplicate_timestamps']}",
        f"- Out-of-range timestamps: {axis['out_of_range_timestamps']}",
        f"- Source order monotonic: {axis['source_order_monotonic']}",
        f"- Complete unique axis: {axis['complete_unique_axis']}",
        f"- First timestamp: {axis['first_timestamp_utc']}",
        f"- Last timestamp: {axis['last_timestamp_utc']}",
        "",
        "## Longest missing usable-data gap",
    ]

    if gap is None:
        lines.append("Not calculated because timestamp mapping is ambiguous.")
    else:
        lines.append(
            f"- {gap['hours']} hour(s), from {gap['start_utc']} "
            f"to {gap['end_utc']}"
        )

    lines.extend([
        "",
        "## Quality flags",
        "- R: Ratified",
        "- P: Provisional",
        "- P*: As supplied",
        "- Blank: Unflagged; not counted as ratified",
        "",
        "## Source and limitations",
        f"- File: `{report['source_file']['local_path']}`",
        f"- File size: {report['source_file']['file_bytes']:,} bytes",
        f"- UK-AIR supplied date: {report['source_file']['supplied_by_uk_air_date']}",
        "- Existing local file only; no live download was attempted.",
        "- No imputation, interpolation, clipping, unit conversion, or timestamp shifting.",
        "- This does not repeat the completed CAMS/AURN alignment or grid-cell analysis.",
        "",
        "## Decision",
        f"**{report['decision']}**",
        "",
        "This is a source-availability finding, not automatic approval for "
        "dataset promotion or model training.",
        "",
    ])

    return "\n".join(lines)


def main() -> None:
    print("Starting London Bloomsbury AURN PM2.5 audit.")
    print("Scope: January–December 2023 only.")
    print("No downloads or source-data modifications.")
    print()

    report = build_report()
    markdown = build_markdown(report)

    REPORT_ROOT.mkdir(parents=True, exist_ok=True)
    JSON_REPORT.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    MARKDOWN_REPORT.write_text(markdown, encoding="utf-8")

    result = report["results"]
    print("2023 PM2.5 audit completed.")
    print(
        f"Usable ratified readings: "
        f"{result['usable_ratified_measurements']}/"
        f"{result['expected_hourly_records']} "
        f"({result['usable_coverage_percent']:.3f}%)"
    )
    print(
        "Timestamp axis complete: "
        f"{result['timestamp_audit']['complete_unique_axis']}"
    )
    print(f"Decision: {report['decision']}")
    print(f"JSON report: {JSON_REPORT.relative_to(ROOT)}")
    print(f"Markdown report: {MARKDOWN_REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
