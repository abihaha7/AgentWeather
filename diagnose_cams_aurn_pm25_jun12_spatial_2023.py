
import platform
from collections import namedtuple

# Windows compatibility workaround — must run before h5py/numpy/pandas.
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

print("\n========== JUNE 12 CAMS SPATIAL SENSITIVITY ==========")

CAMS_PATH = "data/raw/cams_test/cams_pm25_2023_06_ranged.nc"
AURN_PATH = "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
OUTPUT_DIR = "data/processed"

DAY_START = pd.Timestamp("2023-06-12 00:00:00", tz="UTC")
DAY_END = pd.Timestamp("2023-06-13 00:00:00", tz="UTC")

CENTRE_LAT_IDX = 215
CENTRE_LON_IDX = 248

LAT_INDICES = [214, 215, 216]
LON_INDICES = [247, 248, 249]

OFFSETS = [-1, 0, 1]

AURN_VALUE_COL = 17
AURN_STATUS_COL = 18

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ------------------------------------------------------------
# LOAD AURN
# ------------------------------------------------------------

print("\nLoading AURN...")

aurn_raw = pd.read_csv(
    AURN_PATH,
    skiprows=4,
    header=None,
    low_memory=False
)

aurn = aurn_raw[
    [0, 1, AURN_VALUE_COL, AURN_STATUS_COL]
].copy()

aurn.columns = ["date", "time", "pm25", "status"]

aurn["pm25"] = pd.to_numeric(
    aurn["pm25"],
    errors="coerce"
)

date_time = (
    aurn["date"].astype(str).str.strip()
    + " "
    + aurn["time"].astype(str).str.strip()
)

date_time = date_time.str.replace(
    r"\b24:00\b",
    "00:00",
    regex=True
)

parsed = pd.to_datetime(
    date_time,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

is_24 = aurn["time"].astype(str).str.strip() == "24:00"
parsed.loc[is_24] += pd.Timedelta(days=1)

aurn["timestamp"] = (
    parsed - pd.Timedelta(hours=1)
).dt.tz_localize("UTC")

aurn = aurn[
    (aurn["status"] == "R")
    & aurn["timestamp"].notna()
    & aurn["pm25"].notna()
    & (aurn["pm25"] >= 0)
].copy()

aurn = aurn[
    (aurn["timestamp"] >= DAY_START - pd.Timedelta(hours=1))
    & (aurn["timestamp"] < DAY_END + pd.Timedelta(hours=1))
].copy()

aurn = aurn[
    ["timestamp", "pm25"]
].rename(
    columns={"pm25": "aurn_pm25"}
)

print("AURN records available for comparison:", len(aurn))

# ------------------------------------------------------------
# LOAD CAMS NINE-CELL NEIGHBOURHOOD
# ------------------------------------------------------------

print("\nReading CAMS nine-cell neighbourhood...")

temp_path = None
cell_frames = []

try:
    with zipfile.ZipFile(CAMS_PATH, "r") as archive:

        nc_names = [
            name for name in archive.namelist()
            if name.endswith(".nc")
        ]

        if not nc_names:
            raise RuntimeError("No NetCDF file found.")

        with tempfile.NamedTemporaryFile(
            suffix=".nc",
            delete=False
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
            origin + pd.to_timedelta(time_values, unit="h")
        )

        for lat_idx in LAT_INDICES:
            for lon_idx in LON_INDICES:

                values = np.asarray(
                    dataset["pm2p5"][:, lat_idx, lon_idx],
                    dtype=float
                )

                frame = pd.DataFrame({
                    "cams_timestamp": timestamps,
                    "cams_pm25": values
                })

                frame = frame[
                    (frame["cams_timestamp"] >= DAY_START)
                    & (frame["cams_timestamp"] < DAY_END)
                ].copy()

                frame = frame.dropna(
                    subset=["cams_pm25"]
                )

                frame = frame[
                    frame["cams_pm25"] >= 0
                ]

                frame["lat_idx"] = lat_idx
                frame["lon_idx"] = lon_idx

                frame["is_original_cell"] = (
                    (lat_idx == CENTRE_LAT_IDX)
                    & (lon_idx == CENTRE_LON_IDX)
                )

                cell_frames.append(frame)

finally:
    if temp_path and os.path.exists(temp_path):
        os.remove(temp_path)

cams_all = pd.concat(
    cell_frames,
    ignore_index=True
)

print("CAMS records loaded:", len(cams_all))
print("Grid cells:", cams_all[
    ["lat_idx", "lon_idx"]
].drop_duplicates().shape[0])

# ------------------------------------------------------------
# COMPARE EVERY CELL AT THREE OFFSETS
# ------------------------------------------------------------

print("\nCalculating cell and offset metrics...")

all_comparisons = []

for offset in OFFSETS:

    current = cams_all.copy()

    current["offset_hours"] = offset

    current["comparison_timestamp"] = (
        current["cams_timestamp"]
        + pd.Timedelta(hours=offset)
    )

    merged = current.merge(
        aurn,
        left_on="comparison_timestamp",
        right_on="timestamp",
        how="left"
    )

    merged["error"] = (
        merged["cams_pm25"] - merged["aurn_pm25"]
    )

    merged["absolute_error"] = merged["error"].abs()

    all_comparisons.append(merged)

comparisons = pd.concat(
    all_comparisons,
    ignore_index=True
)

summary = comparisons.groupby(
    [
        "lat_idx",
        "lon_idx",
        "is_original_cell",
        "offset_hours"
    ]
).agg(
    matched=("aurn_pm25", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=(
        "error",
        lambda x: np.sqrt(
            (x.dropna() ** 2).mean()
        )
    ),
    bias=("error", "mean"),
    mean_cams=("cams_pm25", "mean"),
    mean_aurn=("aurn_pm25", "mean")
).reset_index()

summary = summary.sort_values(
    ["offset_hours", "MAE"]
)

print("\n========== ALL CELLS AND OFFSETS ==========")

print(
    summary.to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}"
    )
)

# ------------------------------------------------------------
# SAVE RESULTS
# ------------------------------------------------------------

summary_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_jun12_2023_spatial_summary.csv"
)

comparison_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_jun12_2023_spatial_hourly.csv"
)

summary.to_csv(
    summary_path,
    index=False
)

comparisons.to_csv(
    comparison_path,
    index=False
)

print("\nSaved spatial summary:", summary_path)
print("Saved hourly comparisons:", comparison_path)

print("\n========== SPATIAL INVESTIGATION COMPLETE ==========")
print("Original CAMS and AURN source values were not modified.")
