
"""Prepare and validate historical Hopsworks Feature Group DataFrames.

This script is read-only:
- Loads the existing canonical training datasets.
- Prepares three source-separated observation DataFrames.
- Prepares three separate target DataFrames.
- Validates timestamps, columns, types, and missing values.
- Does not connect to Hopsworks or modify source files.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd


# Add the AgentWeather project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.features.training_adapter import load_training_sources


# Define the ERA5 weather observation columns.
WEATHER_OBSERVATION_COLUMNS = [
    "timestamp_utc",
    "location_id",
    "timestamp_london",
    "era5_source_version",
    "era5_temperature_2m_c",
    "era5_precipitation_mm",
    "era5_relative_humidity_2m_pct",
    "era5_wind_speed_10m_kmh",
    "era5_wind_direction_10m_deg",
    "hour",
    "day",
    "day_of_week",
    "month",
    "weekend",
    "hour_sin",
    "hour_cos",
    "day_of_week_sin",
    "day_of_week_cos",
    "month_sin",
    "month_cos",
    "era5_temperature_2m_c_change_1h",
    "era5_temperature_2m_c_change_24h",
    "era5_precipitation_mm_change_1h",
    "era5_precipitation_mm_change_24h",
    "era5_relative_humidity_2m_pct_change_1h",
    "era5_relative_humidity_2m_pct_change_24h",
    "era5_wind_speed_10m_kmh_change_1h",
    "era5_wind_speed_10m_kmh_change_24h",
    "era5_temperature_2m_c_rolling_mean_24h",
    "era5_temperature_2m_c_rolling_mean_168h",
    "era5_precipitation_mm_rolling_mean_24h",
    "era5_precipitation_mm_rolling_mean_168h",
    "era5_relative_humidity_2m_pct_rolling_mean_24h",
    "era5_relative_humidity_2m_pct_rolling_mean_168h",
    "era5_wind_speed_10m_kmh_rolling_mean_24h",
    "era5_wind_speed_10m_kmh_rolling_mean_168h",
    "era5_precipitation_mm_rolling_sum_24h",
    "era5_precipitation_mm_rolling_sum_168h",
    "wind_direction_sin",
    "wind_direction_cos",
]


# Define CAMS-derived features already present in the weather dataset.
CAMS_DERIVED_COLUMNS = [
    f"cams_{pollutant}_ug_m3_{feature}"
    for pollutant in ("no2", "pm25", "pm10", "o3", "so2")
    for feature in ("change_1h", "rolling_mean_24h")
]


# Define AQI observations that actually exist in the dedicated AQI dataset.
# CAMS provenance metadata is joined separately from the canonical weather file.
# The entirely empty invalid_inputs field is intentionally excluded.
AQI_OBSERVATION_COLUMNS = [
    "timestamp_utc",
    "cams_pm25_ug_m3",
    "cams_pm10_ug_m3",
    "cams_o3_ug_m3",
    "cams_so2_ug_m3",
    "cams_no2_ug_m3",
    "epa_pm25_subindex",
    "epa_pm10_subindex",
    "epa_o3_subindex",
    "epa_so2_subindex",
    "epa_no2_subindex",
    "epa_aqi_estimate_valid_input_count",
    "epa_aqi_available_subindices",
    "epa_aqi_estimate",
    "epa_aqi_estimate_driving_pollutant",
    "epa_aqi_estimate_missing_inputs",
    "epa_aqi_strict_eligible",
]


# Define the weather target columns available in the canonical dataset.
WEATHER_TARGET_COLUMNS = [
    "timestamp_utc",
    "target_temperature_t24_c",
    "target_precipitation_t24_mm",
    "target_humidity_t24_pct",
    "target_wind_speed_t24_kmh",
    "target_wind_direction_t24_deg",
    "target_precipitation_accumulated_t1_to_t24_mm",
    "target_rain_any_hour_t1_to_t24",
]


# Check that every requested column exists.
def require_columns(
    dataframe: pd.DataFrame,
    columns: list[str],
    dataset_name: str,
) -> None:
    missing = sorted(set(columns) - set(dataframe.columns))

    if missing:
        raise ValueError(
            f"{dataset_name} is missing required columns: {missing}"
        )


# Validate UTC timestamps and continuous hourly coverage.
def validate_timestamps(
    dataframe: pd.DataFrame,
    group_name: str,
) -> None:
    timestamps = dataframe["timestamp_utc"]

    if timestamps.isna().any():
        raise ValueError(f"{group_name}: missing timestamps found")

    if timestamps.duplicated().any():
        raise ValueError(f"{group_name}: duplicate timestamps found")

    if not timestamps.is_monotonic_increasing:
        raise ValueError(f"{group_name}: timestamps are not sorted")

    if str(timestamps.dt.tz) != "UTC":
        raise ValueError(
            f"{group_name}: expected UTC timestamps, "
            f"got {timestamps.dt.tz}"
        )

    expected = pd.date_range(
        start=timestamps.iloc[0],
        periods=len(timestamps),
        freq="h",
    )

    actual = timestamps.reset_index(drop=True)
    expected_series = pd.Series(expected, name="timestamp_utc")

    if not actual.equals(expected_series):
        raise ValueError(
            f"{group_name}: timestamps are not continuous hourly"
        )


# Prepare all six DataFrames without modifying source datasets.
def prepare_feature_groups(sources):
    weather_source = sources.weather
    aqi_source = sources.aqi
    uv_source = sources.uv

    # Prepare the ERA5-only historical observation group.
    require_columns(
        weather_source,
        WEATHER_OBSERVATION_COLUMNS,
        "Weather dataset",
    )

    weather_historical = (
        weather_source[WEATHER_OBSERVATION_COLUMNS]
        .copy()
        .sort_values("timestamp_utc")
        .reset_index(drop=True)
    )

    # Obtain CAMS provenance and derived features from the weather dataset.
    cams_metadata_columns = [
        "timestamp_utc",
        "cams_source_version",
        "cams_grid_row",
        "cams_grid_column",
        *CAMS_DERIVED_COLUMNS,
    ]

    require_columns(
        weather_source,
        cams_metadata_columns,
        "Weather dataset CAMS fields",
    )

    cams_metadata = weather_source[cams_metadata_columns].copy()

    # Validate the dedicated AQI observation columns.
    require_columns(
        aqi_source,
        AQI_OBSERVATION_COLUMNS,
        "AQI dataset",
    )

    aqi_observations = aqi_source[AQI_OBSERVATION_COLUMNS].copy()

    # Join CAMS provenance and derived features by exact UTC timestamp.
    aqi_historical = aqi_observations.merge(
        cams_metadata,
        on="timestamp_utc",
        how="left",
        validate="one_to_one",
        indicator=True,
    )

    unmatched = int((aqi_historical["_merge"] != "both").sum())

    if unmatched:
        raise ValueError(
            f"AQI/CAMS join has {unmatched} unmatched timestamps"
        )

    aqi_historical = (
        aqi_historical
        .drop(columns="_merge")
        .sort_values("timestamp_utc")
        .reset_index(drop=True)
    )

    # Prepare the NASA POWER UV observation group.
    uv_columns = [
        "timestamp_utc",
        "nasa_power_uv_index",
    ]

    require_columns(
        uv_source,
        uv_columns,
        "UV dataset",
    )

    uv_historical = (
        uv_source[uv_columns]
        .copy()
        .sort_values("timestamp_utc")
        .reset_index(drop=True)
    )

    # Prepare weather targets without duplicate AQI or UV targets.
    require_columns(
        weather_source,
        WEATHER_TARGET_COLUMNS,
        "Weather target dataset",
    )

    weather_targets = weather_source[WEATHER_TARGET_COLUMNS].copy()

    # Derive the exact-t+24 measurable-rain classification label.
    precipitation = pd.to_numeric(
        weather_targets["target_precipitation_t24_mm"],
        errors="raise",
    )

    rain_event = pd.Series(
        float("nan"),
        index=weather_targets.index,
        dtype="float64",
    )

    valid_precipitation = precipitation.notna()

    rain_event.loc[valid_precipitation] = (
        precipitation.loc[valid_precipitation] >= 0.1
    ).astype("float64")

    weather_targets["rain_event_t24"] = rain_event

    # Preserve all 24 AQI target horizons.
    aqi_target_columns = [
        "timestamp_utc",
        *[
            f"target_aqi_estimate_t{i:02d}"
            for i in range(1, 25)
        ],
    ]

    require_columns(
        aqi_source,
        aqi_target_columns,
        "AQI target dataset",
    )

    aqi_targets = (
        aqi_source[aqi_target_columns]
        .copy()
        .sort_values("timestamp_utc")
        .reset_index(drop=True)
    )

    # Preserve all 24 UV target horizons.
    uv_target_columns = [
        "timestamp_utc",
        *[
            f"target_uv_index_t{i:02d}"
            for i in range(1, 25)
        ],
    ]

    require_columns(
        uv_source,
        uv_target_columns,
        "UV target dataset",
    )

    uv_targets = (
        uv_source[uv_target_columns]
        .copy()
        .sort_values("timestamp_utc")
        .reset_index(drop=True)
    )

    return {
        "london_weather_historical": weather_historical,
        "london_aqi_historical": aqi_historical,
        "london_uv_historical": uv_historical,
        "london_weather_targets": weather_targets,
        "london_aqi_targets": aqi_targets,
        "london_uv_targets": uv_targets,
    }


# Print validation results without writing or uploading data.
def print_validation_report(
    groups: dict[str, pd.DataFrame],
) -> None:
    print("\n" + "=" * 75)
    print("HOPSWORKS FEATURE GROUP PREPARATION REPORT")
    print("=" * 75)

    for group_name, dataframe in groups.items():
        validate_timestamps(dataframe, group_name)

        print(f"\n--- {group_name} ---")
        print(f"Rows: {len(dataframe):,}")
        print(f"Columns: {len(dataframe.columns)}")

        print(
            "Time range:",
            dataframe["timestamp_utc"].iloc[0],
            "to",
            dataframe["timestamp_utc"].iloc[-1],
        )

        print("\nColumn types:")
        print(dataframe.dtypes.to_string())

        missing = dataframe.isna().sum()
        missing = missing[missing > 0]

        print("\nMissing values:")

        if missing.empty:
            print("None")
        else:
            print(missing.to_string())

    # Ensure historical observation groups contain no future targets.
    observation_groups = (
        "london_weather_historical",
        "london_aqi_historical",
        "london_uv_historical",
    )

    for group_name in observation_groups:
        target_columns = [
            column
            for column in groups[group_name].columns
            if column.startswith("target_")
            or column == "rain_event_t24"
        ]

        if target_columns:
            raise ValueError(
                f"{group_name} contains target columns: {target_columns}"
            )

    print("\n" + "=" * 75)
    print("VALIDATION PASSED")
    print("Six DataFrames prepared in memory.")
    print("No Hopsworks resources created.")
    print("No canonical files modified.")
    print("=" * 75)


def main() -> None:
    # Load and validate the existing canonical training datasets.
    sources = load_training_sources()

    # Prepare the six source-separated DataFrames.
    groups = prepare_feature_groups(sources)

    # Validate the groups and display their schemas.
    print_validation_report(groups)


if __name__ == "__main__":
    main()
