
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

CAMS_ARCHIVE = Path(
    "data/raw/cams_test/cams_pm25_2023_07_ranged.nc"
)

STATIONS = {
    "Bloomsbury": {
        "path": Path(
            "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
        ),
        "value_col": 17,
        "status_col": 18,
        "method": "FIDAS",
    },
    "Camden": {
        "path": Path(
            "data/raw/uk_air_historical/CA1_2023.csv"
        ),
        "value_col": 14,
        "status_col": 15,
        "method": "BAM",
    },
    "Marylebone": {
        "path": Path(
            "data/raw/uk_air_historical/MY1_2023.csv"
        ),
        "value_col": 20,
        "status_col": 21,
        "method": "BAM",
    },
}

LAT_INDEX = 215
LON_INDEX = 248

START = pd.Timestamp("2023-07-21 00:00:00", tz="UTC")
END = pd.Timestamp("2023-07-25 00:00:00", tz="UTC")

OUTPUT_DIR = Path("data/processed")


# ============================================================
# AURN LOADER
# ============================================================

def load_aurn_station(name, config):

    raw = pd.read_csv(
        config["path"],
        skiprows=4,
        low_memory=False
    )

    data = pd.DataFrame({
        "date_raw": raw.iloc[:, 0].astype(str).str.strip(),
        "time_raw": raw.iloc[:, 1].astype(str).str.strip(),

        "pm25": pd.to_numeric(
            raw.iloc[:, config["value_col"]],
            errors="coerce"
        ),

        "status": (
            raw.iloc[:, config["status_col"]]
            .astype(str)
            .str.strip()
        ),
    })

    # Handle AURN hour-ending 24:00.
    is_24 = data["time_raw"].str.match(
        r"^24:00(?::00)?$",
        na=False
    )

    data["time_clean"] = data["time_raw"].where(
        ~is_24,
        "00:00"
    )

    data["timestamp"] = pd.to_datetime(
        data["date_raw"] + " " + data["time_clean"],
        format="%d-%m-%Y %H:%M",
        errors="coerce"
    )

    # Move 24:00 to the next calendar day.
    data.loc[is_24, "timestamp"] = (
        data.loc[is_24, "timestamp"]
        + pd.Timedelta(days=1)
    )

    # Convert hour-ending to hour-starting convention.
    data["timestamp"] = (
        data["timestamp"] - pd.Timedelta(hours=1)
    )

    # Established comparison convention: UTC.
    data["timestamp"] = (
        data["timestamp"].dt.tz_localize("UTC")
    )

    data = data.dropna(
        subset=["timestamp", "pm25"]
    )

    # Retain ratified, non-negative measurements only.
    data = data[
        (data["status"] == "R")
        & (data["pm25"] >= 0)
    ].copy()

    # Select July 21 through July 24.
    data = data[
        (data["timestamp"] >= START)
        & (data["timestamp"] < END)
    ].copy()

    if data["timestamp"].duplicated().any():
        raise ValueError(
            f"Duplicate ratified timestamps detected for {name}."
        )

    data["station"] = name
    data["method"] = config["method"]

    return data[
        ["timestamp", "station", "method", "pm25"]
    ].sort_values("timestamp")


# ============================================================
# LOAD CAMS
# ============================================================

print("\n" + "=" * 65)
print("JULY 2023 PM2.5 MULTI-STATION INVESTIGATION")
print("=" * 65)

if not CAMS_ARCHIVE.exists():
    raise FileNotFoundError(CAMS_ARCHIVE)

for name, config in STATIONS.items():
    if not config["path"].exists():
        raise FileNotFoundError(config["path"])

print("\nChecking CAMS archive...")

with zipfile.ZipFile(CAMS_ARCHIVE, "r") as archive:

    integrity = archive.testzip()

    if integrity is not None:
        raise RuntimeError(
            f"ZIP integrity error: {integrity}"
        )

    nc_members = [
        member
        for member in archive.namelist()
        if member.endswith(".nc")
    ]

    if len(nc_members) != 1:
        raise RuntimeError(
            f"Expected exactly one NetCDF member: {nc_members}"
        )

    member_name = nc_members[0]

    with tempfile.TemporaryDirectory() as temp_dir:

        archive.extract(
            member_name,
            path=temp_dir
        )

        nc_path = (
            Path(temp_dir)
            / Path(member_name).name
        )

        with xr.open_dataset(
            nc_path,
            engine="h5netcdf"
        ) as ds:

            if "pm2p5" not in ds.data_vars:
                raise KeyError(
                    "CAMS variable 'pm2p5' not found."
                )

            lat_name = (
                "lat" if "lat" in ds.coords else "latitude"
            )

            lon_name = (
                "lon" if "lon" in ds.coords else "longitude"
            )

            time_name = (
                "time" if "time" in ds.coords else "valid_time"
            )

            lat_dim = ds[lat_name].dims[0]
            lon_dim = ds[lon_name].dims[0]

            latitude = float(
                ds[lat_name]
                .isel({lat_dim: LAT_INDEX})
                .values
            )

            longitude = float(
                ds[lon_name]
                .isel({lon_dim: LON_INDEX})
                .values
            )

            values = (
                ds["pm2p5"]
                .isel({
                    lat_dim: LAT_INDEX,
                    lon_dim: LON_INDEX
                })
                .values
            )

            times = pd.to_datetime(
                ds[time_name].values,
                utc=True
            )

            cams = pd.DataFrame({
                "timestamp": times,
                "cams_pm25": np.asarray(
                    values,
                    dtype=float
                )
            })


print("CAMS ZIP integrity: passed")
print("NetCDF member:", member_name)
print("Selected grid cell:", (LAT_INDEX, LON_INDEX))
print(
    f"Coordinates: {latitude:.4f}, {longitude:.4f}"
)

cams = cams.dropna(
    subset=["timestamp", "cams_pm25"]
)

cams = cams[
    (cams["timestamp"] >= START)
    & (cams["timestamp"] < END)
].copy()

if cams["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate CAMS timestamps detected."
    )

print(
    "CAMS observations in investigation window:",
    len(cams)
)


# ============================================================
# LOAD THREE AURN STATIONS
# ============================================================

station_frames = []

print("\nLoading AURN station observations...")

for name, config in STATIONS.items():

    station_data = load_aurn_station(
        name,
        config
    )

    station_frames.append(station_data)

    print(
        f"{name}: {len(station_data)} ratified observations "
        f"({config['method']})"
    )

aurn_all = pd.concat(
    station_frames,
    ignore_index=True
)


# ============================================================
# DAILY STATION MEANS
# ============================================================

aurn_all["date"] = (
    aurn_all["timestamp"]
    .dt.strftime("%Y-%m-%d")
)

daily_station = (
    aurn_all.groupby(
        ["station", "date"]
    )
    .agg(
        observations=("pm25", "size"),
        mean_pm25=("pm25", "mean"),
        minimum=("pm25", "min"),
        maximum=("pm25", "max")
    )
    .reset_index()
)

print("\n" + "=" * 65)
print("AURN DAILY STATION MEASUREMENTS")
print("=" * 65)

print(
    daily_station.to_string(index=False)
)


# ============================================================
# CAMS VS EACH AURN STATION
# ============================================================

comparison_frames = []
summary_rows = []

for name in STATIONS:

    station_data = aurn_all[
        aurn_all["station"] == name
    ][
        ["timestamp", "pm25"]
    ]

    comparison = cams.merge(
        station_data,
        on="timestamp",
        how="inner",
        validate="one_to_one"
    )

    comparison = comparison.rename(
        columns={
            "pm25": "aurn_pm25"
        }
    )

    if comparison.empty:
        print(
            f"\nWARNING: No matched observations for {name}"
        )
        continue

    comparison["station"] = name

    comparison["error"] = (
        comparison["cams_pm25"]
        - comparison["aurn_pm25"]
    )

    comparison["absolute_error"] = (
        comparison["error"].abs()
    )

    comparison["date"] = (
        comparison["timestamp"]
        .dt.strftime("%Y-%m-%d")
    )

    comparison["hour"] = (
        comparison["timestamp"].dt.hour
    )

    summary_rows.append({
        "station": name,
        "matched_hours": len(comparison),

        "correlation": comparison[
            ["cams_pm25", "aurn_pm25"]
        ].corr().iloc[0, 1],

        "MAE": comparison["absolute_error"].mean(),

        "RMSE": np.sqrt(
            np.mean(comparison["error"] ** 2)
        ),

        "bias": comparison["error"].mean(),

        "mean_cams": comparison["cams_pm25"].mean(),

        "mean_aurn": comparison["aurn_pm25"].mean(),
    })

    comparison_frames.append(comparison)


# ============================================================
# OVERALL COMPARISON
# ============================================================

summary = pd.DataFrame(summary_rows)

print("\n" + "=" * 65)
print("CAMS VS EACH AURN STATION")
print("=" * 65)

print(
    summary.to_string(index=False)
)


# ============================================================
# DAILY CAMS COMPARISON
# ============================================================

if comparison_frames:

    all_comparisons = pd.concat(
        comparison_frames,
        ignore_index=True
    )

    daily_comparison = (
        all_comparisons.groupby(
            ["station", "date"]
        )
        .agg(
            matched_hours=("error", "size"),
            mean_cams=("cams_pm25", "mean"),
            mean_aurn=("aurn_pm25", "mean"),
            MAE=("absolute_error", "mean"),

            RMSE=(
                "error",
                lambda x: np.sqrt(np.mean(x ** 2))
            ),

            bias=("error", "mean")
        )
        .reset_index()
    )

    print("\n" + "=" * 65)
    print("DAILY CAMS COMPARISON")
    print("=" * 65)

    print(
        daily_comparison.to_string(index=False)
    )


# ============================================================
# HOURLY CAMS COMPARISON
# ============================================================

if comparison_frames:

    hourly_comparison = (
        all_comparisons.groupby(
            ["station", "hour"]
        )
        .agg(
            observations=("error", "size"),
            mean_cams=("cams_pm25", "mean"),
            mean_aurn=("aurn_pm25", "mean"),
            MAE=("absolute_error", "mean"),
            bias=("error", "mean")
        )
        .reset_index()
    )

    print("\n" + "=" * 65)
    print("HOURLY CAMS COMPARISON")
    print("=" * 65)

    print(
        hourly_comparison.to_string(index=False)
    )


# ============================================================
# JULY 23 HOURLY DETAIL
# ============================================================

if comparison_frames:

    july23 = all_comparisons[
        all_comparisons["date"] == "2023-07-23"
    ].copy()

    july23 = july23.sort_values(
        ["timestamp", "station"]
    )

    print("\n" + "=" * 65)
    print("JULY 23 HOURLY DETAIL")
    print("=" * 65)

    print(
        july23[
            [
                "timestamp",
                "station",
                "cams_pm25",
                "aurn_pm25",
                "error"
            ]
        ].to_string(index=False)
    )


# ============================================================
# SAVE OUTPUTS
# ============================================================

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

aurn_all.to_csv(
    OUTPUT_DIR
    / "jul2023_pm25_three_station_observations.csv",
    index=False
)

daily_station.to_csv(
    OUTPUT_DIR
    / "jul2023_pm25_three_station_daily.csv",
    index=False
)

summary.to_csv(
    OUTPUT_DIR
    / "jul2023_pm25_three_station_comparison.csv",
    index=False
)

if comparison_frames:

    all_comparisons.to_csv(
        OUTPUT_DIR
        / "jul2023_pm25_three_station_hourly_comparison.csv",
        index=False
    )

    daily_comparison.to_csv(
        OUTPUT_DIR
        / "jul2023_pm25_three_station_daily_comparison.csv",
        index=False
    )

    hourly_comparison.to_csv(
        OUTPUT_DIR
        / "jul2023_pm25_three_station_hourly_summary.csv",
        index=False
    )

    july23.to_csv(
        OUTPUT_DIR
        / "jul2023_pm25_july23_detail.csv",
        index=False
    )


# ============================================================
# COMPLETION
# ============================================================

print("\n" + "=" * 65)
print("INVESTIGATION EXPORTS SAVED")
print("=" * 65)

print(
    "Original CAMS and AURN source files were not modified."
)

print(
    "\nInvestigation period:",
    START,
    "to",
    END
)

print(
    "Selected CAMS grid cell:",
    (LAT_INDEX, LON_INDEX)
)

print(
    "\nOutput directory:",
    OUTPUT_DIR
)
