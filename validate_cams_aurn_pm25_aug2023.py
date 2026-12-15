
import platform
from collections import namedtuple

# Windows compatibility workaround.
# Must run before importing NumPy, pandas, xarray or h5py.
platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import zipfile
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr


# ============================================================
# CONFIGURATION
# ============================================================

YEAR = 2023
MONTH = 8

ARCHIVE_PATH = Path(
    "data/raw/cams_test/cams_pm25_2023_08_ranged.nc"
)

AURN_PATH = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

OUTPUT_DIR = Path("data/processed")

LAT_INDEX = 215
LON_INDEX = 248

POLLUTANT = "PM2.5"

# AURN columns after read_csv(skiprows=4)
AURN_DATE_COL = 0
AURN_TIME_COL = 1
AURN_PM25_COL = 17
AURN_STATUS_COL = 18


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def calculate_metrics(observed, predicted):
    observed = np.asarray(observed, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = predicted - observed

    return {
        "observations": len(observed),
        "correlation": (
            np.corrcoef(observed, predicted)[0, 1]
            if len(observed) > 1
            else np.nan
        ),
        "MAE": np.mean(np.abs(errors)),
        "RMSE": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors),
    }


def find_coordinate(dataset, candidates):
    for name in candidates:
        if name in dataset.coords:
            return name

    raise KeyError(
        f"Could not find coordinate from: {candidates}. "
        f"Available coordinates: {list(dataset.coords)}"
    )


# ============================================================
# STEP 1: CHECK INPUT FILES
# ============================================================

print("\n" + "=" * 65)
print("AUGUST 2023 CAMS-AURN PM2.5 VALIDATION")
print("=" * 65)

if not ARCHIVE_PATH.exists():
    raise FileNotFoundError(ARCHIVE_PATH)

if not AURN_PATH.exists():
    raise FileNotFoundError(AURN_PATH)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("\nInput files found.")
print("CAMS archive:", ARCHIVE_PATH)
print("AURN file:", AURN_PATH)


# ============================================================
# STEP 2: VERIFY AND EXTRACT CAMS ARCHIVE
# ============================================================

print("\nChecking CAMS ZIP integrity...")

with zipfile.ZipFile(ARCHIVE_PATH, "r") as archive:
    integrity = archive.testzip()

    if integrity is not None:
        raise RuntimeError(
            f"ZIP integrity failure in member: {integrity}"
        )

    nc_members = [
        name for name in archive.namelist()
        if name.endswith(".nc")
    ]

    if len(nc_members) != 1:
        raise RuntimeError(
            f"Expected one NetCDF member, found: {nc_members}"
        )

    member_name = nc_members[0]

    print("ZIP integrity: passed")
    print("NetCDF member:", member_name)

    with tempfile.TemporaryDirectory() as temp_dir:
        extracted_path = Path(temp_dir) / Path(member_name).name

        archive.extract(member_name, path=temp_dir)

        print("\nOpening NetCDF dataset...")

        with xr.open_dataset(
            extracted_path,
            engine="h5netcdf"
        ) as dataset:

            if "pm2p5" not in dataset.data_vars:
                raise KeyError(
                    "Expected variable 'pm2p5'. "
                    f"Available variables: {list(dataset.data_vars)}"
                )

            da = dataset["pm2p5"]

            lat_name = find_coordinate(
                dataset, ["latitude", "lat"]
            )

            lon_name = find_coordinate(
                dataset, ["longitude", "lon"]
            )

            time_name = find_coordinate(
                dataset, ["time", "valid_time"]
            )

            lat_dim = dataset[lat_name].dims[0]
            lon_dim = dataset[lon_name].dims[0]
            time_dim = dataset[time_name].dims[0]

            if LAT_INDEX >= dataset.sizes[lat_dim]:
                raise IndexError("Latitude index is out of range.")

            if LON_INDEX >= dataset.sizes[lon_dim]:
                raise IndexError("Longitude index is out of range.")

            latitude = float(
                dataset[lat_name].isel({lat_dim: LAT_INDEX}).values
            )

            longitude = float(
                dataset[lon_name].isel({lon_dim: LON_INDEX}).values
            )

            print("\nDataset dimensions:", dict(dataset.sizes))
            print("Variable:", "pm2p5")
            print("Units:", da.attrs.get("units", "Not specified"))
            print(
                "Selected grid cell:",
                f"({LAT_INDEX}, {LON_INDEX})"
            )
            print(
                f"Coordinates: {latitude:.4f}, {longitude:.4f}"
            )

            cams_values = (
                da.isel({
                    lat_dim: LAT_INDEX,
                    lon_dim: LON_INDEX
                })
                .values
            )

            cams_times = dataset[time_name].values

            cams = pd.DataFrame({
                "timestamp": pd.to_datetime(
                    cams_times, utc=True
                ),
                "cams_pm25": np.asarray(
                    cams_values, dtype=float
                )
            })


# ============================================================
# STEP 3: FILTER CAMS TO AUGUST 2023
# ============================================================

cams = cams.dropna(subset=["timestamp", "cams_pm25"])

cams = cams[
    (cams["timestamp"].dt.year == YEAR)
    & (cams["timestamp"].dt.month == MONTH)
].copy()

cams = cams.sort_values("timestamp")

if cams["timestamp"].duplicated().any():
    raise ValueError("Duplicate CAMS timestamps detected.")

print("\nCAMS August observations:", len(cams))

print(
    "CAMS time range:",
    cams["timestamp"].min(),
    "to",
    cams["timestamp"].max()
)

if len(cams) == 0:
    raise RuntimeError("No August CAMS observations were found.")


# ============================================================
# STEP 4: LOAD AURN BLOOMSBURY DATA
# ============================================================

print("\nLoading AURN Bloomsbury data...")

aurn_raw = pd.read_csv(
    AURN_PATH,
    skiprows=4,
    low_memory=False
)

aurn = pd.DataFrame({
    "date_raw": aurn_raw.iloc[:, AURN_DATE_COL].astype(str).str.strip(),
    "time_raw": aurn_raw.iloc[:, AURN_TIME_COL].astype(str).str.strip(),
    "aurn_pm25": pd.to_numeric(
        aurn_raw.iloc[:, AURN_PM25_COL],
        errors="coerce"
    ),
    "status": aurn_raw.iloc[:, AURN_STATUS_COL].astype(str).str.strip()
})

print("AURN raw rows:", len(aurn))

# Handle hour-ending 24:00.
is_24 = aurn["time_raw"].str.match(
    r"^24:00(?::00)?$",
    na=False
)

aurn["time_clean"] = aurn["time_raw"].where(
    ~is_24,
    "00:00"
)

aurn["timestamp"] = pd.to_datetime(
    aurn["date_raw"] + " " + aurn["time_clean"],
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

# Move 24:00 to the next calendar day.
aurn.loc[is_24, "timestamp"] = (
    aurn.loc[is_24, "timestamp"]
    + pd.Timedelta(days=1)
)

# Convert hour-ending to hour-starting convention.
aurn["timestamp"] = (
    aurn["timestamp"] - pd.Timedelta(hours=1)
)

# Treat established AURN timestamps as UTC.
aurn["timestamp"] = aurn["timestamp"].dt.tz_localize("UTC")

aurn = aurn.dropna(subset=["timestamp", "aurn_pm25"])

# Retain ratified, non-negative measurements only.
aurn = aurn[
    (aurn["status"] == "R")
    & (aurn["aurn_pm25"] >= 0)
].copy()

aurn = aurn[
    (aurn["timestamp"].dt.year == YEAR)
    & (aurn["timestamp"].dt.month == MONTH)
].copy()

aurn = aurn.sort_values("timestamp")

if aurn["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate ratified AURN timestamps detected."
    )

print("Ratified AURN August observations:", len(aurn))

print(
    "AURN time range:",
    aurn["timestamp"].min(),
    "to",
    aurn["timestamp"].max()
)


# ============================================================
# STEP 5: MATCH CAMS AND AURN
# ============================================================

print("\nMatching CAMS and AURN timestamps...")

matched = cams.merge(
    aurn[["timestamp", "aurn_pm25"]],
    on="timestamp",
    how="inner",
    validate="one_to_one"
)

matched = matched.sort_values("timestamp").reset_index(drop=True)

matched["error"] = (
    matched["cams_pm25"] - matched["aurn_pm25"]
)

matched["absolute_error"] = matched["error"].abs()

matched["hour"] = matched["timestamp"].dt.hour
matched["date"] = matched["timestamp"].dt.strftime("%Y-%m-%d")

print("\nMatching summary")
print("-" * 45)
print("CAMS observations:", len(cams))
print("Ratified AURN observations:", len(aurn))
print("Matched observations:", len(matched))

if len(matched) == 0:
    raise RuntimeError("No matched observations. Check timestamps.")

print(
    "Coverage against CAMS:",
    f"{len(matched) / len(cams) * 100:.2f}%"
)


# ============================================================
# STEP 6: OVERALL VALIDATION METRICS
# ============================================================

metrics = calculate_metrics(
    matched["aurn_pm25"],
    matched["cams_pm25"]
)

print("\n" + "=" * 65)
print("AUGUST 2023 VALIDATION RESULTS")
print("=" * 65)

for key, value in metrics.items():
    if isinstance(value, (float, np.floating)):
        print(f"{key}: {value:.4f}")
    else:
        print(f"{key}: {value}")


# ============================================================
# STEP 7: HOURLY ERROR ANALYSIS
# ============================================================

hourly = (
    matched.groupby("hour")
    .agg(
        observations=("error", "size"),
        mean_cams=("cams_pm25", "mean"),
        mean_aurn=("aurn_pm25", "mean"),
        MAE=("absolute_error", "mean"),
        RMSE=("error", lambda x: np.sqrt(np.mean(x ** 2))),
        bias=("error", "mean")
    )
    .reset_index()
)

print("\nHourly error summary:")
print(hourly.to_string(index=False))


# ============================================================
# STEP 8: CONCENTRATION BAND ANALYSIS
# ============================================================

bins = [0, 5, 10, 15, 25, 50, np.inf]

labels = [
    "0-5",
    "5-10",
    "10-15",
    "15-25",
    "25-50",
    "50+"
]

matched["concentration_band"] = pd.cut(
    matched["aurn_pm25"],
    bins=bins,
    labels=labels,
    right=False,
    include_lowest=True
)

bands = (
    matched.dropna(subset=["concentration_band"])
    .groupby("concentration_band", observed=False)
    .agg(
        observations=("error", "size"),
        MAE=("absolute_error", "mean"),
        RMSE=("error", lambda x: np.sqrt(np.mean(x ** 2))),
        bias=("error", "mean")
    )
    .reset_index()
)

print("\nConcentration band summary:")
print(bands.to_string(index=False))


# ============================================================
# STEP 9: DAILY ERROR ANALYSIS
# ============================================================

daily = (
    matched.groupby("date")
    .agg(
        observations=("error", "size"),
        mean_cams=("cams_pm25", "mean"),
        mean_aurn=("aurn_pm25", "mean"),
        MAE=("absolute_error", "mean"),
        RMSE=("error", lambda x: np.sqrt(np.mean(x ** 2))),
        bias=("error", "mean")
    )
    .reset_index()
)

daily["date"] = pd.to_datetime(daily["date"])

daily = daily.sort_values("MAE", ascending=False)

print("\nFive worst days by MAE:")
print(daily.head(5).to_string(index=False))


# ============================================================
# STEP 10: WORST INDIVIDUAL ERRORS
# ============================================================

worst = (
    matched.sort_values(
        "absolute_error",
        ascending=False
    )
    .head(20)
    .copy()
)

print("\nTwenty largest hourly errors:")
print(
    worst[
        [
            "timestamp",
            "cams_pm25",
            "aurn_pm25",
            "error",
            "absolute_error"
        ]
    ].to_string(index=False)
)


# ============================================================
# STEP 11: SAVE VALIDATION OUTPUTS
# ============================================================

prefix = "cams_aurn_pm25_validation_aug2023"

matched.to_csv(
    OUTPUT_DIR / f"{prefix}.csv",
    index=False
)

hourly.to_csv(
    OUTPUT_DIR / f"{prefix}_hourly.csv",
    index=False
)

bands.to_csv(
    OUTPUT_DIR / f"{prefix}_concentration_bands.csv",
    index=False
)

daily.to_csv(
    OUTPUT_DIR / f"{prefix}_daily.csv",
    index=False
)

worst.to_csv(
    OUTPUT_DIR / f"{prefix}_worst_errors.csv",
    index=False
)

print("\n" + "=" * 65)
print("AUGUST VALIDATION COMPLETE")
print("=" * 65)

print("\nSaved files:")

for suffix in [
    ".csv",
    "_hourly.csv",
    "_concentration_bands.csv",
    "_daily.csv",
    "_worst_errors.csv"
]:
    print(OUTPUT_DIR / f"{prefix}{suffix}")

print("\nOriginal CAMS and AURN source files were not modified.")
