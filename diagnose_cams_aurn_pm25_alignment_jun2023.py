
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

print("\n========== CAMS-AURN PM2.5 TIMESTAMP ALIGNMENT: JUNE 2023 ==========")

CAMS_PATH = "data/raw/cams_test/cams_pm25_2023_06_ranged.nc"
AURN_PATH = "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"

LAT_IDX = 215
LON_IDX = 248

AURN_VALUE_COL = 17
AURN_STATUS_COL = 18

START = pd.Timestamp("2023-06-01 00:00:00", tz="UTC")
END = pd.Timestamp("2023-07-01 00:00:00", tz="UTC")

OFFSETS = [-1, 0, 1]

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

    print("NetCDF extracted to temporary disk storage.")

    with h5py.File(temp_path, "r") as dataset:
        print("CAMS variables:", list(dataset.keys()))

        time_values = np.asarray(
            dataset["time"][:], dtype=float
        )

        time_units = dataset["time"].attrs["units"]

        if isinstance(time_units, bytes):
            time_units = time_units.decode("utf-8")

        print("CAMS time units:", time_units)

        match = re.search(r"hours since (.+)", time_units)

        if not match:
            raise ValueError(
                f"Unsupported CAMS time units: {time_units}"
            )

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

cams = cams.sort_values(
    "cams_timestamp"
).reset_index(drop=True)

print("CAMS June usable records:", len(cams))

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

# AURN hour-ending timestamps: subtract one hour exactly once.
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
].sort_values(
    "aurn_timestamp"
).reset_index(drop=True)

print("Full-year ratified AURN PM2.5 records:", len(aurn))

# ------------------------------------------------------------
# TIMESTAMP RANGE CHECK
# ------------------------------------------------------------

print("\n========== TIMESTAMP RANGE CHECK ==========")

print(
    "CAMS:",
    cams["cams_timestamp"].min(),
    "to",
    cams["cams_timestamp"].max()
)

print(
    "AURN:",
    aurn["aurn_timestamp"].min(),
    "to",
    aurn["aurn_timestamp"].max()
)

# ------------------------------------------------------------
# TEST THREE OFFSETS
# ------------------------------------------------------------

print("\n========== TESTING TIMESTAMP OFFSETS ==========")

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

    comparison_results[offset] = merged

    matched_timestamp_sets[offset] = set(
        merged["cams_timestamp"]
    )

    print(
        f"Offset {offset:+d} hour(s): "
        f"{len(merged)} matched observations"
    )

# ------------------------------------------------------------
# FAIR COMPARISON ON COMMON TIMESTAMPS
# ------------------------------------------------------------

common_timestamps = set.intersection(
    *matched_timestamp_sets.values()
)

print(
    "\nCommon CAMS timestamps across all offsets:",
    len(common_timestamps)
)

if not common_timestamps:
    raise RuntimeError(
        "No common timestamps found across all three offsets."
    )

summary_rows = []

for offset in OFFSETS:
    merged = comparison_results[offset]

    merged = merged[
        merged["cams_timestamp"].isin(common_timestamps)
    ].copy()

    error = merged["cams_pm25"] - merged["aurn_pm25"]

    correlation = merged["cams_pm25"].corr(
        merged["aurn_pm25"]
    )

    mae = error.abs().mean()
    rmse = np.sqrt((error ** 2).mean())
    bias = error.mean()

    summary_rows.append({
        "offset_hours": offset,
        "observations": len(merged),
        "correlation": correlation,
        "MAE": mae,
        "RMSE": rmse,
        "bias": bias
    })

summary = pd.DataFrame(summary_rows)

print("\n========== FAIR OFFSET COMPARISON ==========")

print(
    summary.to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}"
    )
)

# ------------------------------------------------------------
# BEST OFFSET BY METRIC
# ------------------------------------------------------------

print("\n========== BEST OFFSET BY METRIC ==========")

print(
    "Correlation:",
    int(summary.loc[summary["correlation"].idxmax(), "offset_hours"]),
    "hour(s)",
    f"({summary['correlation'].max():.4f})"
)

print(
    "MAE:",
    int(summary.loc[summary["MAE"].idxmin(), "offset_hours"]),
    "hour(s)",
    f"({summary['MAE'].min():.4f})"
)

print(
    "RMSE:",
    int(summary.loc[summary["RMSE"].idxmin(), "offset_hours"]),
    "hour(s)",
    f"({summary['RMSE'].min():.4f})"
)

print(
    "Absolute bias:",
    int(summary.loc[summary["bias"].abs().idxmin(), "offset_hours"]),
    "hour(s)",
    f"({summary.loc[summary['bias'].abs().idxmin(), 'bias']:.4f})"
)

print("\n========== ALIGNMENT DIAGNOSTIC COMPLETE ==========")

print(
    "Sign convention: offset -1 means CAMS timestamp t "
    "is compared with AURN timestamp t-1 hour."
)

print("No source timestamps were modified.")
