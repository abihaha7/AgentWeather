
import platform
from collections import namedtuple

# Windows compatibility workaround — before h5py/numpy/pandas.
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

print("\n========== JUNE 2023 SPATIAL VALIDATION ==========")

CAMS_PATH = "data/raw/cams_test/cams_pm25_2023_06_ranged.nc"
AURN_PATH = "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
OUTPUT_DIR = "data/processed"

LAT_INDICES = [214, 215, 216]
LON_INDICES = [247, 248, 249]

OFFSETS = [-1, 0, 1]

ORIGINAL_LAT = 215
ORIGINAL_LON = 248

AURN_VALUE_COL = 17
AURN_STATUS_COL = 18

START = pd.Timestamp("2023-06-01 00:00:00", tz="UTC")
END = pd.Timestamp("2023-07-01 00:00:00", tz="UTC")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ------------------------------------------------------------
# LOAD AURN
# ------------------------------------------------------------

print("\nLoading AURN observations...")

raw = pd.read_csv(
    AURN_PATH,
    skiprows=4,
    header=None,
    low_memory=False
)

aurn = raw[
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

# Include one extra hour on each side for offset comparisons.
aurn = aurn[
    (aurn["timestamp"] >= START - pd.Timedelta(hours=1))
    & (aurn["timestamp"] < END + pd.Timedelta(hours=1))
].copy()

aurn = aurn[
    ["timestamp", "pm25"]
].rename(
    columns={"pm25": "aurn_pm25"}
)

print("Ratified AURN records in comparison window:", len(aurn))

# ------------------------------------------------------------
# LOAD CAMS NINE-CELL DATA
# ------------------------------------------------------------

print("\nLoading CAMS nine-cell neighbourhood...")

temp_path = None
frames = []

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
                    (frame["cams_timestamp"] >= START)
                    & (frame["cams_timestamp"] < END)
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
                    (lat_idx == ORIGINAL_LAT)
                    & (lon_idx == ORIGINAL_LON)
                )

                frames.append(frame)

finally:
    if temp_path and os.path.exists(temp_path):
        os.remove(temp_path)

cams_all = pd.concat(
    frames,
    ignore_index=True
)

print("CAMS records:", len(cams_all))
print("Grid cells:", cams_all[
    ["lat_idx", "lon_idx"]
].drop_duplicates().shape[0])

# ------------------------------------------------------------
# COMPARE ALL CELLS AT ALL OFFSETS
# ------------------------------------------------------------

print("\nCalculating full-month metrics...")

comparisons = []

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

    comparisons.append(merged)

all_results = pd.concat(
    comparisons,
    ignore_index=True
)

summary = all_results.groupby(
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

summary["latitude"] = summary["lat_idx"].map({
    214: 51.45,
    215: 51.55,
    216: 51.65
})

summary["longitude"] = summary["lon_idx"].map({
    247: -0.25,
    248: -0.15,
    249: -0.05
})

summary = summary[
    [
        "lat_idx",
        "lon_idx",
        "latitude",
        "longitude",
        "is_original_cell",
        "offset_hours",
        "matched",
        "MAE",
        "RMSE",
        "bias",
        "mean_cams",
        "mean_aurn"
    ]
].sort_values(
    ["offset_hours", "MAE"]
)

print("\n========== JUNE FULL-MONTH CELL COMPARISON ==========")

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
    "cams_aurn_pm25_jun2023_spatial_summary.csv"
)

hourly_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_jun2023_spatial_hourly.csv"
)

summary.to_csv(
    summary_path,
    index=False
)

all_results.to_csv(
    hourly_path,
    index=False
)

print("\nSaved summary:", summary_path)
print("Saved hourly comparisons:", hourly_path)

print("\n========== FULL-MONTH SPATIAL TEST COMPLETE ==========")
print("No source values or timestamps were modified.")
