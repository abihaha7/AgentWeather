"""Historical ERA5/CAMS feature and target construction."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.features.epa_aqi import calculate_hourly_aqi


ERA5_COLUMNS = (
    "temperature_2m",
    "precipitation",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
)

CAMS_VARIABLES = {
    "NO2": ("cams_no2_ug_m3", "no2"),
    "PM2.5": ("cams_pm25_ug_m3", "pm2p5"),
    "PM10": ("cams_pm10_ug_m3", "pm10"),
    "O3": ("cams_o3_ug_m3", "o3"),
    "SO2": ("cams_so2_ug_m3", "so2"),
}


def read_era5(path: Path) -> pd.DataFrame:
    data = pd.read_csv(path)
    required = {"valid_time_utc", *ERA5_COLUMNS}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"ERA5 file missing columns: {sorted(missing)}")
    data["timestamp_utc"] = pd.to_datetime(
        data["valid_time_utc"], utc=True, errors="raise"
    )
    data = data.drop(columns=["valid_time_utc"])
    data = data.sort_values("timestamp_utc").reset_index(drop=True)
    if data["timestamp_utc"].duplicated().any():
        raise ValueError("ERA5 contains duplicate timestamps")
    return data


def validate_hourly_timeline(frame: pd.DataFrame) -> None:
    expected = pd.date_range(
        "2023-01-01T00:00:00Z",
        "2025-12-31T23:00:00Z",
        freq="h",
        tz="UTC",
    )
    actual = pd.DatetimeIndex(frame["timestamp_utc"])
    if len(frame) != 26304:
        raise ValueError(f"Expected 26304 hourly rows, got {len(frame)}")
    if not actual.equals(expected):
        raise ValueError("ERA5 timeline is not the complete 2023-2025 hourly UTC timeline")


def merge_uv_reference(frame: pd.DataFrame, path: Path) -> pd.DataFrame:
    uv = pd.read_csv(path)
    if set(uv.columns) != {"timestamp_utc", "uv_index"}:
        raise ValueError("Unexpected NASA UV snapshot columns")
    uv["timestamp_utc"] = pd.to_datetime(uv["timestamp_utc"], utc=True, errors="raise")
    validate_hourly_timeline(uv)
    values = pd.to_numeric(uv["uv_index"], errors="raise")
    if ((values.notna()) & ((~np.isfinite(values)) | (values < 0))).any():
        raise ValueError("NASA UV snapshot contains invalid UV Index values")
    if not pd.DatetimeIndex(frame["timestamp_utc"]).equals(pd.DatetimeIndex(uv["timestamp_utc"])):
        raise ValueError("NASA UV and historical timestamps do not match")
    result = frame.copy()
    result["uv_index"] = values.to_numpy()
    return result


def merge_cams_official_cell(
    frame: pd.DataFrame,
    cams_root: Path,
) -> pd.DataFrame:
    import tempfile
    import zipfile
    import shutil

    result = frame.copy()
    for output_name, variable in CAMS_VARIABLES.values():
        result[output_name] = np.nan

    for year in (2023, 2024):
        for month in range(1, 13):
            month_text = f"{month:02d}"
            for pollutant, (output_name, variable) in CAMS_VARIABLES.items():
                if pollutant == "PM2.5":
                    archive = cams_root / (
                        f"cams_pm25_{year}_01.nc"
                        if year == 2024 and month == 1
                        else f"cams_pm25_{year}_{month_text}_ranged.nc"
                    )
                else:
                    prefix = {"NO2": "no2", "PM10": "pm10", "O3": "o3", "SO2": "so2"}[
                        pollutant
                    ]
                    archive = cams_root / f"cams_{prefix}_{year}_{month_text}_ranged.nc"

                if not archive.exists():
                    raise FileNotFoundError(f"Missing CAMS archive: {archive}")

                if zipfile.is_zipfile(archive):
                    with tempfile.TemporaryDirectory() as temp_dir:
                        with zipfile.ZipFile(archive, "r") as zipped:
                            netcdf_members = [
                                name
                                for name in zipped.namelist()
                                if name.lower().endswith(".nc")
                            ]
                            if len(netcdf_members) != 1:
                                raise ValueError(
                                    f"{archive.name}: expected one NetCDF member"
                                )
                            member = netcdf_members[0]
                            extracted = Path(temp_dir) / Path(member).name
                            with zipped.open(member) as source:
                                with extracted.open("wb") as destination:
                                    shutil.copyfileobj(source, destination, length=256 * 1024)
                            month_values = _extract_month(
                                extracted,
                                archive,
                                variable,
                            )
                else:
                    month_values = _extract_month(
                        archive,
                        archive,
                        variable,
                    )

                times, values = month_values
                positions = pd.Index(result["timestamp_utc"]).get_indexer(times)
                matched = positions >= 0
                result.loc[result.index[positions[matched]], output_name] = values[matched]

    for output_name, _ in CAMS_VARIABLES.values():
        missing_2025 = result.loc[result["timestamp_utc"].dt.year == 2025, output_name]
        if missing_2025.notna().any():
            raise ValueError(f"{output_name} unexpectedly contains 2025 values")
    return result


def _extract_month(
    nc_path: Path,
    archive: Path,
    variable: str,
) -> tuple[pd.DatetimeIndex, np.ndarray]:
    import xarray as xr

    with xr.open_dataset(nc_path, engine="h5netcdf") as dataset:
        if variable not in dataset.data_vars:
            raise ValueError(
                f"{archive.name}: missing variable {variable}; "
                f"available={list(dataset.data_vars)}"
            )
        da = dataset[variable]
        if not {"time", "lat", "lon"}.issubset(set(da.dims)):
            raise ValueError(f"{archive.name}: unexpected dimensions {da.dims}")
        if da.shape[1] <= 215 or da.shape[2] <= 248:
            raise ValueError(f"{archive.name}: official grid cell is outside dimensions")
        times = pd.to_datetime(dataset["time"].values, utc=True)
        values = np.asarray(da[:, 215, 248].values, dtype=float)
        values[~np.isfinite(values)] = np.nan
        if times.duplicated().any():
            raise ValueError(f"{archive.name}: duplicate timestamps")
        expected = pd.date_range(times.min(), times.max(), freq="h", tz="UTC")
        if not pd.DatetimeIndex(times).equals(expected):
            raise ValueError(f"{archive.name}: timestamps are not continuous hourly")
        return pd.DatetimeIndex(times), values


def add_features_and_targets(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    uv_reference = result.pop("uv_index") if "uv_index" in result else None

    result["timestamp_london"] = result["timestamp_utc"].dt.tz_convert("Europe/London")
    result["location_id"] = "London"
    result["era5_source_version"] = "london_era5_hourly_2023_2025.csv"
    result["cams_source_version"] = "cams-europe-air-quality-reanalysis"
    result["cams_grid_row"] = 215
    result["cams_grid_column"] = 248

    result["era5_temperature_2m_c"] = result["temperature_2m"]
    result["era5_precipitation_mm"] = result["precipitation"]
    result["era5_relative_humidity_2m_pct"] = result["relative_humidity_2m"]
    result["era5_wind_speed_10m_kmh"] = result["wind_speed_10m"]
    result["era5_wind_direction_10m_deg"] = result["wind_direction_10m"]

    result["hour"] = result["timestamp_utc"].dt.hour
    result["day"] = result["timestamp_utc"].dt.day
    result["day_of_week"] = result["timestamp_utc"].dt.day_of_week
    result["month"] = result["timestamp_utc"].dt.month
    result["weekend"] = result["day_of_week"].isin((5, 6)).astype("int8")
    result["hour_sin"] = np.sin(2 * np.pi * result["hour"] / 24)
    result["hour_cos"] = np.cos(2 * np.pi * result["hour"] / 24)
    result["day_of_week_sin"] = np.sin(2 * np.pi * result["day_of_week"] / 7)
    result["day_of_week_cos"] = np.cos(2 * np.pi * result["day_of_week"] / 7)
    result["month_sin"] = np.sin(2 * np.pi * result["month"] / 12)
    result["month_cos"] = np.cos(2 * np.pi * result["month"] / 12)

    for base in (
        "era5_temperature_2m_c",
        "era5_precipitation_mm",
        "era5_relative_humidity_2m_pct",
        "era5_wind_speed_10m_kmh",
    ):
        result[f"{base}_change_1h"] = result[base].diff(1)
        result[f"{base}_change_24h"] = result[base].diff(24)

    rolling_weather = (
        "era5_temperature_2m_c",
        "era5_precipitation_mm",
        "era5_relative_humidity_2m_pct",
        "era5_wind_speed_10m_kmh",
    )
    for base in rolling_weather:
        result[f"{base}_rolling_mean_24h"] = result[base].rolling(24, min_periods=24).mean()
        result[f"{base}_rolling_mean_168h"] = result[base].rolling(168, min_periods=168).mean()
    result["era5_precipitation_mm_rolling_sum_24h"] = (
        result["era5_precipitation_mm"].rolling(24, min_periods=24).sum()
    )
    result["era5_precipitation_mm_rolling_sum_168h"] = (
        result["era5_precipitation_mm"].rolling(168, min_periods=168).sum()
    )

    for base in (
        "cams_pm25_ug_m3",
        "cams_pm10_ug_m3",
        "cams_o3_ug_m3",
        "cams_so2_ug_m3",
        "cams_no2_ug_m3",
    ):
        result[f"{base}_change_1h"] = result[base].diff(1)
        result[f"{base}_rolling_mean_24h"] = (
            result[base].rolling(24, min_periods=24).mean()
        )

    wind_degrees = result["era5_wind_direction_10m_deg"]
    radians = wind_degrees * np.pi / 180
    result["wind_direction_sin"] = np.sin(radians)
    result["wind_direction_cos"] = np.cos(radians)

    if uv_reference is None:
        result["uv_index"] = np.nan
        result["uv_source_status"] = "unavailable_pending_approved_historical_source"
    else:
        result["uv_index"] = uv_reference
        result["uv_source_status"] = "nasa_power_retrospective_reference_only"
    result["target_uv_index_t24"] = result["uv_index"].shift(-24)

    aqi_inputs = ["timestamp_utc", *(column for column, _ in CAMS_VARIABLES.values())]
    aqi = calculate_hourly_aqi(result[aqi_inputs])
    for column in aqi.columns:
        if column != "timestamp_utc":
            result[column] = aqi[column]

    result["target_temperature_t24_c"] = result["era5_temperature_2m_c"].shift(-24)
    result["target_precipitation_t24_mm"] = result["era5_precipitation_mm"].shift(-24)
    result["target_humidity_t24_pct"] = result["era5_relative_humidity_2m_pct"].shift(-24)
    result["target_wind_speed_t24_kmh"] = result["era5_wind_speed_10m_kmh"].shift(-24)
    result["target_wind_direction_t24_deg"] = (
        result["era5_wind_direction_10m_deg"].shift(-24)
    )
    result["target_aqi_estimate_t24"] = result["epa_aqi_estimate"].shift(-24)

    accumulated = []
    wet = []
    precipitation = result["era5_precipitation_mm"].to_numpy(dtype=float)
    for index in range(len(result)):
        if index + 24 >= len(result):
            accumulated.append(np.nan)
            wet.append(np.nan)
            continue
        window = precipitation[index + 1:index + 25]
        if len(window) != 24 or not np.isfinite(window).all():
            accumulated.append(np.nan)
            wet.append(np.nan)
        else:
            accumulated.append(float(window.sum()))
            wet.append(int(np.any(window >= 0.1)))

    result["target_precipitation_accumulated_t1_to_t24_mm"] = accumulated
    result["target_rain_any_hour_t1_to_t24"] = wet
    result = result.drop(columns=[column for column in ERA5_COLUMNS if column in result])
    return result
