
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

print("\n========== JUNE 12 PM2.5 ANOMALY INVESTIGATION ==========")

CAMS_PATH = "data/raw/cams_test/cams_pm25_2023_06_ranged.nc"
AURN_PATH = "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
OUTPUT_DIR = "data/processed"

LAT_IDX = 215
LON_IDX = 248

AURN_VALUE_COL = 17
AURN_STATUS_COL = 18

DAY_START = pd.Timestamp("2023-06-12 00:00:00", tz="UTC")
DAY_END = pd.Timestamp("2023-06-13 00:00:00", tz="UTC")

OFFSETS = [-1, 0, 1]

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ------------------------------------------------------------
# LOAD CAMS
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
            raise RuntimeError("No NetCDF file found.")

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

    with h5py.File(temp_path, "r") as dataset:

        time_values = np.asarray(
            dataset["time"][:],
            dtype=float
        )

        time_units = dataset["time"].attrs["units"]

        if isinstance(time_units, bytes):
            time_units = time_units.decode("utf-8")

        match = re.search(r"hours since (.+)", time_units)

        if not match:
            raise ValueError(
                f"Unsupported CAMS time units: {time_units}"
            )

        origin = pd.Timestamp(
            match.group(1)
        ).tz_localize("UTC")

        timestamps = (
            origin + pd.to_timedelta(time_values, unit="h")
        )

        values = np.asarray(
            dataset["pm2p5"][:, LAT_IDX, LON_IDX],
            dtype=float
        )

finally:
    if temp_path and os.path.exists(temp_path):
        os.remove(temp_path)

cams = pd.DataFrame({
    "cams_timestamp": timestamps,
    "cams_pm25": values
})

cams = cams[
    (cams["cams_timestamp"] >= DAY_START)
    & (cams["cams_timestamp"] < DAY_END)
].copy()

cams = cams.dropna(subset=["cams_pm25"])
cams = cams[cams["cams_pm25"] >= 0]

cams = cams.sort_values(
    "cams_timestamp"
).reset_index(drop=True)

print("CAMS June 12 records:", len(cams))

# ------------------------------------------------------------
# LOAD FULL-YEAR AURN
# ------------------------------------------------------------

print("\nReading full-year AURN observations...")

aurn_raw = pd.read_csv(
    AURN_PATH,
    skiprows=4,
    header=None,
    low_memory=False
)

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

aurn["aurn_timestamp"] = (
    parsed_timestamps - pd.Timedelta(hours=1)
).dt.tz_localize("UTC")

aurn_raw_day = aurn[
    (aurn["aurn_timestamp"] >= DAY_START - pd.Timedelta(hours=1))
    & (aurn["aurn_timestamp"] < DAY_END + pd.Timedelta(hours=1))
].copy()

aurn_valid = aurn[
    (aurn["status"] == "R")
    & aurn["aurn_timestamp"].notna()
    & aurn["aurn_pm25"].notna()
    & (aurn["aurn_pm25"] >= 0)
].copy()

aurn_valid = aurn_valid[
    ["aurn_timestamp", "aurn_pm25"]
].sort_values(
    "aurn_timestamp"
).reset_index(drop=True)

print("Full-year ratified AURN records:", len(aurn_valid))

# ------------------------------------------------------------
# SAME-TIMESTAMP REFERENCE
# ------------------------------------------------------------

print("\n========== SAME-TIMESTAMP HOURLY COMPARISON ==========")

same = cams.merge(
    aurn_valid,
    left_on="cams_timestamp",
    right_on="aurn_timestamp",
    how="left"
)

same["error"] = (
    same["cams_pm25"] - same["aurn_pm25"]
)

same["absolute_error"] = same["error"].abs()

same["status"] = np.where(
    same["aurn_pm25"].notna(),
    "Matched",
    "No ratified AURN value"
)

print(
    same[
        [
            "cams_timestamp",
            "cams_pm25",
            "aurn_pm25",
            "error",
            "absolute_error",
            "status"
        ]
    ].to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}"
    )
)

# ------------------------------------------------------------
# OFFSET COMPARISON
# ------------------------------------------------------------

print("\n========== THREE-OFFSET COMPARISON ==========")

offset_frames = []

for offset in OFFSETS:

    comparison = cams.copy()

    comparison["offset_hours"] = offset

    comparison["comparison_timestamp"] = (
        comparison["cams_timestamp"]
        + pd.Timedelta(hours=offset)
    )

    merged = comparison.merge(
        aurn_valid,
        left_on="comparison_timestamp",
        right_on="aurn_timestamp",
        how="left"
    )

    merged["error"] = (
        merged["cams_pm25"] - merged["aurn_pm25"]
    )

    merged["absolute_error"] = merged["error"].abs()

    offset_frames.append(merged)

offset_comparison = pd.concat(
    offset_frames,
    ignore_index=True
)

offset_summary = offset_comparison.groupby(
    "offset_hours"
).agg(
    matched=("aurn_pm25", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("error", lambda x: np.sqrt((x.dropna() ** 2).mean())),
    bias=("error", "mean")
).reset_index()

print(offset_summary.to_string(
    index=False,
    float_format=lambda x: f"{x:.4f}"
))

# ------------------------------------------------------------
# SAVE DIAGNOSTIC FILES
# ------------------------------------------------------------

hourly_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_jun12_2023_hourly.csv"
)

same.to_csv(hourly_path, index=False)

offset_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_jun12_2023_offsets.csv"
)

offset_comparison.to_csv(
    offset_path,
    index=False
)

summary_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_jun12_2023_offset_summary.csv"
)

offset_summary.to_csv(
    summary_path,
    index=False
)

print("\nSaved hourly comparison:", hourly_path)
print("Saved offset comparison:", offset_path)
print("Saved offset summary:", summary_path)

print("\n========== JUNE 12 INVESTIGATION COMPLETE ==========")
print("No source timestamps or concentration values were modified.")
