import argparse
import calendar
import os
import platform
import tempfile
import zipfile
from collections import namedtuple
from pathlib import Path

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor",
)
platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import numpy as np
import pandas as pd
import xarray as xr


ROOT = Path(__file__).resolve().parent
AURN_FILE = ROOT / "data" / "raw" / "uk_air_historical" / "CLL2_2023_hourly_site.csv"
OUTPUT_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "reports"
LAT_IDX = 215
LON_IDX = 248
OFFSETS = (-1, 0, 1)

POLLUTANTS = {
    "no2": {"variable": "no2", "value_col": 8, "status_col": 9},
    "pm25": {"variable": "pm2p5", "value_col": 17, "status_col": 18},
    "pm10": {"variable": "pm10", "value_col": 2, "status_col": 3},
    "o3": {"variable": "o3", "value_col": 14, "status_col": 15},
    "so2": {"variable": "so2", "value_col": 20, "status_col": 21},
}

REGISTER_COLUMNS = [
    "date_utc",
    "issue_type",
    "source",
    "timestamps_utc",
    "count",
    "evidence",
    "status",
    "review_note",
]

UNMATCHED_COLUMNS = [
    "source",
    "issue_type",
    "timestamp_utc",
    "cams_record_index",
    "cams_raw_value",
    "cams_value",
    "aurn_record_index",
    "aurn_source_date",
    "aurn_source_time",
    "aurn_raw_value",
    "aurn_numeric_value",
    "aurn_raw_status",
    "aurn_normalized_status",
]


def markdown_table(frame):
    headers = [str(column) for column in frame.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in frame.itertuples(index=False, name=None):
        cells = []
        for value in row:
            if pd.isna(value):
                cells.append("")
            else:
                cells.append(
                    safe_unicode(str(value)).replace("|", "\\|").replace("\n", " ")
                )
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def safe_unicode(value):
    return "".join(
        f"\\u{ord(character):04x}"
        if 0xD800 <= ord(character) <= 0xDFFF
        else character
        for character in str(value)
    )


def timestamp_text(value):
    if pd.isna(value):
        return ""
    return pd.Timestamp(value).isoformat()


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Create supplementary CAMS/AURN monthly conflict diagnostics."
    )
    parser.add_argument("--pollutant", choices=sorted(POLLUTANTS), required=True)
    parser.add_argument("--year", type=int, default=2023)
    parser.add_argument("--month", type=int, choices=range(1, 13), required=True)
    return parser.parse_args()


def read_aurn(year, month, value_col, status_col):
    print("Parsing raw AURN records", flush=True)
    raw = pd.read_csv(AURN_FILE, skiprows=4, dtype=str, keep_default_na=False)
    date_text = raw.iloc[:, 0].astype(str).str.strip()
    time_text = raw.iloc[:, 1].astype(str).str.strip()
    midnight_24 = time_text.isin(["24:00", "24:00:00"])
    normalized_time = time_text.mask(midnight_24, "00:00")
    parsed = pd.to_datetime(
        date_text + " " + normalized_time,
        format="%d-%m-%Y %H:%M",
        errors="coerce",
    )
    parsed.loc[midnight_24] += pd.Timedelta(days=1)
    timestamps = (parsed - pd.Timedelta(hours=1)).dt.tz_localize("UTC")

    raw_values = raw.iloc[:, value_col].astype(str).str.strip()
    numeric_values = pd.to_numeric(raw_values, errors="coerce")
    raw_statuses = raw.iloc[:, status_col].astype(str)
    normalized_statuses = raw_statuses.str.strip().str.upper()
    frame = pd.DataFrame(
        {
            "record_index": np.arange(len(raw), dtype=int),
            "source_date": date_text,
            "source_time": time_text,
            "timestamp": timestamps,
            "raw_value": raw_values,
            "numeric_value": numeric_values,
            "raw_status": raw_statuses,
            "normalized_status": normalized_statuses,
        }
    )
    in_month = (
        frame["timestamp"].notna()
        & (frame["timestamp"].dt.year == year)
        & (frame["timestamp"].dt.month == month)
    )
    month_rows = frame.loc[in_month].copy()
    invalid = month_rows[
        month_rows["numeric_value"].isna() | (month_rows["numeric_value"] < 0)
    ].copy()
    ratified = month_rows[
        (month_rows["normalized_status"] == "R")
        & month_rows["numeric_value"].notna()
        & (month_rows["numeric_value"] >= 0)
    ].copy()
    print(
        f"AURN raw rows in month: {len(month_rows)}; "
        f"ratified usable rows: {len(ratified)}",
        flush=True,
    )
    return month_rows, ratified, invalid


def read_cams(path, variable, year, month):
    if not path.exists():
        raise FileNotFoundError(path)
    print(f"Opening CAMS archive: {path}", flush=True)
    with tempfile.TemporaryDirectory(prefix="cams_conflict_audit_") as temp_dir:
        extracted = path
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as archive:
                bad_member = archive.testzip()
                if bad_member is not None:
                    raise ValueError(f"CAMS ZIP integrity failure: {bad_member}")
                members = [
                    name for name in archive.namelist()
                    if name.lower().endswith(".nc")
                ]
                if len(members) != 1:
                    raise ValueError(
                        f"Expected exactly one NetCDF member, found {members}"
                    )
                extracted = archive.extract(members[0], temp_dir)

        with xr.open_dataset(
            extracted,
            engine="h5netcdf",
            decode_times=False,
        ) as dataset:
            if variable not in dataset.data_vars:
                raise KeyError(
                    f"CAMS variable {variable!r} not found; "
                    f"available variables: {list(dataset.data_vars)}"
                )
            data_array = dataset[variable]
            lat_name = next(
                (name for name in data_array.dims if name.lower() in ("lat", "latitude")),
                None,
            )
            lon_name = next(
                (name for name in data_array.dims if name.lower() in ("lon", "longitude")),
                None,
            )
            time_name = next(
                (name for name in data_array.dims if "time" in name.lower()),
                None,
            )
            if lat_name is None or lon_name is None or time_name is None:
                raise ValueError(f"Unexpected CAMS dimensions: {data_array.dims}")

            if LAT_IDX >= dataset.sizes[lat_name] or LON_IDX >= dataset.sizes[lon_name]:
                raise IndexError(
                    f"Reference cell ({LAT_IDX},{LON_IDX}) is outside "
                    f"dimensions {data_array.sizes}"
                )
            print(
                f"Reading only reference cell ({LAT_IDX},{LON_IDX}); "
                f"units={data_array.attrs.get('units', 'not specified')}",
                flush=True,
            )
            raw_values = np.asarray(
                data_array.isel({lat_name: LAT_IDX, lon_name: LON_IDX})
                .transpose(time_name)
                .values
            ).copy()
            values = np.asarray(raw_values, dtype=float).copy()
            for metadata in (data_array.attrs, data_array.encoding):
                for marker_name in ("_FillValue", "missing_value"):
                    if marker_name not in metadata:
                        continue
                    try:
                        marker = float(np.asarray(metadata[marker_name]).item())
                    except (TypeError, ValueError):
                        continue
                    if np.isfinite(marker):
                        values[values == marker] = np.nan
            values[~np.isfinite(values)] = np.nan

            time_coordinate = dataset[time_name]
            time_values = np.asarray(time_coordinate.values)
            time_units = (
                time_coordinate.attrs.get("units")
                or time_coordinate.encoding.get("units")
                or ""
            )
            if isinstance(time_units, bytes):
                time_units = time_units.decode("utf-8")
            if "since" not in str(time_units).lower():
                raise ValueError(f"Unexpected CAMS time units: {time_units}")
            unit_text, origin_text = str(time_units).split("since", 1)
            if unit_text.strip().lower() not in ("hour", "hours", "h"):
                raise ValueError(f"Expected hourly CAMS time units, got {time_units}")
            origin = pd.Timestamp(origin_text.strip())
            if origin.tzinfo is None:
                origin = origin.tz_localize("UTC")
            timestamps = origin + pd.to_timedelta(time_values, unit="h")
            units = data_array.attrs.get("units", "not specified")

    if len(timestamps) != len(values):
        raise ValueError("CAMS timestamp/value lengths differ")
    frame = pd.DataFrame(
        {
            "record_index": np.arange(len(values), dtype=int),
            "timestamp": timestamps,
            "raw_value": [str(value) for value in raw_values],
            "value": values,
        }
    )
    in_month = (
        frame["timestamp"].notna()
        & (frame["timestamp"].dt.year == year)
        & (frame["timestamp"].dt.month == month)
    )
    month_rows = frame.loc[in_month].copy()
    print(f"CAMS raw rows in month: {len(month_rows)}", flush=True)
    return month_rows, units, str(time_units)


def add_issue(
    register,
    issue_type,
    source,
    timestamps=(),
    evidence="",
    status="UNRESOLVED",
    date=None,
    count=None,
):
    timestamp_values = sorted(set(pd.Timestamp(value) for value in timestamps if not pd.isna(value)))
    if date is None and timestamp_values:
        date = timestamp_values[0].date().isoformat()
    register.append(
        {
            "date_utc": date or "",
            "issue_type": issue_type,
            "source": source,
            "timestamps_utc": "; ".join(timestamp_text(value) for value in timestamp_values),
            "count": len(timestamp_values) if count is None else count,
            "evidence": evidence,
            "status": status,
            "review_note": "",
        }
    )


def group_timestamps_by_date(timestamps):
    grouped = {}
    for value in timestamps:
        stamp = pd.Timestamp(value)
        grouped.setdefault(stamp.date().isoformat(), []).append(stamp)
    return grouped


def add_timestamp_group_issues(register, issue_type, source, timestamps, evidence_prefix):
    grouped = group_timestamps_by_date(timestamps)
    if not grouped:
        add_issue(
            register,
            issue_type,
            source,
            evidence=f"No {issue_type.lower().replace('_', ' ')} detected.",
            status="PASS",
        )
        return
    for date, values in sorted(grouped.items()):
        add_issue(
            register,
            issue_type,
            source,
            values,
            evidence=f"{evidence_prefix}; {len(values)} affected timestamp(s).",
            date=date,
        )


def duplicate_groups(frame):
    if frame.empty:
        return []
    duplicated = frame[frame["timestamp"].duplicated(keep=False)]
    return [
        (pd.Timestamp(timestamp), int(count))
        for timestamp, count in duplicated.groupby("timestamp").size().items()
    ]


def gap_groups(frame):
    timestamps = sorted(set(pd.Timestamp(value) for value in frame["timestamp"].dropna()))
    gaps = []
    for left, right in zip(timestamps, timestamps[1:]):
        difference = right - left
        if difference > pd.Timedelta(hours=1):
            missing = pd.date_range(
                left + pd.Timedelta(hours=1),
                right - pd.Timedelta(hours=1),
                freq="h",
            )
            gaps.append((left, right, list(missing)))
    return gaps


def non_monotonic_timestamps(frame):
    timestamps = list(frame.sort_values("record_index")["timestamp"].dropna())
    return [
        (pd.Timestamp(previous), pd.Timestamp(current))
        for previous, current in zip(timestamps, timestamps[1:])
        if current < previous
    ]


def metrics(frame):
    if frame.empty:
        return {
            "matched_records": 0,
            "correlation": np.nan,
            "mae": np.nan,
            "rmse": np.nan,
            "bias": np.nan,
        }
    cams = frame["CAMS"].to_numpy(dtype=float)
    aurn = frame["AURN"].to_numpy(dtype=float)
    errors = cams - aurn
    correlation = (
        np.corrcoef(cams, aurn)[0, 1]
        if len(frame) >= 2 and np.std(cams) > 0 and np.std(aurn) > 0
        else np.nan
    )
    return {
        "matched_records": len(frame),
        "correlation": correlation,
        "mae": float(np.mean(np.abs(errors))),
        "rmse": float(np.sqrt(np.mean(errors ** 2))),
        "bias": float(np.mean(errors)),
    }


def compare_offsets(cams, aurn, expected_times):
    cam_duplicate_times = set(
        cams.loc[cams["timestamp"].duplicated(keep=False), "timestamp"]
    )
    aurn_duplicate_times = set(
        aurn.loc[aurn["timestamp"].duplicated(keep=False), "timestamp"]
    )
    cams_usable = cams[
        cams["value"].notna() & ~cams["timestamp"].isin(cam_duplicate_times)
    ].rename(columns={"timestamp": "cams_timestamp", "value": "CAMS"})
    aurn_usable = aurn[
        ~aurn["timestamp"].isin(aurn_duplicate_times)
    ][["timestamp", "numeric_value"]].rename(
        columns={"timestamp": "aurn_timestamp", "numeric_value": "AURN"}
    )

    candidates = {}
    for shift in OFFSETS:
        shifted = cams_usable.copy()
        shifted["comparison_timestamp"] = (
            shifted["cams_timestamp"] + pd.Timedelta(hours=shift)
        )
        candidates[shift] = shifted.merge(
            aurn_usable,
            left_on="comparison_timestamp",
            right_on="aurn_timestamp",
            how="inner",
            validate="one_to_one",
        )
        candidates[shift]["error"] = (
            candidates[shift]["CAMS"] - candidates[shift]["AURN"]
        )

    sets_by_shift = {
        shift: set(frame["cams_timestamp"])
        for shift, frame in candidates.items()
    }
    common_times = set.intersection(*(sets_by_shift[shift] for shift in OFFSETS))

    common_records = cams_usable[
        cams_usable["cams_timestamp"].isin(common_times)
    ][["cams_timestamp", "CAMS"]].copy()
    for shift in OFFSETS:
        selected = candidates[shift][
            candidates[shift]["cams_timestamp"].isin(common_times)
        ][["cams_timestamp", "comparison_timestamp", "AURN", "error"]].copy()
        suffix = f"{shift:+d}h"
        selected = selected.rename(
            columns={
                "comparison_timestamp": f"aurn_timestamp_{suffix}",
                "AURN": f"AURN_{suffix}",
                "error": f"error_{suffix}",
            }
        )
        common_records = common_records.merge(
            selected,
            on="cams_timestamp",
            how="left",
            validate="one_to_one",
        )

    summary_rows = []
    for shift in OFFSETS:
        selected = candidates[shift][
            candidates[shift]["cams_timestamp"].isin(common_times)
        ].copy()
        selected["AURN"] = selected["AURN"].astype(float)
        selected["CAMS"] = selected["CAMS"].astype(float)
        result = metrics(selected[["CAMS", "AURN"]])
        summary_rows.append(
            {
                "shift_hours": shift,
                "common_records": result["matched_records"],
                "correlation": result["correlation"],
                "mae": result["mae"],
                "rmse": result["rmse"],
                "bias": result["bias"],
            }
        )
    summary = pd.DataFrame(summary_rows)

    daily_rows = []
    daily_common = {}
    for day in sorted(set(pd.Timestamp(value).date() for value in expected_times)):
        day_sets = {
            shift: {
                timestamp
                for timestamp in sets_by_shift[shift]
                if pd.Timestamp(timestamp).date() == day
            }
            for shift in OFFSETS
        }
        common_day = set.intersection(*(day_sets[shift] for shift in OFFSETS))
        daily_common[day] = common_day
        for shift in OFFSETS:
            selected = candidates[shift][
                candidates[shift]["cams_timestamp"].isin(common_day)
            ].copy()
            result = metrics(selected[["CAMS", "AURN"]])
            daily_rows.append(
                {
                    "date_utc": day.isoformat(),
                    "shift_hours": shift,
                    "common_records": result["matched_records"],
                    "correlation": result["correlation"],
                    "mae": result["mae"],
                    "rmse": result["rmse"],
                    "bias": result["bias"],
                    "analysis_scope": "supplementary common-record diagnostic; not official daily validation",
                }
            )
    daily_alignment = pd.DataFrame(daily_rows)
    return common_records, summary, daily_alignment, candidates, daily_common


def build_register(cams, aurn_raw, aurn_ratified, aurn_invalid, expected_times,
                   candidates, daily_alignment, daily_common):
    register = []

    cam_duplicates = duplicate_groups(cams)
    if cam_duplicates:
        for timestamp, count in cam_duplicates:
            add_issue(
                register,
                "DUPLICATE_CAMS_TIMESTAMP_RAW",
                "CAMS",
                [timestamp],
                evidence=f"{count} raw CAMS rows have this timestamp.",
            )
    else:
        add_issue(register, "DUPLICATE_CAMS_TIMESTAMP_RAW", "CAMS",
                  evidence="No duplicate raw CAMS timestamps detected.", status="PASS")

    raw_aurn_duplicates = duplicate_groups(aurn_raw)
    if raw_aurn_duplicates:
        for timestamp, count in raw_aurn_duplicates:
            add_issue(
                register,
                "DUPLICATE_AURN_TIMESTAMP_RAW",
                "AURN",
                [timestamp],
                evidence=f"{count} raw AURN rows have this parsed timestamp.",
            )
    else:
        add_issue(register, "DUPLICATE_AURN_TIMESTAMP_RAW", "AURN",
                  evidence="No duplicate parsed raw AURN timestamps detected.", status="PASS")

    ratified_duplicates = duplicate_groups(aurn_ratified)
    if ratified_duplicates:
        for timestamp, count in ratified_duplicates:
            add_issue(
                register,
                "DUPLICATE_AURN_TIMESTAMP_RATIFIED",
                "AURN",
                [timestamp],
                evidence=f"{count} usable ratified AURN rows have this timestamp.",
            )
    else:
        add_issue(register, "DUPLICATE_AURN_TIMESTAMP_RATIFIED", "AURN",
                  evidence="No duplicate timestamps remain after AURN filters.", status="PASS")

    cam_times = set(cams["timestamp"])
    ratified_times = set(aurn_ratified["timestamp"])
    unmatched_cams = sorted(cam_times - ratified_times)
    unmatched_aurn = sorted(ratified_times - cam_times)
    for issue_type, source, timestamps, evidence_prefix in (
        (
            "UNMATCHED_CAMS_TIMESTAMP",
            "CAMS",
            unmatched_cams,
            "CAMS timestamp has no ratified usable AURN timestamp",
        ),
        (
            "UNMATCHED_AURN_TIMESTAMP",
            "AURN",
            unmatched_aurn,
            "Ratified usable AURN timestamp has no CAMS timestamp",
        ),
    ):
        grouped = group_timestamps_by_date(timestamps)
        if not grouped:
            add_issue(
                register,
                issue_type,
                source,
                evidence=f"No {issue_type.lower().replace('_', ' ')} detected.",
                status="PASS",
            )
            continue
        for date, values in sorted(grouped.items()):
            raw_evidence = []
            for timestamp in sorted(set(values)):
                raw_rows = aurn_raw[aurn_raw["timestamp"] == timestamp]
                if raw_rows.empty:
                    raw_evidence.append(
                        f"{timestamp_text(timestamp)}: no parsed raw AURN row"
                    )
                else:
                    for row in raw_rows.itertuples(index=False):
                        raw_evidence.append(
                            f"{timestamp_text(timestamp)}: AURN record "
                            f"{row.record_index}, source={row.source_date} "
                            f"{row.source_time}, raw_value={row.raw_value!r}, "
                            f"numeric_value={row.numeric_value!r}, "
                            f"raw_status={row.raw_status!r}"
                        )
            add_issue(
                register,
                issue_type,
                source,
                values,
                evidence=evidence_prefix + "; " + " | ".join(raw_evidence),
                date=date,
            )

    cams_invalid = cams[cams["value"].isna()]["timestamp"].tolist()
    add_timestamp_group_issues(
        register,
        "INVALID_CAMS_READING",
        "CAMS",
        cams_invalid,
        "CAMS reference-cell reading is non-finite or a missing-value marker",
    )
    if aurn_invalid.empty:
        add_issue(
            register,
            "INVALID_AURN_READING",
            "AURN",
            evidence="No nonnumeric, missing, or negative raw AURN values detected.",
            status="PASS",
        )
    else:
        for date, rows in aurn_invalid.groupby(
            aurn_invalid["timestamp"].dt.date, sort=True
        ):
            timestamps = rows["timestamp"].tolist()
            details = [
                f"{timestamp_text(row.timestamp)} raw_value={row.raw_value!r} "
                f"status={row.raw_status!r}"
                for row in rows.itertuples(index=False)
            ]
            register.append(
                {
                    "date_utc": date.isoformat(),
                    "issue_type": "INVALID_AURN_READING",
                    "source": "AURN",
                    "timestamps_utc": "; ".join(
                        timestamp_text(value) for value in sorted(set(timestamps))
                    ),
                    "count": len(rows),
                    "evidence": " | ".join(details),
                    "status": "UNRESOLVED",
                    "review_note": "",
                }
            )

    expected_set = set(expected_times)
    missing_cams = sorted(expected_set - cam_times)
    missing_aurn_raw = sorted(expected_set - set(aurn_raw["timestamp"]))
    missing_aurn_ratified = sorted(expected_set - ratified_times)
    add_timestamp_group_issues(
        register,
        "MISSING_EXPECTED_HOUR_CAMS",
        "CAMS",
        missing_cams,
        "Expected calendar hour is absent from raw CAMS timestamps",
    )
    add_timestamp_group_issues(
        register,
        "MISSING_EXPECTED_HOUR_AURN_RAW",
        "AURN",
        missing_aurn_raw,
        "Expected calendar hour is absent from parsed raw AURN timestamps",
    )
    add_timestamp_group_issues(
        register,
        "MISSING_RATIFIED_AURN_HOUR",
        "AURN",
        missing_aurn_ratified,
        "Expected calendar hour has no usable ratified AURN reading",
    )

    for source, frame in (("CAMS", cams), ("AURN_RAW", aurn_raw),
                          ("AURN_RATIFIED", aurn_ratified)):
        gaps = gap_groups(frame)
        if not gaps:
            add_issue(
                register,
                f"TIMESTAMP_DISCONTINUITY_{source}",
                source,
                evidence="No gap greater than one hour between unique timestamps.",
                status="PASS",
            )
        for left, right, missing in gaps:
            add_issue(
                register,
                f"TIMESTAMP_DISCONTINUITY_{source}",
                source,
                missing,
                evidence=(
                    f"Gap from {timestamp_text(left)} to {timestamp_text(right)}; "
                    f"{len(missing)} intervening expected hour(s)."
                ),
                date=left.date().isoformat(),
            )
        order_breaks = non_monotonic_timestamps(frame)
        if not order_breaks:
            add_issue(
                register,
                f"NON_MONOTONIC_TIMESTAMP_ORDER_{source}",
                source,
                evidence="Source timestamps are nondecreasing in record order.",
                status="PASS",
            )
        for previous, current in order_breaks:
            add_issue(
                register,
                f"NON_MONOTONIC_TIMESTAMP_ORDER_{source}",
                source,
                [previous, current],
                evidence="A source timestamp precedes the immediately previous record.",
            )

    expected_count = len(expected_times)
    cams_unique_count = len(cam_times)
    aurn_raw_unique_count = aurn_raw["timestamp"].nunique()
    ratified_unique_count = len(ratified_times)
    exact_match_times = set(candidates[0]["cams_timestamp"])
    matched_count = len(exact_match_times)
    coverage = (matched_count / expected_count * 100) if expected_count else 0.0
    if matched_count < expected_count:
        add_issue(
            register,
            "LOW_COVERAGE_CLASSIFICATION_UNRESOLVED",
            "CAMS/AURN",
            evidence=(
                f"Matched {matched_count}/{expected_count} expected hours "
                f"({coverage:.2f}%). No low-coverage threshold is defined; "
                "numeric evidence only."
            ),
            status="UNRESOLVED",
            count=expected_count - matched_count,
        )
    else:
        add_issue(
            register,
            "LOW_COVERAGE_CLASSIFICATION_UNRESOLVED",
            "CAMS/AURN",
            evidence=(
                f"Matched {matched_count}/{expected_count} expected hours "
                f"({coverage:.2f}%). Coverage is complete; no threshold was applied."
            ),
            status="PASS",
            count=0,
        )

    for day in sorted(daily_common):
        expected_day_count = sum(pd.Timestamp(value).date() == day for value in expected_times)
        exact_day_count = sum(
            pd.Timestamp(value).date() == day
            for value in exact_match_times
        )
        if exact_day_count < expected_day_count:
            day_timestamps = [
                value for value in expected_times
                if pd.Timestamp(value).date() == day
                and value not in exact_match_times
            ]
            add_issue(
                register,
                "INCOMPLETE_DAILY_MATCH_COVERAGE",
                "CAMS/AURN",
                day_timestamps,
                evidence=(
                    f"{exact_day_count}/{expected_day_count} expected hours "
                    "have exact usable matches; this is a count, not a low-coverage threshold."
                ),
                date=day.isoformat(),
                count=expected_day_count - exact_day_count,
            )

        day_rows = daily_alignment[daily_alignment["date_utc"] == day.isoformat()]
        by_shift = {
            int(row.shift_hours): row
            for row in day_rows.itertuples(index=False)
        }
        if len(by_shift) == 3 and daily_common[day]:
            baseline = by_shift[0]
            evidence_parts = []
            changed = False
            for shift in (-1, 1):
                row = by_shift[shift]
                deltas = {}
                for field in ("correlation", "mae", "rmse", "bias"):
                    left = getattr(row, field)
                    right = getattr(baseline, field)
                    if pd.isna(left) and pd.isna(right):
                        delta = np.nan
                    elif pd.isna(left) or pd.isna(right):
                        delta = np.nan
                        changed = True
                    else:
                        delta = float(left - right)
                        changed = changed or delta != 0
                    deltas[field] = delta
                evidence_parts.append(
                    f"{shift:+d}h deltas vs 0h: "
                    + ", ".join(
                        f"{field}={deltas[field]:.6g}"
                        if pd.notna(deltas[field]) else f"{field}=NA"
                        for field in ("correlation", "mae", "rmse", "bias")
                    )
                )
            if changed:
                add_issue(
                    register,
                    "DAILY_ALIGNMENT_MATERIALITY_UNRESOLVED",
                    "CAMS/AURN",
                    [pd.Timestamp(day, tz="UTC")],
                    evidence=(
                        f"{len(daily_common[day])} original CAMS timestamp(s) "
                        "shared by all offsets; " + "; ".join(evidence_parts)
                        + ". No material-difference threshold is defined."
                    ),
                    status="UNRESOLVED",
                    date=day.isoformat(),
                    count=len(daily_common[day]),
                )

    return register, {
        "expected_hours": expected_count,
        "cams_raw_records": len(cams),
        "cams_unique_timestamps": cams_unique_count,
        "cams_valid_readings": int(cams["value"].notna().sum()),
        "aurn_raw_records": len(aurn_raw),
        "aurn_raw_unique_timestamps": aurn_raw_unique_count,
        "aurn_ratified_usable_records": len(aurn_ratified),
        "aurn_ratified_unique_timestamps": ratified_unique_count,
        "exact_timestamp_matches": matched_count,
        "exact_match_coverage_percent": coverage,
        "unmatched_cams_timestamps": len(unmatched_cams),
        "unmatched_aurn_timestamps": len(unmatched_aurn),
    }


def build_unmatched_rows(cams, aurn_raw, aurn_ratified):
    rows = []
    cams_by_time = {
        timestamp: group
        for timestamp, group in cams.groupby("timestamp", sort=True)
    }
    aurn_raw_by_time = {
        timestamp: group
        for timestamp, group in aurn_raw.groupby("timestamp", sort=True)
    }
    cam_times = set(cams["timestamp"])
    ratified_times = set(aurn_ratified["timestamp"])

    def append_row(source, issue_type, timestamp, cam_row=None, aurn_row=None):
        rows.append(
            {
                "source": source,
                "issue_type": issue_type,
                "timestamp_utc": timestamp_text(timestamp),
                "cams_record_index": (
                    int(cam_row["record_index"]) if cam_row is not None else ""
                ),
                "cams_raw_value": cam_row["raw_value"] if cam_row is not None else "",
                "cams_value": cam_row["value"] if cam_row is not None else "",
                "aurn_record_index": (
                    int(aurn_row["record_index"]) if aurn_row is not None else ""
                ),
                "aurn_source_date": aurn_row["source_date"] if aurn_row is not None else "",
                "aurn_source_time": aurn_row["source_time"] if aurn_row is not None else "",
                "aurn_raw_value": aurn_row["raw_value"] if aurn_row is not None else "",
                "aurn_numeric_value": (
                    aurn_row["numeric_value"] if aurn_row is not None else ""
                ),
                "aurn_raw_status": aurn_row["raw_status"] if aurn_row is not None else "",
                "aurn_normalized_status": (
                    aurn_row["normalized_status"] if aurn_row is not None else ""
                ),
            }
        )

    for timestamp in sorted(cam_times - ratified_times):
        cam_group = cams_by_time[timestamp]
        aurn_group = aurn_raw_by_time.get(timestamp)
        if aurn_group is None or aurn_group.empty:
            for _, cam_row in cam_group.iterrows():
                append_row(
                    "CAMS",
                    "UNMATCHED_CAMS_TIMESTAMP",
                    timestamp,
                    cam_row=cam_row,
                )
        else:
            for _, cam_row in cam_group.iterrows():
                for _, aurn_row in aurn_group.iterrows():
                    append_row(
                        "CAMS",
                        "UNMATCHED_CAMS_TIMESTAMP",
                        timestamp,
                        cam_row=cam_row,
                        aurn_row=aurn_row,
                    )

    for timestamp in sorted(ratified_times - cam_times):
        for _, aurn_row in aurn_raw_by_time[timestamp].iterrows():
            append_row(
                "AURN",
                "UNMATCHED_AURN_TIMESTAMP",
                timestamp,
                aurn_row=aurn_row,
            )
    return pd.DataFrame(rows, columns=UNMATCHED_COLUMNS)


def build_report(pollutant, year, month, variable, units, time_units, summary,
                 daily_alignment, register, coverage, paths, unmatched):
    month_name = calendar.month_name[month]
    status_counts = (
        pd.DataFrame(register)["status"].value_counts().rename_axis("status")
        .reset_index(name="issues_or_checks")
    )
    unmatched_cams = unmatched[
        (unmatched["source"] == "CAMS")
        & unmatched["timestamp_utc"].str.startswith(f"{year}-{month:02d}-")
    ]
    aurn_evidence = unmatched_cams[
        [
            "timestamp_utc",
            "aurn_record_index",
            "aurn_source_date",
            "aurn_source_time",
            "aurn_raw_value",
            "aurn_numeric_value",
            "aurn_raw_status",
            "aurn_normalized_status",
        ]
    ].copy()
    for column in aurn_evidence.columns:
        aurn_evidence[column] = aurn_evidence[column].replace("", "(blank)")

    lines = [
        f"# {month_name} {year} {pollutant.upper()} supplementary conflict audit",
        "",
        "This is a supplementary timestamp/conflict audit. It does not replace or modify "
        "the existing validation, metrics, or official 0-hour baseline.",
        "",
        "## Method and source conventions",
        f"- CAMS variable: `{variable}`; reported units: `{units}`.",
        f"- CAMS time units: `{time_units}`; CAMS timestamps are not shifted in the official baseline.",
        f"- Original CAMS reference cell: `({LAT_IDX},{LON_IDX})`.",
        "- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.",
        "- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.",
        "- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.",
        "- Offset results are supplementary diagnostics; 0h remains the official baseline.",
        "",
        "## Coverage",
        "",
        markdown_table(pd.DataFrame([coverage]).round(4)),
        "",
        "Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.",
        "",
        "## Common-record offset comparison",
        "",
        markdown_table(summary.round(4)),
        "",
        "All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.",
        "",
        "## Raw AURN records for unmatched CAMS timestamps",
        "",
    ]
    if aurn_evidence.empty:
        lines.append("No raw AURN rows were found at the unmatched CAMS timestamps.")
    else:
        lines.append(markdown_table(aurn_evidence))
    lines.extend(
        [
            "",
            "The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.",
            "",
            "## Conflict register checks and status counts",
            "",
            markdown_table(status_counts),
            "",
            "The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.",
            "",
            "## Supplementary daily common-record alignment",
            "",
            markdown_table(daily_alignment.round(4)),
            "",
            "These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.",
            "",
            "## Supplementary outputs",
        ]
    )
    for path in paths:
        relative = path.relative_to(ROOT).as_posix()
        lines.append(f"- [{relative}](../{relative})")
    return "\n".join(lines) + "\n"


def run_audit(pollutant, year, month):
    if year != 2023:
        raise ValueError("This audit currently supports the 2023 source archive only.")
    config = POLLUTANTS[pollutant]
    month_name = calendar.month_name[month].lower()
    archive = ROOT / "data" / "raw" / "cams_test" / (
        f"cams_{pollutant}_2023_{month:02d}_ranged.nc"
    )
    stem = f"cams_aurn_{pollutant}_conflict_audit_{month_name}{year}"
    paths = [
        OUTPUT_DIR / f"{stem}_unmatched_timestamps.csv",
        OUTPUT_DIR / f"{stem}_alignment_common_records.csv",
        OUTPUT_DIR / f"{stem}_alignment_common_summary.csv",
        OUTPUT_DIR / f"{stem}_daily_alignment.csv",
        OUTPUT_DIR / f"{stem}_conflict_register.csv",
        REPORT_DIR / f"{pollutant}_{month_name}{year}_conflict_audit.md",
    ]
    if any(path.exists() for path in paths):
        existing = [str(path) for path in paths if path.exists()]
        raise FileExistsError(
            "Refusing to overwrite supplementary audit output(s): "
            + ", ".join(existing)
        )

    expected_count = calendar.monthrange(year, month)[1] * 24
    start = pd.Timestamp(year, month, 1, tz="UTC")
    expected_times = pd.date_range(start=start, periods=expected_count, freq="h")

    aurn_raw, aurn_ratified, aurn_invalid = read_aurn(
        year,
        month,
        config["value_col"],
        config["status_col"],
    )
    cams, units, time_units = read_cams(
        archive,
        config["variable"],
        year,
        month,
    )

    print("Comparing exact timestamps and offset diagnostics", flush=True)
    common_records, common_summary, daily_alignment, candidates, daily_common = (
        compare_offsets(cams, aurn_ratified, expected_times)
    )
    unmatched = build_unmatched_rows(cams, aurn_raw, aurn_ratified)
    register, coverage = build_register(
        cams,
        aurn_raw,
        aurn_ratified,
        aurn_invalid,
        expected_times,
        candidates,
        daily_alignment,
        daily_common,
    )
    print("Writing supplementary audit outputs", flush=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    unmatched.to_csv(paths[0], index=False)
    common_records.to_csv(paths[1], index=False)
    common_summary.to_csv(paths[2], index=False)
    daily_alignment.to_csv(paths[3], index=False)
    pd.DataFrame(register, columns=REGISTER_COLUMNS).to_csv(paths[4], index=False)
    report_text = build_report(
            pollutant,
            year,
            month,
            config["variable"],
            units,
            time_units,
            common_summary,
            daily_alignment,
            register,
            coverage,
            paths[:5],
            unmatched,
        )
    paths[5].write_text(safe_unicode(report_text), encoding="utf-8")
    for path in paths:
        print(f"Created: {path.relative_to(ROOT).as_posix()}", flush=True)
    print(
        f"Common records per offset: {common_summary['common_records'].tolist()}",
        flush=True,
    )
    print(
        "Unmatched timestamps: "
        f"CAMS={coverage['unmatched_cams_timestamps']}, "
        f"AURN={coverage['unmatched_aurn_timestamps']}",
        flush=True,
    )


def main():
    args = parse_arguments()
    run_audit(args.pollutant, args.year, args.month)


if __name__ == "__main__":
    main()