
import platform
from collections import namedtuple

# Windows compatibility workaround: must run before scientific imports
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

DATE = "2023-06-12"
LAT_IDX = 215
LON_IDX = 248

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

CAMS_FILES = {
    "NO2": Path(
        "data/raw/cams_test/cams_no2_2023_06_ranged.nc"
    ),
    "PM2.5": Path(
        "data/raw/cams_test/cams_pm25_2023_06_ranged.nc"
    ),
}

VARIABLES = {
    "NO2": {
        "cams": "no2",
        "aurn_value": 8,
        "aurn_status": 9,
    },
    "PM2.5": {
        "cams": "pm2p5",
        "aurn_value": 17,
        "aurn_status": 18,
    },
}

# --------------------------------------------------
# LOAD AURN DATA
# --------------------------------------------------

print("\n========== LOADING AURN ==========")

aurn = pd.read_csv(AURN_FILE, skiprows=4)

aurn["date_time_text"] = (
    aurn.iloc[:, 0].astype(str).str.strip()
    + " "
    + aurn.iloc[:, 1].astype(str).str.strip()
)

# Convert 24:00 to next day's 00:00.
aurn["timestamp"] = pd.to_datetime(
    aurn["date_time_text"].str.replace(
        " 24:00", " 00:00", regex=False
    ),
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

# The AURN timestamps are hour-ending.
# Shift back exactly one hour to obtain the hourly interval start.
hour_24 = aurn.iloc[:, 1].astype(str).str.strip().eq("24:00")
aurn.loc[hour_24, "timestamp"] += pd.Timedelta(days=1)
aurn["timestamp"] -= pd.Timedelta(hours=1)

aurn["timestamp"] = (
    aurn["timestamp"].dt.tz_localize("UTC")
)

aurn = aurn[
    aurn["timestamp"].dt.strftime("%Y-%m-%d") == DATE
].copy()

print("AURN June 12 rows:", len(aurn))

# --------------------------------------------------
# EXTRACT CAMS VALUES
# --------------------------------------------------

cams_results = {}

for pollutant, config in VARIABLES.items():

    archive_path = CAMS_FILES[pollutant]
    variable_name = config["cams"]

    print(f"\n========== CAMS {pollutant} ==========")

    with zipfile.ZipFile(archive_path, "r") as archive:

        print("ZIP integrity:", archive.testzip())

        members = [
            name for name in archive.namelist()
            if name.endswith(".nc")
        ]

        if len(members) != 1:
            raise ValueError(
                f"Expected one NetCDF member, found: {members}"
            )

        with archive.open(members[0]) as nc_file:

            with xr.open_dataset(
                nc_file,
                engine="h5netcdf"
            ) as dataset:

                variable = dataset[variable_name]

                print("Variable:", variable_name)
                print("Attributes:", variable.attrs)

                latitude = float(
                    dataset["lat"].values[LAT_IDX]
                )

                longitude = float(
                    dataset["lon"].values[LON_IDX]
                )

                print(
                    f"Selected cell: ({LAT_IDX}, {LON_IDX})"
                )
                print(
                    f"Coordinates: {latitude:.4f}, "
                    f"{longitude:.4f}"
                )

                series = variable.isel(
                    lat=LAT_IDX,
                    lon=LON_IDX
                ).to_series()

                series.index = pd.to_datetime(series.index)

                series.index = series.index.tz_localize("UTC")

                series = series[
                    series.index.strftime("%Y-%m-%d") == DATE
                ]

                cams_results[pollutant] = series

# --------------------------------------------------
# PREPARE AURN VALUES
# --------------------------------------------------

aurn_results = {}

for pollutant, config in VARIABLES.items():

    values = pd.to_numeric(
        aurn.iloc[:, config["aurn_value"]],
        errors="coerce"
    )

    status = (
        aurn.iloc[:, config["aurn_status"]]
        .astype(str)
        .str.strip()
    )

    valid = (
        (status == "R")
        & values.notna()
        & (values >= 0)
        & aurn["timestamp"].notna()
    )

    temp = pd.DataFrame({
        "timestamp": aurn.loc[valid, "timestamp"],
        f"aurn_{pollutant}": values.loc[valid],
    })

    aurn_results[pollutant] = temp.set_index("timestamp")

# --------------------------------------------------
# BUILD HOURLY COMPARISON
# --------------------------------------------------

print("\n========== JUNE 12 COMPARISON ==========")

comparison = pd.DataFrame(index=cams_results["PM2.5"].index)

for pollutant in VARIABLES:

    comparison[f"cams_{pollutant}"] = cams_results[pollutant]

    comparison = comparison.join(
        aurn_results[pollutant],
        how="left"
    )

    comparison[f"error_{pollutant}"] = (
        comparison[f"cams_{pollutant}"]
        - comparison[f"aurn_{pollutant}"]
    )

comparison = comparison.sort_index()

print("\nHourly comparison:")
print(comparison.to_string())

# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("\n========== SUMMARY ==========")

for pollutant in VARIABLES:

    cams_col = f"cams_{pollutant}"
    aurn_col = f"aurn_{pollutant}"
    error_col = f"error_{pollutant}"

    valid = comparison[
        [cams_col, aurn_col, error_col]
    ].dropna()

    print(f"\n{pollutant}")
    print("Matched hours:", len(valid))

    if len(valid):
        print(
            "CAMS mean:",
            round(valid[cams_col].mean(), 4)
        )
        print(
            "AURN mean:",
            round(valid[aurn_col].mean(), 4)
        )
        print(
            "Mean error:",
            round(valid[error_col].mean(), 4)
        )
        print(
            "MAE:",
            round(valid[error_col].abs().mean(), 4)
        )
        print(
            "RMSE:",
            round(
                (valid[error_col] ** 2).mean() ** 0.5,
                4
            )
        )

# --------------------------------------------------
# SAVE INVESTIGATION OUTPUT
# --------------------------------------------------

output_path = Path(
    "data/processed/"
    "cams_aurn_jun12_pm25_no2_investigation.csv"
)

output_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

comparison.to_csv(output_path, index_label="timestamp")

print("\nSaved:", output_path)
print("\nINVESTIGATION EXTRACTION COMPLETE")
