
import platform
from collections import namedtuple

# --------------------------------------------------
# WINDOWS COMPATIBILITY WORKAROUND
# --------------------------------------------------

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import re
import zipfile
import tempfile
from pathlib import Path

import h5py
import numpy as np
import pandas as pd


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

CAMS_FILE = Path(
    "data/raw/cams_test/cams_pm10_2023_12_ranged.nc"
)

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

OUTPUT_DIR = Path("data/processed")

LAT_IDX = 215
LON_IDX = 248

OFFSETS = [-1, 0, 1]

YEAR = 2023
TARGET_MONTH = 12
MONTH_NAME = "December"

EXPECTED_CAMS_RECORDS = 744


# --------------------------------------------------
# 1. LOAD CAMS DECEMBER PM10
# --------------------------------------------------

print("\n========== LOADING CAMS DECEMBER PM10 ==========")

if not CAMS_FILE.exists():
    raise FileNotFoundError(CAMS_FILE)

with zipfile.ZipFile(CAMS_FILE, "r") as archive:

    bad_member = archive.testzip()

    if bad_member is not None:
        raise ValueError(
            f"CAMS ZIP integrity failure: {bad_member}"
        )

    nc_files = [
        name for name in archive.namelist()
        if name.lower().endswith(".nc")
    ]

    if len(nc_files) != 1:
        raise ValueError(
            f"Expected one NetCDF file, found: {nc_files}"
        )

    with tempfile.TemporaryDirectory(
        prefix="cams_pm10_alignment_dec_"
    ) as temp_dir:

        extracted_path = archive.extract(
            nc_files[0],
            temp_dir
        )

        with h5py.File(extracted_path, "r") as dataset:

            time_values = np.asarray(
                dataset["time"][:],
                dtype=float
            )

            pm10_values = np.asarray(
                dataset["pm10"][:, LAT_IDX, LON_IDX],
                dtype=float
            )

            time_units = dataset["time"].attrs["units"]

            if isinstance(time_units, bytes):
                time_units = time_units.decode("utf-8")

            print("CAMS time units:", time_units)

            match = re.match(
                r"\s*(seconds|minutes|hours|days)\s+since\s+(.+)",
                str(time_units),
                flags=re.IGNORECASE
            )

            if not match:
                raise ValueError(
                    f"Unsupported CAMS time units: {time_units}"
                )

            unit = match.group(1).lower()
            origin_text = match.group(2).strip()

            origin = pd.Timestamp(origin_text)

            if origin.tzinfo is None:
                origin = origin.tz_localize("UTC")
            else:
                origin = origin.tz_convert("UTC")

            time_deltas = pd.to_timedelta(
                time_values,
                unit={
                    "seconds": "s",
                    "minutes": "m",
                    "hours": "h",
                    "days": "D"
                }[unit]
            )

            cams_timestamps = origin + time_deltas


cams_df = pd.DataFrame({
    "cams_timestamp": cams_timestamps,
    "cams_pm10": pm10_values
})

cams_df = cams_df.replace(
    [np.inf, -np.inf],
    np.nan
)

cams_df = cams_df.dropna(
    subset=["cams_pm10"]
)

cams_df = cams_df[
    cams_df["cams_pm10"] >= 0
].copy()

cams_df = cams_df.sort_values(
    "cams_timestamp"
).reset_index(drop=True)

print("CAMS usable records:", len(cams_df))

if len(cams_df) != EXPECTED_CAMS_RECORDS:
    raise ValueError(
        f"Expected {EXPECTED_CAMS_RECORDS} CAMS records, "
        f"found {len(cams_df)}"
    )

if cams_df["cams_timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate CAMS timestamps found."
    )


# --------------------------------------------------
# 1A. CAMS TIMESTAMP RANGE AND CONTINUITY
# --------------------------------------------------

expected_start = pd.Timestamp(
    f"{YEAR}-{TARGET_MONTH:02d}-01 00:00:00",
    tz="UTC"
)

next_month = expected_start + pd.offsets.MonthBegin(1)

expected_end = next_month - pd.Timedelta(hours=1)

if cams_df["cams_timestamp"].min() != expected_start:
    raise ValueError(
        "Unexpected CAMS starting timestamp: "
        f"{cams_df['cams_timestamp'].min()}"
    )

if cams_df["cams_timestamp"].max() != expected_end:
    raise ValueError(
        "Unexpected CAMS ending timestamp: "
        f"{cams_df['cams_timestamp'].max()}"
    )

print("CAMS timestamp continuity check:")

expected_timestamps = pd.date_range(
    start=expected_start,
    end=expected_end,
    freq="h"
)

if not cams_df["cams_timestamp"].reset_index(
    drop=True
).equals(
    pd.Series(expected_timestamps)
):
    raise ValueError(
        "CAMS timestamps are not a continuous hourly sequence."
    )

print(
    f"PASS: {EXPECTED_CAMS_RECORDS} continuous hourly "
    f"{MONTH_NAME} CAMS records."
)


# --------------------------------------------------
# 2. LOAD FULL-YEAR AURN PM10
# --------------------------------------------------

print("\n========== LOADING FULL-YEAR AURN PM10 ==========")

if not AURN_FILE.exists():
    raise FileNotFoundError(AURN_FILE)

aurn_raw = pd.read_csv(
    AURN_FILE,
    skiprows=4
)

aurn_df = aurn_raw.iloc[:, [0, 1, 2, 3]].copy()

aurn_df.columns = [
    "date",
    "time",
    "aurn_pm10",
    "status"
]

date_text = aurn_df["date"].astype(str).str.strip()
time_text = aurn_df["time"].astype(str).str.strip()

is_24_hour = time_text.isin([
    "24:00",
    "24:00:00"
])

normalized_time = time_text.mask(
    is_24_hour,
    "00:00"
)

hour_ending = pd.to_datetime(
    date_text + " " + normalized_time,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

hour_ending.loc[is_24_hour] += pd.Timedelta(days=1)

aurn_df["timestamp"] = (
    hour_ending - pd.Timedelta(hours=1)
).dt.tz_localize("UTC")

aurn_df["aurn_pm10"] = pd.to_numeric(
    aurn_df["aurn_pm10"],
    errors="coerce"
)

aurn_df["status"] = (
    aurn_df["status"]
    .astype(str)
    .str.strip()
    .str.upper()
)

print("Raw AURN records:", len(aurn_df))

print(
    "Parsed AURN timestamps:",
    aurn_df["timestamp"].notna().sum()
)


# --------------------------------------------------
# 3. DUPLICATE AND CONFLICT AUDIT
# --------------------------------------------------

print("\n========== AURN DUPLICATE / CONFLICT AUDIT ==========")

aurn_timestamped = aurn_df[
    aurn_df["timestamp"].notna()
].copy()

duplicate_rows = aurn_timestamped[
    aurn_timestamped["timestamp"].duplicated(keep=False)
].sort_values("timestamp")

print("Timestamped AURN rows:", len(aurn_timestamped))

print("Duplicate rows:", len(duplicate_rows))

print(
    "Duplicate timestamps:",
    duplicate_rows["timestamp"].nunique()
)

if not duplicate_rows.empty:

    print("\nDUPLICATE SOURCE ROW DETAILS:")

    print(
        duplicate_rows[
            ["date", "time", "timestamp", "aurn_pm10", "status"]
        ].to_string(index=False)
    )

    conflict_summary = (
        duplicate_rows.groupby("timestamp")
        .agg(
            source_rows=("timestamp", "size"),
            distinct_values=(
                "aurn_pm10",
                lambda x: x.nunique(dropna=True)
            ),
            statuses=(
                "status",
                lambda x: " | ".join(
                    sorted(x.dropna().astype(str).unique())
                )
            )
        )
        .reset_index()
    )

    print("\nDUPLICATE TIMESTAMP SUMMARY:")

    print(conflict_summary.to_string(index=False))

    conflict_timestamps = conflict_summary[
        conflict_summary["distinct_values"] > 1
    ]

    if not conflict_timestamps.empty:

        print("\nCONFLICTING PM10 VALUES DETECTED:")

        print(conflict_timestamps.to_string(index=False))

    duplicate_output = (
        OUTPUT_DIR
        / f"cams_aurn_pm10_{MONTH_NAME.lower()}{YEAR}_duplicate_audit.csv"
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    duplicate_rows.to_csv(
        duplicate_output,
        index=False
    )

    print("Duplicate audit saved:", duplicate_output)

    raise ValueError(
        "Duplicate AURN timestamps require manual investigation. "
        "No duplicate records were averaged or discarded."
    )

print("PASS: No duplicate AURN timestamps.")


# --------------------------------------------------
# 4. RATIFIED AURN OBSERVATIONS
# --------------------------------------------------

aurn_valid = aurn_df[
    (aurn_df["status"] == "R")
    & aurn_df["aurn_pm10"].notna()
    & (aurn_df["aurn_pm10"] >= 0)
    & aurn_df["timestamp"].notna()
].copy()

aurn_valid = aurn_valid[
    ["timestamp", "aurn_pm10"]
].sort_values(
    "timestamp"
).reset_index(drop=True)

if aurn_valid["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate ratified AURN timestamps found."
    )

print(
    "Full-year ratified AURN PM10 records:",
    len(aurn_valid)
)

december_aurn_count = aurn_valid[
    (aurn_valid["timestamp"].dt.year == YEAR)
    & (aurn_valid["timestamp"].dt.month == TARGET_MONTH)
].shape[0]

print(
    f"{MONTH_NAME} ratified AURN records:",
    december_aurn_count
)


# --------------------------------------------------
# 5. ORIGINAL TIMESTAMP RANGE CHECK
# --------------------------------------------------

print("\n========== TIMESTAMP RANGE CHECK ==========")

print(
    "CAMS:",
    cams_df["cams_timestamp"].min(),
    "to",
    cams_df["cams_timestamp"].max()
)

print(
    "AURN:",
    aurn_valid["timestamp"].min(),
    "to",
    aurn_valid["timestamp"].max()
)


# --------------------------------------------------
# 6. TEST ALL THREE OFFSETS
# --------------------------------------------------

print("\n========== TESTING OFFSETS ==========")

matched_results = {}
matched_timestamp_sets = {}

for offset in OFFSETS:

    comparison = cams_df.copy()

    comparison["offset_hours"] = offset

    comparison["comparison_timestamp"] = (
        comparison["cams_timestamp"]
        + pd.Timedelta(hours=offset)
    )

    merged = comparison.merge(
        aurn_valid,
        left_on="comparison_timestamp",
        right_on="timestamp",
        how="inner",
        validate="one_to_one"
    )

    merged = merged.rename(
        columns={
            "timestamp": "aurn_timestamp"
        }
    )

    merged["error"] = (
        merged["cams_pm10"]
        - merged["aurn_pm10"]
    )

    merged["absolute_error"] = (
        merged["error"].abs()
    )

    merged["squared_error"] = (
        merged["error"] ** 2
    )

    matched_results[offset] = merged

    matched_timestamp_sets[offset] = set(
        merged["cams_timestamp"]
    )

    print(
        f"Offset {offset:+d} hour(s): "
        f"{len(merged)} matched observations"
    )


# --------------------------------------------------
# 7. COMMON ORIGINAL CAMS TIMESTAMPS
# --------------------------------------------------

common_timestamps = set.intersection(
    *matched_timestamp_sets.values()
)

print(
    "\nCommon CAMS timestamps across all offsets:",
    len(common_timestamps)
)

if not common_timestamps:
    raise ValueError(
        "No common timestamps across the three offsets."
    )

for offset in OFFSETS:

    matched_results[offset] = (
        matched_results[offset][
            matched_results[offset][
                "cams_timestamp"
            ].isin(common_timestamps)
        ]
        .sort_values("cams_timestamp")
        .reset_index(drop=True)
    )

    if len(matched_results[offset]) != len(common_timestamps):
        raise ValueError(
            f"Different row count for offset {offset:+d}."
        )


# --------------------------------------------------
# 8. SAVE THREE OFFSET DATASETS
# --------------------------------------------------

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

file_names = {
    -1: "cams_aurn_pm10_alignment_dec2023_shift_-1h.csv",
     0: "cams_aurn_pm10_alignment_dec2023_shift_+0h.csv",
     1: "cams_aurn_pm10_alignment_dec2023_shift_+1h.csv"
}

for offset in OFFSETS:

    output_path = OUTPUT_DIR / file_names[offset]

    matched_results[offset].to_csv(
        output_path,
        index=False
    )

    print("Saved:", output_path)


# --------------------------------------------------
# 9. OFFSET COMPARISON SUMMARY
# --------------------------------------------------

summary_rows = []

for offset in OFFSETS:

    result = matched_results[offset]

    cams_values = result[
        "cams_pm10"
    ].to_numpy(dtype=float)

    aurn_values = result[
        "aurn_pm10"
    ].to_numpy(dtype=float)

    errors = cams_values - aurn_values

    summary_rows.append({
        "offset_hours": offset,
        "matched_observations": len(result),
        "correlation": np.corrcoef(
            cams_values,
            aurn_values
        )[0, 1],
        "MAE": np.mean(np.abs(errors)),
        "RMSE": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors)
    })

summary = pd.DataFrame(summary_rows)

summary_path = (
    OUTPUT_DIR
    / "cams_aurn_pm10_alignment_diagnostic_dec2023.csv"
)

summary.to_csv(
    summary_path,
    index=False
)

print("\n========== OFFSET COMPARISON ==========")

print(summary.to_string(index=False))

print("\nSaved:", summary_path)


# --------------------------------------------------
# 10. ORIGINAL TIMESTAMP COMPARISON
# --------------------------------------------------

original = matched_results[0].copy()

original_path = (
    OUTPUT_DIR
    / "cams_aurn_pm10_alignment_dec2023_same_timestamp.csv"
)

original.to_csv(
    original_path,
    index=False
)

print("Saved:", original_path)


# --------------------------------------------------
# 11. HOURLY ERROR ANALYSIS
# --------------------------------------------------

original["hour"] = (
    original["cams_timestamp"].dt.hour
)

hourly = (
    original.groupby("hour")
    .agg(
        observations=("error", "count"),
        MAE=("absolute_error", "mean"),
        RMSE=(
            "squared_error",
            lambda x: np.sqrt(x.mean())
        ),
        bias=("error", "mean")
    )
    .reset_index()
)

hourly_path = (
    OUTPUT_DIR
    / "cams_aurn_pm10_alignment_dec2023_hourly.csv"
)

hourly.to_csv(
    hourly_path,
    index=False
)

print("Saved:", hourly_path)


# --------------------------------------------------
# 12. CONCENTRATION-BAND ERROR ANALYSIS
# --------------------------------------------------

bins = [
    0, 10, 20, 30, 50, 75, np.inf
]

labels = [
    "0-10",
    "10-20",
    "20-30",
    "30-50",
    "50-75",
    "75+"
]

original["concentration_band"] = pd.cut(
    original["aurn_pm10"],
    bins=bins,
    labels=labels,
    right=False
)

bands = (
    original.groupby(
        "concentration_band",
        observed=False
    )
    .agg(
        observations=("error", "count"),
        MAE=("absolute_error", "mean"),
        RMSE=(
            "squared_error",
            lambda x: np.sqrt(x.mean())
        ),
        bias=("error", "mean")
    )
    .reset_index()
)

bands_path = (
    OUTPUT_DIR
    / "cams_aurn_pm10_alignment_dec2023_concentration_bands.csv"
)

bands.to_csv(
    bands_path,
    index=False
)

print("Saved:", bands_path)


# --------------------------------------------------
# 13. DAILY ERROR ANALYSIS
# --------------------------------------------------

original["date"] = (
    original["cams_timestamp"].dt.strftime("%Y-%m-%d")
)

daily = (
    original.groupby("date")
    .agg(
        observations=("error", "count"),
        MAE=("absolute_error", "mean"),
        RMSE=(
            "squared_error",
            lambda x: np.sqrt(x.mean())
        ),
        bias=("error", "mean")
    )
    .reset_index()
)

daily_path = (
    OUTPUT_DIR
    / "cams_aurn_pm10_alignment_dec2023_daily.csv"
)

daily.to_csv(
    daily_path,
    index=False
)

print("Saved:", daily_path)


# --------------------------------------------------
# 14. FINAL VERIFICATION
# --------------------------------------------------

print("\n========== FINAL VERIFICATION ==========")

print(
    f"Configured period: {YEAR}-{TARGET_MONTH:02d} "
    f"({MONTH_NAME})"
)

print(
    f"CAMS records: {len(cams_df)}"
)

print(
    f"Ratified AURN records for {MONTH_NAME}: "
    f"{december_aurn_count}"
)

for offset in OFFSETS:

    print(
        f"Offset {offset:+d} hour(s): "
        f"{len(matched_results[offset])} rows"
    )

print(
    "\nDecember PM10 alignment diagnostic completed."
)

print(
    "All three datasets use the same original "
    "CAMS timestamps."
)

print(
    "Full-year ratified AURN observations were used "
    "for matching."
)

print(
    "No duplicate AURN timestamps were found."
)

print(
    "Original December PM10 validation CSV was not modified."
)
