"""Validation and normalization for Open-Meteo hourly responses."""

import logging
from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd

from config.settings import DISPLAY_TIMEZONE


LOGGER = logging.getLogger(__name__)

VALUE_RANGES = {
    "precipitation": (0.0, None),
    "precipitation_probability": (0.0, 100.0),
    "relative_humidity_2m": (0.0, 100.0),
    "uv_index": (0.0, None),
    "wind_speed_10m": (0.0, None),
    "wind_direction_10m": (0.0, 360.0),
    "european_aqi": (0.0, None),
    "pm2_5": (0.0, None),
    "pm10": (0.0, None),
    "nitrogen_dioxide": (0.0, None),
    "ozone": (0.0, None),
    "sulphur_dioxide": (0.0, None),
}


def convert_hourly_response(
    payload: Mapping[str, object],
    expected_variables: Sequence[str],
    source_name: str,
) -> pd.DataFrame:
    """Convert one API response to validated UTC hourly records."""
    hourly = payload.get("hourly")
    if not isinstance(hourly, Mapping):
        raise ValueError(f"{source_name} response has no valid hourly object.")

    raw_times = hourly.get("time")
    if not isinstance(raw_times, list) or not raw_times:
        raise ValueError(f"{source_name} response has no hourly timestamps.")

    timestamps = pd.to_datetime(raw_times, utc=True, errors="raise")
    if timestamps.has_duplicates:
        raise ValueError(f"{source_name} response contains duplicate timestamps.")

    dataframe = pd.DataFrame({"valid_time_utc": timestamps})
    for variable in expected_variables:
        raw_values = hourly.get(variable)
        if raw_values is None:
            LOGGER.warning(
                "%s response is missing variable %s; values will remain missing.",
                source_name,
                variable,
            )
            dataframe[variable] = np.nan
            continue
        if not isinstance(raw_values, list) or len(raw_values) != len(timestamps):
            raise ValueError(
                f"{source_name} variable {variable} must be a list matching "
                "the timestamp count."
            )

        source_values = pd.Series(raw_values, dtype="object")
        numeric_values = pd.to_numeric(source_values, errors="coerce")
        invalid_values = source_values.notna() & numeric_values.isna()
        if invalid_values.any():
            invalid_index = int(invalid_values[invalid_values].index[0])
            raise ValueError(
                f"{source_name} variable {variable} has a non-numeric value "
                f"at position {invalid_index}."
            )
        lower_bound, upper_bound = VALUE_RANGES.get(variable, (None, None))
        if lower_bound is not None and numeric_values.lt(lower_bound).any():
            raise ValueError(
                f"{source_name} variable {variable} contains a value below "
                f"{lower_bound}."
            )
        if upper_bound is not None and numeric_values.gt(upper_bound).any():
            raise ValueError(
                f"{source_name} variable {variable} contains a value above "
                f"{upper_bound}."
            )
        dataframe[variable] = numeric_values

    return dataframe.sort_values("valid_time_utc").reset_index(drop=True)


def merge_weather_and_air_quality(
    weather_data: pd.DataFrame,
    air_quality_data: pd.DataFrame,
) -> pd.DataFrame:
    """Outer-join the two validated sources and add London-local timestamps."""
    for source_name, dataframe in (
        ("weather", weather_data),
        ("air quality", air_quality_data),
    ):
        if "valid_time_utc" not in dataframe.columns:
            raise ValueError(f"{source_name} data has no valid_time_utc column.")
        if dataframe["valid_time_utc"].duplicated().any():
            raise ValueError(f"{source_name} data contains duplicate timestamps.")

    overlapping_columns = (
        set(weather_data.columns) & set(air_quality_data.columns)
    ) - {"valid_time_utc"}
    if overlapping_columns:
        raise ValueError(
            "Weather and air-quality data contain duplicate fields: "
            + ", ".join(sorted(overlapping_columns))
        )

    merged = pd.merge(
        weather_data,
        air_quality_data,
        on="valid_time_utc",
        how="outer",
        validate="one_to_one",
    )
    merged = merged.sort_values("valid_time_utc").reset_index(drop=True)
    merged["valid_time_london"] = merged["valid_time_utc"].dt.tz_convert(
        DISPLAY_TIMEZONE
    )
    return merged
