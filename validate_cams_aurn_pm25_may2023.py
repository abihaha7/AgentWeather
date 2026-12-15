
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

print("\n========== CAMS-AURN PM2.5 VALIDATION: MAY 2023 ==========")

CAMS_PATH = "data/raw/cams_test/cams_pm25_2023_05_ranged.nc"
AURN_PATH = "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
OUTPUT_DIR = "data/processed"

LAT_IDX = 215
LON_IDX = 248

AURN_VALUE_COL = 17
AURN_STATUS_COL = 18

START = pd.Timestamp("2023-05-01 00:00:00", tz="UTC")
END = pd.Timestamp("2023-06-01 00:00:00", tz="UTC")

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

print("CAMS May usable records:", len(cams))

# ------------------------------------------------------------
# LOAD AURN
# ------------------------------------------------------------

print("\nReading AURN observations...")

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

print(
    "AURN ratified status records:",
    (aurn["status"] == "R").sum()
)

# Preserve raw observations for unmatched-timestamp diagnosis.
aurn_raw_for_diagnosis = aurn.copy()

aurn = aurn[
    (aurn["status"] == "R")
    & aurn["aurn_timestamp"].notna()
    & aurn["aurn_pm25"].notna()
    & (aurn["aurn_pm25"] >= 0)
].copy()

aurn = aurn[
    ["aurn_timestamp", "aurn_pm25"]
].sort_values("aurn_timestamp").reset_index(drop=True)

# ------------------------------------------------------------
# FILTER AURN TO MAY
# ------------------------------------------------------------

aurn_may = aurn[
    (aurn["aurn_timestamp"] >= START)
    & (aurn["aurn_timestamp"] < END)
].copy()

print("\nAURN May ratified observations:", len(aurn_may))

# ------------------------------------------------------------
# MATCH CAMS WITH AURN
# ------------------------------------------------------------

print("\n========== MATCHING CAMS AND AURN ==========")

merged = cams.merge(
    aurn_may,
    left_on="cams_timestamp",
    right_on="aurn_timestamp",
    how="inner"
)

merged["error"] = (
    merged["cams_pm25"] - merged["aurn_pm25"]
)

merged["absolute_error"] = merged["error"].abs()
merged["squared_error"] = merged["error"] ** 2

print("CAMS records:", len(cams))
print("AURN ratified May records:", len(aurn_may))
print("Matched observations:", len(merged))
print("Unmatched CAMS observations:", len(cams) - len(merged))
print("Unmatched AURN observations:", len(aurn_may) - len(merged))

coverage = len(merged) / len(cams) * 100 if len(cams) else 0

print(f"Matching coverage: {coverage:.2f}%")

if len(merged) == 0:
    raise RuntimeError("No matched observations. Check timestamps and data.")

# ------------------------------------------------------------
# OVERALL VALIDATION METRICS
# ------------------------------------------------------------

correlation = merged["cams_pm25"].corr(
    merged["aurn_pm25"]
)

mae = merged["absolute_error"].mean()

rmse = np.sqrt(
    merged["squared_error"].mean()
)

bias = merged["error"].mean()

print("\n========== OVERALL VALIDATION METRICS ==========")
print(f"Correlation: {correlation:.4f}")
print(f"MAE: {mae:.4f} µg/m³")
print(f"RMSE: {rmse:.4f} µg/m³")
print(f"Bias: {bias:.4f} µg/m³")

# ------------------------------------------------------------
# UNMATCHED CAMS TIMESTAMPS
# ------------------------------------------------------------

print("\n========== UNMATCHED CAMS TIMESTAMPS ==========")

matched_timestamps = set(merged["cams_timestamp"])

unmatched_cams = cams[
    ~cams["cams_timestamp"].isin(matched_timestamps)
].copy()

print("Unmatched CAMS count:", len(unmatched_cams))

if len(unmatched_cams):
    raw_aurn = aurn_raw_for_diagnosis[
        aurn_raw_for_diagnosis["aurn_timestamp"].isin(
            unmatched_cams["cams_timestamp"]
        )
    ].copy()

    print("\nCorresponding raw AURN records:")
    if len(raw_aurn):
        print(
            raw_aurn[
                ["aurn_timestamp", "aurn_pm25", "status"]
            ].to_string(index=False)
        )
    else:
        print("No corresponding parsed raw AURN timestamps found.")

# ------------------------------------------------------------
# WORST MATCHED HOURS
# ------------------------------------------------------------

print("\n========== TOP 15 LARGEST HOURLY ERRORS ==========")

worst_hours = merged.sort_values(
    "absolute_error", ascending=False
).head(15)

print(
    worst_hours[
        [
            "cams_timestamp",
            "cams_pm25",
            "aurn_pm25",
            "error",
            "absolute_error"
        ]
    ].to_string(index=False)
)

# ------------------------------------------------------------
# HOURLY ERROR PATTERN
# ------------------------------------------------------------

merged["hour"] = merged["cams_timestamp"].dt.hour

hourly = merged.groupby("hour").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

print("\n========== HOURLY ERROR SUMMARY ==========")
print(
    hourly.to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}"
    )
)

# ------------------------------------------------------------
# CONCENTRATION BAND ANALYSIS
# ------------------------------------------------------------

bins = [0, 5, 10, 15, 25, 50, np.inf]
labels = ["0-5", "5-10", "10-15", "15-25", "25-50", "50+"]

merged["concentration_band"] = pd.cut(
    merged["aurn_pm25"],
    bins=bins,
    labels=labels,
    right=False
)

bands = merged.groupby(
    "concentration_band",
    observed=False
).agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

print("\n========== CONCENTRATION BAND ANALYSIS ==========")
print(
    bands.to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}"
    )
)

# ------------------------------------------------------------
# DAILY ERROR SUMMARY
# ------------------------------------------------------------

merged["date"] = merged["cams_timestamp"].dt.date

daily = merged.groupby("date").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).reset_index()

print("\n========== DAILY ERROR SUMMARY ==========")
print(
    daily.sort_values(
        "MAE", ascending=False
    ).head(10).to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}"
    )
)

# ------------------------------------------------------------
# SAVE MAY VALIDATION DATASET
# ------------------------------------------------------------

output_columns = [
    "cams_timestamp",
    "aurn_timestamp",
    "cams_pm25",
    "aurn_pm25",
    "error",
    "absolute_error",
    "squared_error"
]

output_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_validation_may2023.csv"
)

merged[output_columns].to_csv(
    output_path,
    index=False
)

print("\nSaved validation dataset:", output_path)

print("\n========== MAY PM2.5 VALIDATION COMPLETE ==========")
