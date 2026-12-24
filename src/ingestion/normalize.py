"""Validation and normalization for Open-Meteo hourly responses."""

import logging
import math
import re
from collections.abc import Mapping, Sequence
from numbers import Real

import numpy as np
import pandas as pd

from config.settings import DISPLAY_TIMEZONE


LOGGER = logging.getLogger(__name__)

VALUE_RANGES = {
    "temperature_2m": (-273.15, None),
    "precipitation": (0.0, None),
    "precipitation_probability": (0.0, 100.0),
    "relative_humidity_2m": (0.0, 100.0),
    "uv_index": (0.0, None),
    "wind_speed_10m": (0.0, None),
    "wind_direction_10m": (0.0, 360.0),
    "european_aqi": (0.0, None),
    "us_aqi": (0.0, None),
    "pm2_5": (0.0, None),
    "pm10": (0.0, None),
    "nitrogen_dioxide": (0.0, None),
    "ozone": (0.0, None),
    "sulphur_dioxide": (0.0, None),
    "carbon_monoxide": (0.0, None),
    "carbon_dioxide": (0.0, None),
    "ammonia": (0.0, None),
    "methane": (0.0, None),
    "dust": (0.0, None),
}

UNIT_SPECS = {
    "temperature_2m": "°C", "precipitation": "mm",
    "precipitation_probability": "%", "relative_humidity_2m": "%",
    "uv_index": "", "wind_speed_10m": "km/h", "wind_direction_10m": "°",
    "european_aqi": "EAQI", "us_aqi": "USAQI",
    "pm2_5": "μg/m³", "pm10": "μg/m³",
    "nitrogen_dioxide": "μg/m³", "ozone": "μg/m³", "sulphur_dioxide": "μg/m³",
    "carbon_monoxide": "μg/m³", "carbon_dioxide": "ppm", "ammonia": "μg/m³",
    "methane": "μg/m³", "dust": "μg/m³",
}
NORMALIZED_UNITS = {**UNIT_SPECS, "uv_index": "index"}
PRECEDING_HOUR = frozenset(("precipitation", "precipitation_probability", "uv_index"))
_HOURLY_TIME = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,9})?)?(?:Z|\+00:00)?"
)


def validate_physical_value(variable: str, value: object) -> None:
    """Validate a non-missing value against the known variable's physical bounds."""
    if variable not in VALUE_RANGES:
        raise ValueError(f"Unknown variable {variable!r}")
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real):
        raise ValueError(f"{variable} must be a numeric value")
    if not math.isfinite(value):
        raise ValueError(f"{variable} contains non-finite values")
    lower_bound, upper_bound = VALUE_RANGES[variable]
    if lower_bound is not None and value < lower_bound:
        raise ValueError(f"{variable} contains a value below {lower_bound}")
    if upper_bound is not None and value > upper_bound:
        raise ValueError(f"{variable} contains a value above {upper_bound}")


def _hourly_timestamps(raw_times: list[object], source_name: str) -> pd.DatetimeIndex:
    timestamps = []
    for raw in raw_times:
        if not isinstance(raw, str) or not _HOURLY_TIME.fullmatch(raw):
            raise ValueError(f"{source_name} has an invalid UTC hourly timestamp: {raw!r}")
        try:
            timestamp = pd.Timestamp(raw)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"{source_name} has an invalid hourly timestamp: {raw!r}") from exc
        if pd.isna(timestamp):
            raise ValueError(f"{source_name} has a missing hourly timestamp")
        timestamp = timestamp.tz_localize("UTC") if timestamp.tzinfo is None else timestamp.tz_convert("UTC")
        if timestamp != timestamp.floor("h"):
            raise ValueError(f"{source_name} has a non-hourly timestamp: {raw!r}")
        timestamps.append(timestamp)
    return pd.DatetimeIndex(timestamps)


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

    timestamps = _hourly_timestamps(raw_times, source_name)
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

        if variable in ("us_aqi", "uv_index") and any(
            isinstance(value, Real) and not math.isfinite(value)
            for value in raw_values
        ):
            raise ValueError(f"{source_name} variable {variable} contains non-finite values")

        source_values = pd.Series(raw_values, dtype="object")
        if source_values.map(lambda value: isinstance(value, (bool, np.bool_))).any():
            raise ValueError(f"{source_name} variable {variable} has a boolean value.")
        numeric_values = pd.to_numeric(source_values, errors="coerce")
        invalid_values = source_values.notna() & numeric_values.isna()
        if invalid_values.any():
            invalid_index = int(invalid_values[invalid_values].index[0])
            raise ValueError(
                f"{source_name} variable {variable} has a non-numeric value "
                f"at position {invalid_index}."
            )
        for value in numeric_values.dropna():
            try:
                validate_physical_value(variable, value)
            except ValueError as exc:
                raise ValueError(f"{source_name} variable {exc}") from exc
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
