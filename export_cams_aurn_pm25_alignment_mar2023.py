
import platform
from collections import namedtuple

# Windows compatibility workaround — must run before h5py, numpy and pandas.
platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)
platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import os
import re
import zipfile
import tempfile
import h5py
import numpy as np
import pandas as pd

print("\n========== EXPORT CAMS-AURN PM2.5 ALIGNMENT: MARCH 2023 ==========")

CAMS_PATH = "data/raw/cams_test/cams_pm25_2023_03_ranged.nc"
AURN_PATH = "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
OUTPUT_DIR = "data/processed"

LAT_IDX = 215
LON_IDX = 248

AURN_VALUE_COL = 17
AURN_STATUS_COL = 18

START = pd.Timestamp("2023-03-01 00:00:00", tz="UTC")
END = pd.Timestamp("2023-04-01 00:00:00", tz="UTC")

OFFSETS = [-1, 0, 1]

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ------------------------------------------------------------
# LOAD CAMS
# ------------------------------------------------------------

print("\nReading CAMS archive...")

temp_path = None

try:
    with zipfile.ZipFile(CAMS_PATH, "r") as archive:
        nc_names = [
            name for name in archive.namelist()
            if name.endswith(".nc")
        ]

        if not nc_names:
            raise RuntimeError("No NetCDF file found in CAMS archive.")

        with tempfile.NamedTemporaryFile(
            suffix=".nc", delete=False
        ) as temp_file:
            temp_path = temp_file.name

            with archive.open(nc_names[0]) as source:
                while True:
                    chunk = source.read(8 * 1024 * 1024)
                    if not chunk:
                        break
                    temp_file.write(chunk)

    print("NetCDF extracted to temporary disk storage.")

    with h5py.File(temp_path, "r") as dataset:
        print("CAMS variables:", list(dataset.keys()))

        time_values = np.asarray(dataset["time"][:], dtype=float)
        time_units = dataset["time"].attrs["units"]

        if isinstance(time_units, bytes):
            time_units = time_units.decode("utf-8")

        print("CAMS time units:", time_units)

        match = re.search(r"hours since (.+)", time_units)

        if not match:
            raise ValueError(f"Unsupported CAMS time units: {time_units}")

        origin = pd.Timestamp(match.group(1)).tz_localize("UTC")

        timestamps = (
            origin + pd.to_timedelta(time_values, unit="h")
        )

        values = np.asarray(
            dataset["pm2p5"][:, LAT_IDX, LON_IDX],
            dtype=float
        )

    cams = pd.DataFrame({
        "cams_timestamp": timestamps,
        "cams_pm25": values
    })

finally:
    if temp_path and os.path.exists(temp_path):
        os.remove(temp_path)

cams = cams[
    (cams["cams_timestamp"] >= START)
    & (cams["cams_timestamp"] < END)
].copy()

cams = cams.dropna(subset=["cams_pm25"])
cams = cams[cams["cams_pm25"] >= 0]
cams = cams.sort_values("cams_timestamp").reset_index(drop=True)

print("CAMS March usable records:", len(cams))

# ------------------------------------------------------------
# LOAD FULL-YEAR AURN
# ------------------------------------------------------------

print("\nLOADING FULL-YEAR AURN PM2.5...")

aurn_raw = pd.read_csv(
    AURN_PATH,
    skiprows=4,
    header=None,
    low_memory=False
)

print("Raw AURN records:", len(aurn_raw))

aurn = aurn_raw[
    [0, 1, AURN_VALUE_COL, AURN_STATUS_COL]
].copy()

aurn.columns = ["date", "time", "aurn_pm25", "status"]

aurn["aurn_pm25"] = pd.to_numeric(
    aurn["aurn_pm25"], errors="coerce"
)

date_time = (
    aurn["date"].astype(str).str.strip()
    + " "
    + aurn["time"].astype(str).str.strip()
)

date_time = date_time.str.replace(
    r"\b24:00\b", "00:00", regex=True
)

parsed_timestamps = pd.to_datetime(
    date_time,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

is_24_hour = (
    aurn["time"].astype(str).str.strip() == "24:00"
)

parsed_timestamps.loc[is_24_hour] += pd.Timedelta(days=1)

# AURN hour-ending convention: subtract one hour exactly once.
aurn["aurn_timestamp"] = (
    parsed_timestamps - pd.Timedelta(hours=1)
).dt.tz_localize("UTC")

print(
    "Successfully parsed AURN timestamps:",
    aurn["aurn_timestamp"].notna().sum()
)

aurn = aurn[
    (aurn["status"] == "R")
    & aurn["aurn_timestamp"].notna()
    & aurn["aurn_pm25"].notna()
    & (aurn["aurn_pm25"] >= 0)
].copy()

aurn = aurn[
    ["aurn_timestamp", "aurn_pm25"]
].sort_values("aurn_timestamp").reset_index(drop=True)

print("Full-year ratified AURN PM2.5 records:", len(aurn))

# ------------------------------------------------------------
# CREATE EACH OFFSET COMPARISON
# ------------------------------------------------------------

print("\n========== BUILDING OFFSET DATASETS ==========")

comparison_results = {}
matched_timestamp_sets = {}

for offset in OFFSETS:
    comparison = cams.copy()

    comparison["comparison_timestamp"] = (
        comparison["cams_timestamp"]
        + pd.Timedelta(hours=offset)
    )

    merged = comparison.merge(
        aurn,
        left_on="comparison_timestamp",
        right_on="aurn_timestamp",
        how="inner"
    )

    merged["error"] = (
        merged["cams_pm25"] - merged["aurn_pm25"]
    )

    merged["absolute_error"] = merged["error"].abs()
    merged["squared_error"] = merged["error"] ** 2

    comparison_results[offset] = merged

    matched_timestamp_sets[offset] = set(
        merged["cams_timestamp"]
    )

    print(
        f"Offset {offset:+d} hour(s): "
        f"{len(merged)} matched observations"
    )

# ------------------------------------------------------------
# USE IDENTICAL CAMS TIMESTAMPS FOR ALL THREE EXPORTS
# ------------------------------------------------------------

common_timestamps = set.intersection(
    *matched_timestamp_sets.values()
)

print(
    "\nCommon CAMS timestamps across all offsets:",
    len(common_timestamps)
)

if not common_timestamps:
    raise RuntimeError("No common timestamps found across offsets.")

# ------------------------------------------------------------
# EXPORT THREE SEPARATE CSV FILES
# ------------------------------------------------------------

summary_rows = []

for offset in OFFSETS:
    merged = comparison_results[offset].copy()

    merged = merged[
        merged["cams_timestamp"].isin(common_timestamps)
    ].copy()

    merged = merged.sort_values(
        "cams_timestamp"
    ).reset_index(drop=True)

    correlation = merged["cams_pm25"].corr(
        merged["aurn_pm25"]
    )

    mae = merged["absolute_error"].mean()

    rmse = np.sqrt(
        merged["squared_error"].mean()
    )

    bias = merged["error"].mean()

    summary_rows.append({
        "offset_hours": offset,
        "observations": len(merged),
        "correlation": correlation,
        "MAE": mae,
        "RMSE": rmse,
        "bias": bias
    })

    # Keep the original CAMS timestamp and preserve
    # the shifted comparison timestamp as a separate column.
    export_columns = [
        "cams_timestamp",
        "comparison_timestamp",
        "aurn_timestamp",
        "cams_pm25",
        "aurn_pm25",
        "error",
        "absolute_error",
        "squared_error"
    ]

    export_df = merged[export_columns].copy()

    filename = (
        f"cams_aurn_alignment_mar2023_shift_{offset:+d}h.csv"
    )

    output_path = os.path.join(OUTPUT_DIR, filename)

    export_df.to_csv(output_path, index=False)

    print(f"\nExported: {output_path}")
    print("Rows:", len(export_df))
    print(f"Correlation: {correlation:.6f}")
    print(f"MAE: {mae:.6f}")
    print(f"RMSE: {rmse:.6f}")
    print(f"Bias: {bias:.6f}")

# ------------------------------------------------------------
# SAVE SUMMARY
# ------------------------------------------------------------

summary = pd.DataFrame(summary_rows)

summary_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_alignment_diagnostic_mar2023.csv"
)

summary.to_csv(summary_path, index=False)

print("\n========== OFFSET SUMMARY ==========")
print(
    summary.to_string(
        index=False,
        float_format=lambda x: f"{x:.6f}"
    )
)

print("\nSaved summary:", summary_path)

# ------------------------------------------------------------
# SAME-TIMESTAMP REFERENCE DATASET
# ------------------------------------------------------------

same_timestamp = cams.merge(
    aurn,
    left_on="cams_timestamp",
    right_on="aurn_timestamp",
    how="inner"
)

same_timestamp = same_timestamp[
    same_timestamp["cams_timestamp"].isin(common_timestamps)
].copy()

same_timestamp["error"] = (
    same_timestamp["cams_pm25"] - same_timestamp["aurn_pm25"]
)

same_timestamp["absolute_error"] = (
    same_timestamp["error"].abs()
)

same_timestamp["squared_error"] = (
    same_timestamp["error"] ** 2
)

same_timestamp = same_timestamp.sort_values(
    "cams_timestamp"
).reset_index(drop=True)

same_timestamp_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_alignment_mar2023_same_timestamp.csv"
)

same_timestamp.to_csv(same_timestamp_path, index=False)

print("\nSaved same-timestamp reference:", same_timestamp_path)

# ------------------------------------------------------------
# HOURLY ERROR SUMMARY — ORIGINAL TIMESTAMPS
# ------------------------------------------------------------

same_timestamp["hour"] = (
    same_timestamp["cams_timestamp"].dt.hour
)

hourly = same_timestamp.groupby("hour").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

hourly_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_alignment_mar2023_hourly.csv"
)

hourly.to_csv(hourly_path, index=False)

print("Saved hourly summary:", hourly_path)

# ------------------------------------------------------------
# CONCENTRATION BAND SUMMARY — ORIGINAL TIMESTAMPS
# ------------------------------------------------------------

bins = [0, 5, 10, 15, 25, 50, np.inf]
labels = ["0-5", "5-10", "10-15", "15-25", "25-50", "50+"]

same_timestamp["concentration_band"] = pd.cut(
    same_timestamp["aurn_pm25"],
    bins=bins,
    labels=labels,
    right=False
)

bands = same_timestamp.groupby(
    "concentration_band",
    observed=False
).agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

bands_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_alignment_mar2023_concentration_bands.csv"
)

bands.to_csv(bands_path, index=False)

print("Saved concentration-band summary:", bands_path)

# ------------------------------------------------------------
# DAILY ERROR SUMMARY — ORIGINAL TIMESTAMPS
# ------------------------------------------------------------

same_timestamp["date"] = (
    same_timestamp["cams_timestamp"].dt.date
)

daily = same_timestamp.groupby("date").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

daily_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_alignment_mar2023_daily.csv"
)

daily.to_csv(daily_path, index=False)

print("Saved daily summary:", daily_path)

# ------------------------------------------------------------
# FINAL CHECKS
# ------------------------------------------------------------

print("\n========== FINAL EXPORT CHECKS ==========")

for offset in OFFSETS:
    filename = (
        f"cams_aurn_alignment_mar2023_shift_{offset:+d}h.csv"
    )

    output_path = os.path.join(OUTPUT_DIR, filename)

    check = pd.read_csv(output_path)

    print(
        f"{filename}: {len(check)} rows; "
        f"{check['cams_timestamp'].nunique()} unique CAMS timestamps"
    )

    if len(check) != len(common_timestamps):
        raise RuntimeError(
            f"Unexpected row count in {filename}"
        )

    if check["cams_timestamp"].nunique() != len(common_timestamps):
        raise RuntimeError(
            f"Duplicate or missing CAMS timestamps in {filename}"
        )

print("\n========== MARCH PM2.5 ALIGNMENT EXPORT COMPLETE ==========")
