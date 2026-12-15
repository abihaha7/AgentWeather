
import platform
from collections import namedtuple

# Windows compatibility workaround — must run before scientific imports.
platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)
platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import tempfile
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr


# --------------------------------------------------
# PATHS AND SETTINGS
# --------------------------------------------------

BASE = Path(".")
CAMS_FILE = BASE / "data/raw/cams_test/cams_pm25_2023_06_ranged.nc"
AURN_FILE = BASE / "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
OUTPUT_DIR = BASE / "data/processed"

CENTER_LAT = 215
CENTER_LON = 248
RADIUS = 2

START = pd.Timestamp("2023-06-11 00:00", tz="UTC")
END = pd.Timestamp("2023-06-14 00:00", tz="UTC")


# --------------------------------------------------
# LOAD AURN
# --------------------------------------------------

print("\n========== LOADING AURN ==========")

aurn_raw = pd.read_csv(AURN_FILE, skiprows=4)

aurn = aurn_raw.iloc[:, [0, 1, 17, 18]].copy()
aurn.columns = ["date", "time", "pm25", "status"]

aurn["date"] = aurn["date"].astype(str).str.strip()
aurn["time"] = aurn["time"].astype(str).str.strip()

# Convert hour-ending 24:00 into next-day 00:00.
is_24 = aurn["time"].str.startswith("24:")

aurn.loc[is_24, "date"] = (
    pd.to_datetime(
        aurn.loc[is_24, "date"],
        format="%d-%m-%Y"
    ) + pd.Timedelta(days=1)
).dt.strftime("%d-%m-%Y")

aurn.loc[is_24, "time"] = "00:00"

aurn["timestamp"] = pd.to_datetime(
    aurn["date"] + " " + aurn["time"],
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

# Convert hour-ending timestamps to the represented hour.
aurn["timestamp"] = (
    aurn["timestamp"] - pd.Timedelta(hours=1)
).dt.tz_localize("UTC")

aurn["pm25"] = pd.to_numeric(aurn["pm25"], errors="coerce")
aurn["status"] = aurn["status"].astype(str).str.strip()

aurn = aurn[
    (aurn["status"] == "R")
    & aurn["pm25"].notna()
    & (aurn["pm25"] >= 0)
    & aurn["timestamp"].notna()
].copy()

aurn = aurn[
    (aurn["timestamp"] >= START)
    & (aurn["timestamp"] < END)
]

aurn = aurn[["timestamp", "pm25"]].rename(
    columns={"pm25": "aurn_pm25"}
)

if aurn["timestamp"].duplicated().any():
    raise ValueError("Duplicate AURN timestamps detected.")

print("AURN observations:", len(aurn))

if len(aurn) != 72:
    raise ValueError(
        f"Expected 72 valid AURN observations, found {len(aurn)}."
    )


# --------------------------------------------------
# LOAD CAMS WITHOUT READING THE WHOLE FILE INTO RAM
# --------------------------------------------------

print("\n========== LOADING CAMS PM2.5 ==========")

temp_dir_obj = tempfile.TemporaryDirectory(
    prefix="pm25_june_spatial_",
    dir=str(CAMS_FILE.parent)
)

ds = None

try:
    # Extract the NetCDF member directly to disk.
    with zipfile.ZipFile(CAMS_FILE) as archive:

        nc_members = [
            name for name in archive.namelist()
            if name.endswith(".nc")
        ]

        if len(nc_members) != 1:
            raise RuntimeError(
                f"Expected exactly one NetCDF member, found: {nc_members}"
            )

        member_name = nc_members[0]

        print("NetCDF member:", member_name)

        extracted_path = archive.extract(
            member_name,
            path=temp_dir_obj.name
        )

    print("NetCDF extracted to temporary disk storage.")

    # Open NetCDF directly from disk.
    ds = xr.open_dataset(
        extracted_path,
        engine="h5netcdf"
    )

    print("Dataset dimensions:", dict(ds.sizes))
    print("PM2.5 variable:", ds["pm2p5"].attrs)

    # Define the 5x5 area around the original selected cell.
    lat_start = CENTER_LAT - RADIUS
    lat_end = CENTER_LAT + RADIUS + 1

    lon_start = CENTER_LON - RADIUS
    lon_end = CENTER_LON + RADIUS + 1

    if (
        lat_start < 0
        or lon_start < 0
        or lat_end > ds.sizes["lat"]
        or lon_end > ds.sizes["lon"]
    ):
        raise ValueError(
            "Requested 5x5 area exceeds dataset boundaries."
        )

    # Select only the 72 required timestamps.
    times = pd.to_datetime(
        ds["time"].values,
        utc=True
    )

    time_mask = (times >= START) & (times < END)
    time_positions = np.where(time_mask)[0]
    selected_times = times[time_mask]

    if len(selected_times) != 72:
        raise ValueError(
            f"Expected 72 CAMS hours, found {len(selected_times)}."
        )

    print("Selected CAMS hours:", len(selected_times))
    print("Grid area: 5 x 5 cells")

    # Load only the small required spatial/time subset.
    subset = (
        ds["pm2p5"]
        .isel(
            time=time_positions,
            lat=slice(lat_start, lat_end),
            lon=slice(lon_start, lon_end)
        )
        .load()
    )

    print("Loaded subset shape:", subset.shape)

    # --------------------------------------------------
    # EXTRACT ALL 25 CELLS
    # --------------------------------------------------

    print("\n========== EXTRACTING 25 GRID CELLS ==========")

    records = []

    for lat_idx in range(lat_start, lat_end):
        for lon_idx in range(lon_start, lon_end):

            local_lat = float(ds["lat"].values[lat_idx])
            local_lon = float(ds["lon"].values[lon_idx])

            values = subset.sel(
                lat=ds["lat"].values[lat_idx],
                lon=ds["lon"].values[lon_idx]
            ).values

            for timestamp, value in zip(selected_times, values):

                records.append({
                    "timestamp": timestamp,
                    "lat_idx": lat_idx,
                    "lon_idx": lon_idx,
                    "latitude": local_lat,
                    "longitude": local_lon,
                    "cams_pm25": float(value)
                })

    grid = pd.DataFrame(records)

finally:
    # Close the NetCDF before deleting temporary files.
    if ds is not None:
        ds.close()

    temp_dir_obj.cleanup()


# --------------------------------------------------
# MATCH CAMS WITH AURN
# --------------------------------------------------

print("\n========== MATCHING CAMS WITH AURN ==========")

grid = grid.merge(
    aurn,
    on="timestamp",
    how="inner",
    validate="many_to_one"
)

grid["error"] = grid["cams_pm25"] - grid["aurn_pm25"]
grid["absolute_error"] = grid["error"].abs()
grid["date"] = grid["timestamp"].dt.strftime("%Y-%m-%d")

print("Matched grid observations:", len(grid))
print("Expected:", 25 * 72)

if len(grid) != 25 * 72:
    raise ValueError(
        f"Expected {25 * 72} matched rows, found {len(grid)}."
    )


# --------------------------------------------------
# CELL-LEVEL METRICS: ALL 72 HOURS
# --------------------------------------------------

print("\n========== CELL PERFORMANCE: ALL 72 HOURS ==========")

summary = (
    grid.groupby(
        ["lat_idx", "lon_idx", "latitude", "longitude"]
    )
    .agg(
        matched_hours=("error", "count"),
        cams_mean=("cams_pm25", "mean"),
        aurn_mean=("aurn_pm25", "mean"),
        bias=("error", "mean"),
        mae=("absolute_error", "mean"),
        rmse=("error", lambda x: np.sqrt(np.mean(x ** 2)))
    )
    .reset_index()
    .sort_values("mae")
)

print(
    summary.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# --------------------------------------------------
# CELL-LEVEL METRICS: JUNE 12 ONLY
# --------------------------------------------------

print("\n========== CELL PERFORMANCE: JUNE 12 ==========")

june12 = grid[
    grid["date"] == "2023-06-12"
].copy()

summary_12 = (
    june12.groupby(
        ["lat_idx", "lon_idx", "latitude", "longitude"]
    )
    .agg(
        matched_hours=("error", "count"),
        cams_mean=("cams_pm25", "mean"),
        aurn_mean=("aurn_pm25", "mean"),
        bias=("error", "mean"),
        mae=("absolute_error", "mean"),
        rmse=("error", lambda x: np.sqrt(np.mean(x ** 2)))
    )
    .reset_index()
    .sort_values("mae")
)

print(
    summary_12.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# --------------------------------------------------
# SPATIAL FIELD VS AURN, EACH HOUR
# --------------------------------------------------

print("\n========== SPATIAL FIELD HOURLY SUMMARY ==========")

spatial_hourly = (
    grid.groupby("timestamp")
    .agg(
        aurn_pm25=("aurn_pm25", "first"),
        cams_min=("cams_pm25", "min"),
        cams_median=("cams_pm25", "median"),
        cams_mean=("cams_pm25", "mean"),
        cams_max=("cams_pm25", "max"),
        cams_std=("cams_pm25", "std")
    )
    .reset_index()
)

spatial_hourly["median_error"] = (
    spatial_hourly["cams_median"]
    - spatial_hourly["aurn_pm25"]
)

spatial_hourly["mean_error"] = (
    spatial_hourly["cams_mean"]
    - spatial_hourly["aurn_pm25"]
)

june12_spatial = spatial_hourly[
    spatial_hourly["timestamp"].dt.strftime("%Y-%m-%d")
    == "2023-06-12"
]

print(
    june12_spatial.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)


# --------------------------------------------------
# SAVE DIAGNOSTICS
# --------------------------------------------------

print("\n========== SAVING DIAGNOSTICS ==========")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

grid_path = (
    OUTPUT_DIR / "cams_pm25_june11_13_5x5_grid_hourly.csv"
)

all_summary_path = (
    OUTPUT_DIR / "cams_pm25_june11_13_5x5_cell_summary.csv"
)

day_summary_path = (
    OUTPUT_DIR / "cams_pm25_june12_5x5_cell_summary.csv"
)

spatial_path = (
    OUTPUT_DIR / "cams_pm25_june11_13_5x5_spatial_hourly.csv"
)

grid.to_csv(grid_path, index=False)
summary.to_csv(all_summary_path, index=False)
summary_12.to_csv(day_summary_path, index=False)
spatial_hourly.to_csv(spatial_path, index=False)

print("Saved:", grid_path)
print("Saved:", all_summary_path)
print("Saved:", day_summary_path)
print("Saved:", spatial_path)

print("\n5x5 SPATIAL DIAGNOSTIC COMPLETE")
