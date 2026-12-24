"""Calendar-only model inputs with separately preserved source records."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Literal, NamedTuple

import pandas as pd

from src.features.forecast_feature_policy import prepare_forecast_features


class CalendarFeatureBatch(NamedTuple):
    records: pd.DataFrame
    model_input: pd.DataFrame
    data_kind: Literal["observation", "forecast"]


def _utc_hour(value: object, field: str) -> pd.Timestamp:
    if not isinstance(value, (str, datetime)):
        raise ValueError(f"{field} must be a timezone-aware UTC timestamp")
    try:
        timestamp = pd.Timestamp(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"Invalid {field}: {value!r}") from exc
    if pd.isna(timestamp) or timestamp.tzinfo is None:
        raise ValueError(f"{field} must be a timezone-aware UTC timestamp")
    zone = getattr(timestamp.tzinfo, "key", None) or getattr(timestamp.tzinfo, "zone", None)
    if (
        timestamp.utcoffset() != timedelta(0)
        or timestamp.tzname() != "UTC"
        or (zone is not None and zone not in ("UTC", "Etc/UTC"))
    ):
        raise ValueError(f"{field} must be a timezone-aware UTC timestamp")
    timestamp = timestamp.tz_convert("UTC")
    if timestamp != timestamp.floor("h"):
        raise ValueError(f"{field} must be aligned to a UTC hour")
    return timestamp


def prepare_calendar_pipeline(
    frame: pd.DataFrame,
    *,
    origin_utc: datetime,
    data_kind: Literal["observation", "forecast"],
    timestamp_column: str,
    metric: str,
    features: Sequence[str],
) -> CalendarFeatureBatch:
    """Validate a source batch and construct one calendar-only origin input.

    Time bounds do not establish source approval or availability at the origin.
    The unchanged records are context, not model inputs.
    """
    origin = _utc_hour(origin_utc, "forecast origin")
    if data_kind not in ("observation", "forecast"):
        raise ValueError("data_kind must be observation or forecast")
    if not frame.columns.is_unique or timestamp_column not in frame.columns:
        raise ValueError("Input must have unique columns including the timestamp column")

    for column in ("data_kind", "weather_data_kind", "air_quality_data_kind"):
        if column in frame.columns and not frame[column].dropna().eq(data_kind).all():
            raise ValueError(f"{column} conflicts with the declared data_kind")

    for value in frame[timestamp_column]:
        timestamp = _utc_hour(value, timestamp_column)
        if data_kind == "observation":
            if timestamp > origin:
                raise ValueError("Observation timestamp is after the forecast origin")
        elif not origin + pd.Timedelta(hours=1) <= timestamp <= origin + pd.Timedelta(hours=24):
            raise ValueError("Forecast timestamp must be between t+1 and t+24")

    origin_frame = pd.DataFrame({"timestamp_utc": [origin]})
    calendar = prepare_forecast_features(origin_frame, metric, features)
    model_input = pd.concat([origin_frame, calendar], axis=1)
    return CalendarFeatureBatch(frame.copy(), model_input, data_kind)
