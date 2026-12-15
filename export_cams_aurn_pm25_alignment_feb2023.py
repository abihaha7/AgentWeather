
import platform
from collections import namedtuple

# Windows compatibility workaround — before h5py, numpy and pandas.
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

# ============================================================
# FEBRUARY 2023 PM2.5 ALIGNMENT EXPORTER
# ============================================================

CAMS_PATH = "data/raw/cams_test/cams_pm25_2023_02_ranged.nc"
AURN_PATH = "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
OUTPUT_DIR = "data/processed"

LAT_IDX = 215
LON_IDX = 248

AURN_VALUE_COL = 17
AURN_STATUS_COL = 18

START = pd.Timestamp("2023-02-01 00:00:00", tz="UTC")
END = pd.Timestamp("2023-03-01 00:00:00", tz="UTC")

OFFSETS = [-1, 0, 1]

os.makedirs(OUTPUT_DIR, exist_ok=True)

print("\n========== LOADING CAMS FEBRUARY PM2.5 ==========")

# ------------------------------------------------------------
# 1. LOAD CAMS
# ------------------------------------------------------------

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

print("CAMS February usable records:", len(cams))

# ------------------------------------------------------------
# 2. LOAD FULL-YEAR AURN
# ------------------------------------------------------------

print("\n========== LOADING FULL-YEAR AURN PM2.5 ==========")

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

# AURN hour-ending convention: subtract one hour once.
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
# 3. BUILD OFFSET DATASETS
# ------------------------------------------------------------

print("\n========== BUILDING OFFSET DATASETS ==========")

comparisons = {}
timestamp_sets = {}

for offset in OFFSETS:
    comparison = cams.copy()

    comparison["offset_hours"] = offset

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

    comparisons[offset] = merged

    timestamp_sets[offset] = set(
        merged["cams_timestamp"]
    )

    print(
        f"Offset {offset:+d} hour(s): "
        f"{len(merged)} matched observations"
    )

# ------------------------------------------------------------
# 4. KEEP ONLY COMMON ORIGINAL CAMS TIMESTAMPS
# ------------------------------------------------------------

common_timestamps = set.intersection(
    *timestamp_sets.values()
)

print(
    "\nCommon CAMS timestamps across all offsets:",
    len(common_timestamps)
)

if not common_timestamps:
    raise RuntimeError("No common timestamps across offsets.")

aligned = {}

for offset in OFFSETS:
    frame = comparisons[offset]

    frame = frame[
        frame["cams_timestamp"].isin(common_timestamps)
    ].copy()

    frame = frame.sort_values(
        "cams_timestamp"
    ).reset_index(drop=True)

    aligned[offset] = frame

# Verify identical original CAMS timestamps.
reference_timestamps = aligned[0]["cams_timestamp"].tolist()

for offset in OFFSETS:
    if aligned[offset]["cams_timestamp"].tolist() != reference_timestamps:
        raise RuntimeError(
            f"Timestamp mismatch in offset {offset:+d} dataset."
        )

# ------------------------------------------------------------
# 5. EXPORT THREE OFFSET CSV FILES
# ------------------------------------------------------------

print("\n========== EXPORTING OFFSET DATASETS ==========")

for offset in OFFSETS:
    suffix = f"{offset:+d}h"

    output_path = os.path.join(
        OUTPUT_DIR,
        f"cams_aurn_alignment_feb2023_shift_{suffix}.csv"
    )

    aligned[offset].to_csv(output_path, index=False)

    print("Saved:", output_path)

# ------------------------------------------------------------
# 6. OFFSET SUMMARY
# ------------------------------------------------------------

summary_rows = []

for offset in OFFSETS:
    frame = aligned[offset]

    summary_rows.append({
        "offset_hours": offset,
        "matched_observations": len(frame),
        "correlation": frame["cams_pm25"].corr(frame["aurn_pm25"]),
        "MAE": frame["absolute_error"].mean(),
        "RMSE": np.sqrt(frame["squared_error"].mean()),
        "bias": frame["error"].mean()
    })

summary = pd.DataFrame(summary_rows)

summary_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_alignment_diagnostic_feb2023.csv"
)

summary.to_csv(summary_path, index=False)

print("\n========== OFFSET COMPARISON ==========")
print(summary.to_string(index=False, float_format=lambda x: f"{x:.6f}"))
print("Saved:", summary_path)

# ------------------------------------------------------------
# 7. SAME-TIMESTAMP COMPARISON
# ------------------------------------------------------------

same_timestamp = aligned[0][
    [
        "cams_timestamp",
        "cams_pm25",
        "aurn_pm25",
        "error",
        "absolute_error",
        "squared_error"
    ]
].copy()

same_timestamp_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_alignment_feb2023_same_timestamp.csv"
)

same_timestamp.to_csv(same_timestamp_path, index=False)
print("Saved:", same_timestamp_path)

# ------------------------------------------------------------
# 8. HOURLY ERROR SUMMARY
# ------------------------------------------------------------

hourly = same_timestamp.copy()

hourly["hour"] = hourly["cams_timestamp"].dt.hour

hourly_summary = hourly.groupby("hour").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

hourly_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_alignment_feb2023_hourly.csv"
)

hourly_summary.to_csv(hourly_path, index=False)
print("Saved:", hourly_path)

# ------------------------------------------------------------
# 9. CONCENTRATION BAND SUMMARY
# ------------------------------------------------------------

bands = same_timestamp.copy()

bins = [0, 5, 10, 15, 25, 50, np.inf]
labels = ["0-5", "5-10", "10-15", "15-25", "25-50", "50+"]

bands["concentration_band"] = pd.cut(
    bands["aurn_pm25"],
    bins=bins,
    labels=labels,
    right=False
)

band_summary = bands.groupby(
    "concentration_band",
    observed=False
).agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

band_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_alignment_feb2023_concentration_bands.csv"
)

band_summary.to_csv(band_path, index=False)
print("Saved:", band_path)

# ------------------------------------------------------------
# 10. DAILY SUMMARY
# ------------------------------------------------------------

daily = same_timestamp.copy()

daily["date"] = daily["cams_timestamp"].dt.strftime("%Y-%m-%d")

daily_summary = daily.groupby("date").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

daily_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_alignment_feb2023_daily.csv"
)

daily_summary.to_csv(daily_path, index=False)
print("Saved:", daily_path)

# ------------------------------------------------------------
# 11. FINAL VERIFICATION
# ------------------------------------------------------------

print("\n========== FINAL VERIFICATION ==========")

for offset in OFFSETS:
    print(
        f"Offset {offset:+d} hour(s): "
        f"{len(aligned[offset])} rows"
    )

print(
    "All three datasets have identical original CAMS timestamps:",
    all(
        aligned[offset]["cams_timestamp"].tolist()
        == reference_timestamps
        for offset in OFFSETS
    )
)

print("\nFebruary PM2.5 alignment export completed.")
print("Full-year ratified AURN observations used for matching.")
print("Original February validation CSV was not modified.")
