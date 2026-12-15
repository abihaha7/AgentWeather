
import platform
from collections import namedtuple

# Windows compatibility workaround
platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import zipfile
import pandas as pd
import xarray as xr
from pathlib import Path

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

CAM_FILE = Path(
    "data/raw/cams_test/cams_pm25_2023_06_ranged.nc"
)

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

OUTPUT = Path(
    "data/processed/cams_aurn_pm25_june11_13_diagnostic.csv"
)

LAT_IDX = 215
LON_IDX = 248

# --------------------------------------------------
# LOAD CAMS PM2.5
# --------------------------------------------------

print("\n========== CAMS PM2.5 ==========")

with zipfile.ZipFile(CAM_FILE, "r") as archive:

    print("ZIP integrity:", archive.testzip())

    members = [
        name for name in archive.namelist()
        if name.endswith(".nc")
    ]

    if len(members) != 1:
        raise ValueError(f"Unexpected archive members: {members}")

    with archive.open(members[0]) as nc_file:

        with xr.open_dataset(
            nc_file,
            engine="h5netcdf"
        ) as ds:

            variable = ds["pm2p5"]

            print("Variable attributes:", variable.attrs)

            cams = variable.isel(
                lat=LAT_IDX,
                lon=LON_IDX
            ).to_series()

            cams.index = pd.DatetimeIndex(
                cams.index
            ).tz_localize("UTC")

            cams.name = "cams_pm25"

            cams = cams[
                (cams.index >= "2023-06-11")
                & (cams.index < "2023-06-14")
            ]

# --------------------------------------------------
# LOAD AURN PM2.5
# --------------------------------------------------

print("\n========== AURN PM2.5 ==========")

aurn = pd.read_csv(AURN_FILE, skiprows=4)

date_text = aurn.iloc[:, 0].astype(str).str.strip()
time_text = aurn.iloc[:, 1].astype(str).str.strip()

is_24 = time_text.eq("24:00")

normalized_time = time_text.mask(is_24, "00:00")

timestamps = pd.to_datetime(
    date_text + " " + normalized_time,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

timestamps.loc[is_24] += pd.Timedelta(days=1)
timestamps -= pd.Timedelta(hours=1)

aurn["timestamp"] = timestamps.dt.tz_localize("UTC")

aurn["aurn_pm25"] = pd.to_numeric(
    aurn.iloc[:, 17],
    errors="coerce"
)

aurn["status"] = (
    aurn.iloc[:, 18].astype(str).str.strip()
)

aurn = aurn[
    (aurn["timestamp"] >= "2023-06-11")
    & (aurn["timestamp"] < "2023-06-14")
    & (aurn["status"] == "R")
    & aurn["aurn_pm25"].notna()
    & (aurn["aurn_pm25"] >= 0)
].copy()

aurn = aurn.set_index("timestamp")

# --------------------------------------------------
# MATCH DATA
# --------------------------------------------------

comparison = pd.concat(
    [cams, aurn["aurn_pm25"]],
    axis=1,
    join="inner"
).sort_index()

comparison["error"] = (
    comparison["cams_pm25"]
    - comparison["aurn_pm25"]
)

comparison["absolute_error"] = (
    comparison["error"].abs()
)

comparison["date"] = (
    comparison.index.strftime("%Y-%m-%d")
)

comparison["hour"] = comparison.index.hour

print("\n========== MATCHED OBSERVATIONS ==========")
print("Matched hours:", len(comparison))

print("\nHourly observations:")
print(
    comparison[
        [
            "cams_pm25",
            "aurn_pm25",
            "error",
            "absolute_error"
        ]
    ].round(3).to_string()
)

# --------------------------------------------------
# DAILY SUMMARY
# --------------------------------------------------

print("\n========== DAILY SUMMARY ==========")

daily = comparison.groupby("date").agg(
    matched_hours=("error", "count"),
    cams_mean=("cams_pm25", "mean"),
    aurn_mean=("aurn_pm25", "mean"),
    bias=("error", "mean"),
    mae=("absolute_error", "mean"),
    rmse=("error", lambda x: (x.pow(2).mean()) ** 0.5),
    max_absolute_error=("absolute_error", "max")
)

print(daily.round(4).to_string())

# --------------------------------------------------
# HOURLY PATTERN
# --------------------------------------------------

print("\n========== HOURLY ERROR PROFILE ==========")

hourly = comparison.groupby("hour").agg(
    observations=("error", "count"),
    mean_error=("error", "mean"),
    mae=("absolute_error", "mean")
)

print(hourly.round(4).to_string())

# --------------------------------------------------
# SAVE OUTPUTS
# --------------------------------------------------

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

comparison.to_csv(
    OUTPUT,
    index_label="timestamp"
)

daily.to_csv(
    OUTPUT.with_name(
        "cams_aurn_pm25_june11_13_daily_summary.csv"
    )
)

hourly.to_csv(
    OUTPUT.with_name(
        "cams_aurn_pm25_june11_13_hourly_summary.csv"
    )
)

print("\nSaved hourly comparison:", OUTPUT)
print("Saved daily summary.")
print("Saved hourly summary.")
print("\nDIAGNOSTIC COMPLETE")
