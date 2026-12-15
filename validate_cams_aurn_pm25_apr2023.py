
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

print("\n========== CAMS-AURN PM2.5 VALIDATION: APRIL 2023 ==========")

CAMS_PATH = "data/raw/cams_test/cams_pm25_2023_04_ranged.nc"
AURN_PATH = "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
OUTPUT_PATH = "data/processed/cams_aurn_pm25_validation_apr2023.csv"

LAT_IDX = 215
LON_IDX = 248

AURN_VALUE_COL = 17
AURN_STATUS_COL = 18

START = pd.Timestamp("2023-04-01 00:00:00", tz="UTC")
END = pd.Timestamp("2023-05-01 00:00:00", tz="UTC")

os.makedirs("data/processed", exist_ok=True)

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
        "timestamp": timestamps,
        "cams_pm25": values
    })

finally:
    if temp_path and os.path.exists(temp_path):
        os.remove(temp_path)

cams = cams[
    (cams["timestamp"] >= START)
    & (cams["timestamp"] < END)
].copy()

cams = cams.dropna(subset=["cams_pm25"])
cams = cams[cams["cams_pm25"] >= 0]
cams = cams.sort_values("timestamp").reset_index(drop=True)

print("CAMS April records:", len(cams))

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

print(
    "AURN status counts:",
    aurn["status"].value_counts(dropna=False).to_dict()
)

aurn["aurn_pm25"] = pd.to_numeric(
    aurn["aurn_pm25"], errors="coerce"
)

# Preserve raw parsed observations for unmatched diagnosis.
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
aurn["timestamp"] = (
    parsed_timestamps - pd.Timedelta(hours=1)
).dt.tz_localize("UTC")

aurn_raw_diagnostic = aurn[
    ["timestamp", "status", "aurn_pm25"]
].copy()

print(
    "Successfully parsed AURN timestamps:",
    aurn["timestamp"].notna().sum()
)

print(
    "Unparsed AURN timestamps:",
    aurn["timestamp"].isna().sum()
)

# Keep only ratified, valid observations.
aurn = aurn[
    (aurn["status"] == "R")
    & aurn["timestamp"].notna()
    & aurn["aurn_pm25"].notna()
    & (aurn["aurn_pm25"] >= 0)
].copy()

aurn_april = aurn[
    (aurn["timestamp"] >= START)
    & (aurn["timestamp"] < END)
].copy()

print("Ratified AURN April PM2.5 records:", len(aurn_april))

aurn_april = aurn_april[
    ["timestamp", "aurn_pm25"]
].sort_values("timestamp").reset_index(drop=True)

# ------------------------------------------------------------
# TIMESTAMP CHECK
# ------------------------------------------------------------

print("\n========== TIMESTAMP CHECK ==========")

print(
    "CAMS timestamp range:",
    cams["timestamp"].min(),
    "to",
    cams["timestamp"].max()
)

print(
    "AURN timestamp range:",
    aurn_april["timestamp"].min(),
    "to",
    aurn_april["timestamp"].max()
)

# ------------------------------------------------------------
# UNMATCHED CAMS DIAGNOSTIC
# ------------------------------------------------------------

print("\n========== UNMATCHED CAMS DIAGNOSTIC ==========")

unmatched = cams[
    ~cams["timestamp"].isin(aurn_april["timestamp"])
].copy()

print("Unmatched CAMS records:", len(unmatched))

if len(unmatched) > 0:
    raw_aurn_timestamps = set(
        aurn_raw_diagnostic["timestamp"].dropna()
    )

    unmatched["has_aurn_raw_record"] = (
        unmatched["timestamp"].isin(raw_aurn_timestamps)
    )

    print(
        "Unmatched CAMS hours with an AURN raw record:",
        int(unmatched["has_aurn_raw_record"].sum())
    )

    print(
        "Unmatched CAMS hours without an AURN raw record:",
        int((~unmatched["has_aurn_raw_record"]).sum())
    )

    print("\nUnmatched timestamp details:")

    for _, row in unmatched.iterrows():
        timestamp = row["timestamp"]

        raw_rows = aurn_raw_diagnostic[
            aurn_raw_diagnostic["timestamp"] == timestamp
        ]

        if len(raw_rows) == 0:
            reason = "No corresponding AURN raw timestamp"
        else:
            reason = (
                "AURN raw row exists but was not usable/ratified; "
                f"details: {raw_rows.to_dict('records')}"
            )

        print(timestamp, "|", reason)

else:
    print("All CAMS timestamps have corresponding ratified AURN records.")

# ------------------------------------------------------------
# MERGE CAMS AND AURN
# ------------------------------------------------------------

print("\nMatching CAMS and AURN timestamps...")

merged = cams.merge(
    aurn_april,
    on="timestamp",
    how="inner"
)

merged = merged.sort_values(
    "timestamp"
).reset_index(drop=True)

print("Matched records:", len(merged))

if merged.empty:
    raise RuntimeError("No matched CAMS-AURN records. Check timestamps and columns.")

# ------------------------------------------------------------
# ERROR CALCULATIONS
# ------------------------------------------------------------

merged["error"] = (
    merged["cams_pm25"] - merged["aurn_pm25"]
)

merged["absolute_error"] = merged["error"].abs()
merged["squared_error"] = merged["error"] ** 2

# ------------------------------------------------------------
# OVERALL VALIDATION
# ------------------------------------------------------------

correlation = merged["cams_pm25"].corr(
    merged["aurn_pm25"]
)

mae = merged["absolute_error"].mean()

rmse = np.sqrt(
    merged["squared_error"].mean()
)

bias = merged["error"].mean()

print("\n========== OVERALL VALIDATION ==========")

print("CAMS records:", len(cams))
print("Ratified AURN records:", len(aurn_april))
print("Matched records:", len(merged))
print(f"Correlation: {correlation:.4f}")
print(f"MAE: {mae:.4f} µg/m³")
print(f"RMSE: {rmse:.4f} µg/m³")
print(f"Bias (CAMS - AURN): {bias:.4f} µg/m³")

# ------------------------------------------------------------
# ERROR BY HOUR
# ------------------------------------------------------------

merged["hour"] = merged["timestamp"].dt.hour

hourly = merged.groupby("hour").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    bias=("error", "mean")
)

print("\n========== ERROR BY HOUR ==========")
print(hourly.round(3).to_string())

# ------------------------------------------------------------
# ERROR BY CONCENTRATION BAND
# ------------------------------------------------------------

bins = [0, 5, 10, 15, 25, 50, np.inf]
labels = ["0-5", "5-10", "10-15", "15-25", "25-50", "50+"]

merged["concentration_band"] = pd.cut(
    merged["aurn_pm25"],
    bins=bins,
    labels=labels,
    right=False
)

band_summary = merged.groupby(
    "concentration_band",
    observed=False
).agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    bias=("error", "mean")
)

print("\n========== ERROR BY CONCENTRATION BAND ==========")
print(band_summary.round(3).to_string())

# ------------------------------------------------------------
# TOP 15 WORST HOURS
# ------------------------------------------------------------

worst_hours = merged.nlargest(
    15,
    "absolute_error"
)[
    [
        "timestamp",
        "cams_pm25",
        "aurn_pm25",
        "error",
        "absolute_error"
    ]
]

print("\n========== TOP 15 WORST HOURS ==========")
print(worst_hours.to_string(index=False))

# ------------------------------------------------------------
# WORST DAYS
# ------------------------------------------------------------

merged["date"] = merged["timestamp"].dt.date

daily = merged.groupby("date").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("squared_error", lambda x: np.sqrt(x.mean())),
    bias=("error", "mean")
).sort_values(
    "MAE", ascending=False
)

print("\n========== WORST DAYS ==========")
print(daily.round(3).to_string())

# ------------------------------------------------------------
# SAVE MATCHED VALIDATION DATA
# ------------------------------------------------------------

output_columns = [
    "timestamp",
    "cams_pm25",
    "aurn_pm25",
    "error",
    "absolute_error",
    "squared_error",
    "hour",
    "concentration_band"
]

merged[output_columns].to_csv(
    OUTPUT_PATH,
    index=False
)

print("\nMatched validation data saved to:", OUTPUT_PATH)

print("\n========== APRIL PM2.5 VALIDATION COMPLETE ==========")
