
import platform
from collections import namedtuple

# Windows compatibility workaround.
# This MUST run before importing h5py, numpy or pandas.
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

print("\n========== CAMS-AURN PM2.5 VALIDATION: JUNE 2023 ==========")

# ------------------------------------------------------------
# PATHS AND SETTINGS
# ------------------------------------------------------------

CAMS_PATH = "data/raw/cams_test/cams_pm25_2023_06_ranged.nc"
AURN_PATH = "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
OUTPUT_DIR = "data/processed"

LAT_IDX = 215
LON_IDX = 248

AURN_VALUE_COL = 17
AURN_STATUS_COL = 18

START = pd.Timestamp("2023-06-01 00:00:00", tz="UTC")
END = pd.Timestamp("2023-07-01 00:00:00", tz="UTC")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ------------------------------------------------------------
# LOAD CAMS DATA
# ------------------------------------------------------------

print("\nReading CAMS June archive...")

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

        time_values = np.asarray(
            dataset["time"][:],
            dtype=float
        )

        time_units = dataset["time"].attrs["units"]

        if isinstance(time_units, bytes):
            time_units = time_units.decode("utf-8")

        print("CAMS time units:", time_units)

        match = re.search(
            r"hours since (.+)",
            time_units
        )

        if not match:
            raise ValueError(
                f"Unsupported CAMS time units: {time_units}"
            )

        origin = pd.Timestamp(
            match.group(1)
        ).tz_localize("UTC")

        timestamps = (
            origin
            + pd.to_timedelta(time_values, unit="h")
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

cams = cams.sort_values(
    "cams_timestamp"
).reset_index(drop=True)

print("\nCAMS June usable records:", len(cams))

print(
    "CAMS timestamp range:",
    cams["cams_timestamp"].min(),
    "to",
    cams["cams_timestamp"].max()
)

# ------------------------------------------------------------
# LOAD AURN DATA
# ------------------------------------------------------------

print("\nReading full-year AURN observations...")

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

aurn.columns = [
    "date",
    "time",
    "aurn_pm25",
    "status"
]

aurn["aurn_pm25"] = pd.to_numeric(
    aurn["aurn_pm25"],
    errors="coerce"
)

date_time = (
    aurn["date"].astype(str).str.strip()
    + " "
    + aurn["time"].astype(str).str.strip()
)

# Convert 24:00 to 00:00 on the following day.
date_time = date_time.str.replace(
    r"\b24:00\b",
    "00:00",
    regex=True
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

# AURN uses hour-ending timestamps.
# Convert to the beginning of the represented hour exactly once.
aurn["aurn_timestamp"] = (
    parsed_timestamps - pd.Timedelta(hours=1)
).dt.tz_localize("UTC")

print(
    "Successfully parsed AURN timestamps:",
    aurn["aurn_timestamp"].notna().sum()
)

# Keep a copy of the raw June records for unmatched diagnosis.
aurn_raw_diagnostic = aurn[
    (aurn["aurn_timestamp"] >= START)
    & (aurn["aurn_timestamp"] < END)
].copy()

# Ratified observations only. Do not impute missing values.
aurn_valid = aurn[
    (aurn["status"] == "R")
    & aurn["aurn_timestamp"].notna()
    & aurn["aurn_pm25"].notna()
    & (aurn["aurn_pm25"] >= 0)
].copy()

aurn_june = aurn_valid[
    (aurn_valid["aurn_timestamp"] >= START)
    & (aurn_valid["aurn_timestamp"] < END)
].copy()

aurn_june = aurn_june[
    ["aurn_timestamp", "aurn_pm25"]
].sort_values(
    "aurn_timestamp"
).reset_index(drop=True)

print(
    "Full-year ratified AURN PM2.5 records:",
    len(aurn_valid)
)

print(
    "June ratified AURN PM2.5 records:",
    len(aurn_june)
)

# ------------------------------------------------------------
# SAME-TIMESTAMP VALIDATION
# ------------------------------------------------------------

print("\n========== SAME-TIMESTAMP VALIDATION ==========")

validation = cams.merge(
    aurn_june,
    left_on="cams_timestamp",
    right_on="aurn_timestamp",
    how="inner"
)

validation["error"] = (
    validation["cams_pm25"]
    - validation["aurn_pm25"]
)

validation["absolute_error"] = (
    validation["error"].abs()
)

validation["squared_error"] = (
    validation["error"] ** 2
)

matched_count = len(validation)
cams_count = len(cams)

coverage = (
    matched_count / cams_count * 100
    if cams_count > 0 else np.nan
)

print("CAMS records:", cams_count)
print("AURN June ratified records:", len(aurn_june))
print("Matched observations:", matched_count)
print(f"Coverage: {coverage:.2f}%")

if matched_count == 0:
    raise RuntimeError(
        "No matched observations. Check timestamps and source data."
    )

# ------------------------------------------------------------
# OVERALL METRICS
# ------------------------------------------------------------

correlation = validation["cams_pm25"].corr(
    validation["aurn_pm25"]
)

mae = validation["absolute_error"].mean()

rmse = np.sqrt(
    validation["squared_error"].mean()
)

bias = validation["error"].mean()

print("\n========== OVERALL VALIDATION METRICS ==========")

print(f"Correlation: {correlation:.4f}")
print(f"MAE: {mae:.4f} µg/m³")
print(f"RMSE: {rmse:.4f} µg/m³")
print(f"Bias: {bias:.4f} µg/m³")

# ------------------------------------------------------------
# SAVE MAIN VALIDATION FILE
# ------------------------------------------------------------

validation_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_validation_jun2023.csv"
)

validation.to_csv(
    validation_path,
    index=False
)

print("\nSaved main validation:", validation_path)

# ------------------------------------------------------------
# UNMATCHED CAMS OBSERVATIONS
# ------------------------------------------------------------

print("\n========== UNMATCHED CAMS OBSERVATIONS ==========")

unmatched = cams[
    ~cams["cams_timestamp"].isin(
        validation["cams_timestamp"]
    )
].copy()

print("Unmatched CAMS observations:", len(unmatched))

if len(unmatched) > 0:

    unmatched_diagnostic = unmatched.merge(
        aurn_raw_diagnostic[
            [
                "aurn_timestamp",
                "aurn_pm25",
                "status"
            ]
        ],
        left_on="cams_timestamp",
        right_on="aurn_timestamp",
        how="left"
    )

    unmatched_path = os.path.join(
        OUTPUT_DIR,
        "cams_aurn_pm25_unmatched_jun2023.csv"
    )

    unmatched_diagnostic.to_csv(
        unmatched_path,
        index=False
    )

    print("Saved unmatched diagnostic:", unmatched_path)
    print("\nUnmatched record details:")
    print(unmatched_diagnostic.to_string(index=False))

else:
    print("All CAMS observations have matching ratified AURN records.")

# ------------------------------------------------------------
# HOURLY ERROR SUMMARY
# ------------------------------------------------------------

validation["hour"] = (
    validation["cams_timestamp"].dt.hour
)

hourly = validation.groupby("hour").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

hourly_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_validation_jun2023_hourly.csv"
)

hourly.to_csv(hourly_path, index=False)

print("\n========== HOURLY ERROR SUMMARY ==========")
print(hourly.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
print("Saved:", hourly_path)

# ------------------------------------------------------------
# CONCENTRATION BAND SUMMARY
# ------------------------------------------------------------

bins = [0, 5, 10, 15, 25, 50, np.inf]

labels = [
    "0-5",
    "5-10",
    "10-15",
    "15-25",
    "25-50",
    "50+"
]

validation["concentration_band"] = pd.cut(
    validation["aurn_pm25"],
    bins=bins,
    labels=labels,
    right=False
)

bands = validation.groupby(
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
    "cams_aurn_pm25_validation_jun2023_concentration_bands.csv"
)

bands.to_csv(bands_path, index=False)

print("\n========== CONCENTRATION BAND SUMMARY ==========")
print(bands.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
print("Saved:", bands_path)

# ------------------------------------------------------------
# DAILY ERROR SUMMARY
# ------------------------------------------------------------

validation["date"] = (
    validation["cams_timestamp"].dt.date
)

daily = validation.groupby("date").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

daily = daily.sort_values(
    "MAE",
    ascending=False
)

daily_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_validation_jun2023_daily.csv"
)

daily.to_csv(daily_path, index=False)

print("\n========== WORST DAILY MAE ==========")
print(
    daily.head(10).to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}"
    )
)

print("Saved:", daily_path)

# ------------------------------------------------------------
# LARGEST INDIVIDUAL ERRORS
# ------------------------------------------------------------

worst = validation.sort_values(
    "absolute_error",
    ascending=False
).head(20)

worst_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_validation_jun2023_worst_errors.csv"
)

worst.to_csv(worst_path, index=False)

print("\n========== TOP 20 INDIVIDUAL ERRORS ==========")

print(
    worst[
        [
            "cams_timestamp",
            "cams_pm25",
            "aurn_pm25",
            "error",
            "absolute_error"
        ]
    ].to_string(index=False, float_format=lambda x: f"{x:.4f}")
)

print("Saved:", worst_path)

# ------------------------------------------------------------
# FINAL CHECKS
# ------------------------------------------------------------

print("\n========== FINAL VALIDATION CHECKS ==========")

print("CAMS June records:", len(cams))
print("AURN June ratified records:", len(aurn_june))
print("Matched observations:", len(validation))
print("Unmatched CAMS observations:", len(unmatched))
print(f"Coverage: {coverage:.2f}%")

print(
    "Unique CAMS timestamps:",
    validation["cams_timestamp"].nunique()
)

print(
    "Unique AURN timestamps:",
    validation["aurn_timestamp"].nunique()
)

if validation["cams_timestamp"].duplicated().any():
    raise RuntimeError("Duplicate CAMS timestamps detected.")

if validation["aurn_timestamp"].duplicated().any():
    raise RuntimeError("Duplicate AURN timestamps detected.")

print("\n========== JUNE PM2.5 VALIDATION COMPLETE ==========")
