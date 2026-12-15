
import platform
from collections import namedtuple

# Windows compatibility workaround: must run before scientific imports.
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

# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

CAMS_ARCHIVE = Path(
    "data/raw/cams_test/cams_pm25_2023_06_ranged.nc"
)

AURN_DIR = Path("data/raw/uk_air_historical")
OUTPUT_DIR = Path("data/processed")

CAMS_LAT_IDX = 215
CAMS_LON_IDX = 248

START = pd.Timestamp("2023-06-11 00:00:00", tz="UTC")
END = pd.Timestamp("2023-06-14 00:00:00", tz="UTC")

STATIONS = {
    "Bloomsbury": {
        "file": AURN_DIR / "CLL2_2023_hourly_site.csv",
        "value_col": 17,
        "status_col": 18,
    },
    "Camden_Kerbside": {
        "file": AURN_DIR / "CA1_2023.csv",
        "value_col": 14,
        "status_col": 15,
    },
    "Marylebone_Road": {
        "file": AURN_DIR / "MY1_2023.csv",
        "value_col": 20,
        "status_col": 21,
    },
}

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# LOAD AURN STATION DATA
# ---------------------------------------------------------

def load_aurn_station(name, config):

    path = config["file"]

    if not path.exists():
        raise FileNotFoundError(f"Missing AURN file: {path}")

    df = pd.read_csv(path, skiprows=4, low_memory=False)

    values = pd.to_numeric(
        df.iloc[:, config["value_col"]],
        errors="coerce"
    )

    status = (
        df.iloc[:, config["status_col"]]
        .astype(str)
        .str.strip()
    )

    dates = pd.to_datetime(
        df["Date"],
        format="%d-%m-%Y",
        errors="coerce"
    )

    times = df["time"].astype(str).str.strip()
    is_24 = times.eq("24:00")

    normalized_times = times.where(~is_24, "00:00")

    timestamps = pd.to_datetime(
        dates.dt.strftime("%Y-%m-%d") + " " + normalized_times,
        errors="coerce"
    )

    timestamps.loc[is_24] += pd.Timedelta(days=1)

    # Preserve the same hour-ending conversion used in
    # the previous CAMS/AURN validation.
    timestamps = timestamps - pd.Timedelta(hours=1)

    # The established comparison convention treats these
    # converted AURN timestamps as UTC.
    timestamps = timestamps.dt.tz_localize("UTC")

    result = pd.DataFrame({
        "timestamp": timestamps,
        name: values,
        "status": status,
    })

    result = result[
        result["timestamp"].notna()
        & result[name].notna()
        & (result[name] >= 0)
        & (result["status"] == "R")
    ].copy()

    result = result[
        (result["timestamp"] >= START)
        & (result["timestamp"] < END)
    ]

    if result["timestamp"].duplicated().any():
        raise ValueError(f"Duplicate timestamps in {name}")

    print(
        f"{name}: {len(result)} ratified observations "
        f"within June 11–13"
    )

    return result[["timestamp", name]]


# ---------------------------------------------------------
# EXTRACT AND LOAD CAMS NETCDF
# ---------------------------------------------------------

def load_cams():

    if not CAMS_ARCHIVE.exists():
        raise FileNotFoundError(
            f"CAMS archive not found: {CAMS_ARCHIVE}"
        )

    with zipfile.ZipFile(CAMS_ARCHIVE, "r") as archive:

        bad_member = archive.testzip()

        if bad_member is not None:
            raise RuntimeError(
                f"ZIP integrity failure: {bad_member}"
            )

        nc_members = [
            name for name in archive.namelist()
            if name.endswith(".nc")
        ]

        if len(nc_members) != 1:
            raise RuntimeError(
                f"Expected one NetCDF member, found: {nc_members}"
            )

        member = nc_members[0]

        with tempfile.TemporaryDirectory() as temp_dir:

            extracted_path = Path(temp_dir) / Path(member).name
            archive.extract(member, path=temp_dir)

            with xr.open_dataset(
                extracted_path,
                engine="h5netcdf"
            ) as ds:

                if "pm2p5" not in ds:
                    raise KeyError(
                        f"pm2p5 not found. Variables: {list(ds.data_vars)}"
                    )

                da = ds["pm2p5"]

                lat_dim = next(
                    (d for d in da.dims if "lat" in d.lower()),
                    None
                )

                lon_dim = next(
                    (d for d in da.dims if "lon" in d.lower()),
                    None
                )

                if lat_dim is None or lon_dim is None:
                    raise RuntimeError(
                        f"Could not identify latitude/longitude dimensions: "
                        f"{da.dims}"
                    )

                if "time" not in da.dims:
                    raise RuntimeError(
                        f"Could not identify time dimension: {da.dims}"
                    )

                selected = da.isel({
                    lat_dim: CAMS_LAT_IDX,
                    lon_dim: CAMS_LON_IDX,
                }).load()

                times = pd.to_datetime(
                    ds["time"].values,
                    utc=True
                )

                values = np.asarray(selected.values).reshape(-1)

                cams = pd.DataFrame({
                    "timestamp": times,
                    "CAMS_PM25": values,
                })

    cams = cams[
        (cams["timestamp"] >= START)
        & (cams["timestamp"] < END)
    ].copy()

    cams = cams.dropna(subset=["CAMS_PM25"])

    if cams["timestamp"].duplicated().any():
        raise ValueError("Duplicate CAMS timestamps found.")

    print(f"CAMS selected observations: {len(cams)}")
    print(
        f"Selected grid cell: ({CAMS_LAT_IDX}, {CAMS_LON_IDX})"
    )

    return cams


# ---------------------------------------------------------
# MAIN COMPARISON
# ---------------------------------------------------------

print("\nLoading CAMS PM2.5...")
cams = load_cams()

print("\nLoading AURN stations...")

station_frames = []

for name, config in STATIONS.items():
    station_frames.append(
        load_aurn_station(name, config)
    )

# Join each station to the same CAMS timestamps.
comparison = cams.copy()

for station_df in station_frames:
    comparison = comparison.merge(
        station_df,
        on="timestamp",
        how="left",
        validate="one_to_one"
    )

station_names = list(STATIONS.keys())

# Save raw comparison before calculating errors.
comparison = comparison.sort_values("timestamp")

# ---------------------------------------------------------
# METRICS
# ---------------------------------------------------------

print("\n" + "=" * 75)
print("CAMS VS EACH AURN STATION — JUNE 11–13")
print("=" * 75)

metrics = []

for station in station_names:

    matched = comparison[
        comparison["CAMS_PM25"].notna()
        & comparison[station].notna()
    ].copy()

    error = matched["CAMS_PM25"] - matched[station]

    mae = error.abs().mean()
    rmse = np.sqrt((error ** 2).mean())
    bias = error.mean()

    correlation = (
        matched["CAMS_PM25"].corr(matched[station])
        if len(matched) > 1 else np.nan
    )

    row = {
        "station": station,
        "matched_hours": len(matched),
        "correlation": correlation,
        "MAE": mae,
        "RMSE": rmse,
        "bias": bias,
        "CAMS_mean": matched["CAMS_PM25"].mean(),
        "AURN_mean": matched[station].mean(),
    }

    metrics.append(row)

    print(f"\n{station}")
    print(f"Matched hours: {len(matched)}")
    print(f"Correlation: {correlation:.4f}")
    print(f"MAE: {mae:.4f} µg/m³")
    print(f"RMSE: {rmse:.4f} µg/m³")
    print(f"Bias: {bias:+.4f} µg/m³")
    print(f"CAMS mean: {row['CAMS_mean']:.4f}")
    print(f"AURN mean: {row['AURN_mean']:.4f}")

metrics_df = pd.DataFrame(metrics)

# ---------------------------------------------------------
# COMMON THREE-STATION TIMESTAMPS
# ---------------------------------------------------------

common = comparison.dropna(
    subset=["CAMS_PM25"] + station_names
).copy()

print("\n" + "=" * 75)
print("COMMON THREE-STATION TIMESTAMPS")
print("=" * 75)

print(f"Common matched hours: {len(common)}")

for station in station_names:

    error = common["CAMS_PM25"] - common[station]

    print(
        f"{station}: "
        f"MAE={error.abs().mean():.4f}, "
        f"RMSE={np.sqrt((error ** 2).mean()):.4f}, "
        f"Bias={error.mean():+.4f}"
    )

# ---------------------------------------------------------
# HOURLY ERROR TABLE
# ---------------------------------------------------------

for station in station_names:
    comparison[f"{station}_error"] = (
        comparison["CAMS_PM25"] - comparison[station]
    )

# June 12 focus.
june12 = comparison[
    comparison["timestamp"].dt.date
    == pd.Timestamp("2023-06-12").date()
].copy()

print("\n" + "=" * 75)
print("JUNE 12 HOURLY CAMS VS AURN")
print("=" * 75)

display_columns = (
    ["timestamp", "CAMS_PM25"]
    + station_names
    + [f"{s}_error" for s in station_names]
)

print(
    june12[display_columns].to_string(index=False)
)

# ---------------------------------------------------------
# DAILY METRICS PER STATION
# ---------------------------------------------------------

comparison["date"] = comparison["timestamp"].dt.date

daily_rows = []

for date, group in comparison.groupby("date"):

    for station in station_names:

        matched = group.dropna(
            subset=["CAMS_PM25", station]
        )

        if matched.empty:
            continue

        error = matched["CAMS_PM25"] - matched[station]

        daily_rows.append({
            "date": date,
            "station": station,
            "matched_hours": len(matched),
            "MAE": error.abs().mean(),
            "RMSE": np.sqrt((error ** 2).mean()),
            "bias": error.mean(),
        })

daily_metrics = pd.DataFrame(daily_rows)

print("\n" + "=" * 75)
print("DAILY CAMS VALIDATION METRICS")
print("=" * 75)

print(daily_metrics.to_string(index=False))

# ---------------------------------------------------------
# SAVE OUTPUTS
# ---------------------------------------------------------

comparison_path = (
    OUTPUT_DIR / "cams_pm25_three_stations_june11_13.csv"
)

june12_path = (
    OUTPUT_DIR / "cams_pm25_three_stations_june12_hourly.csv"
)

metrics_path = (
    OUTPUT_DIR / "cams_pm25_three_stations_june11_13_metrics.csv"
)

daily_path = (
    OUTPUT_DIR / "cams_pm25_three_stations_june11_13_daily_metrics.csv"
)

common_path = (
    OUTPUT_DIR / "cams_pm25_three_stations_common_timestamps.csv"
)

comparison.to_csv(comparison_path, index=False)
june12.to_csv(june12_path, index=False)
metrics_df.to_csv(metrics_path, index=False)
daily_metrics.to_csv(daily_path, index=False)
common.to_csv(common_path, index=False)

print("\nSaved files:")

for path in [
    comparison_path,
    june12_path,
    metrics_path,
    daily_path,
    common_path,
]:
    print(path)

print("\nThree-station CAMS validation completed.")
