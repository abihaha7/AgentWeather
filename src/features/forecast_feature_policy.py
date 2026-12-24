"""Fail-closed forecast-time features and model boundary."""

from __future__ import annotations

from collections.abc import Sequence
from types import MappingProxyType
from typing import Any

import numpy as np
import pandas as pd


_CALENDAR_FEATURES = (
    "hour", "day", "day_of_week", "month", "weekend",
    "hour_sin", "hour_cos", "day_of_week_sin", "day_of_week_cos",
    "month_sin", "month_cos",
)

# Separate policies permit future metric-specific review; none currently
# approves retrospective measurements or operational forecast vintages.
FEATURE_POLICIES = MappingProxyType({
    "weather": _CALENDAR_FEATURES,
    "aqi": _CALENDAR_FEATURES,
    "uv": _CALENDAR_FEATURES,
})


def validate_feature_names(metric: str, features: Sequence[str]) -> tuple[str, ...]:
    if metric not in FEATURE_POLICIES:
        raise ValueError(f"Unknown forecast metric: {metric!r}")
    if isinstance(features, (str, bytes)) or not features:
        raise ValueError("Provide a non-empty sequence of feature names")
    names = tuple(features)
    if any(not isinstance(name, str) for name in names):
        raise ValueError("Feature names must be strings")
    if len(set(names)) != len(names):
        raise ValueError("Duplicate feature names are not allowed")
    unapproved = [name for name in names if name not in FEATURE_POLICIES[metric]]
    if unapproved:
        raise ValueError(f"Unapproved {metric} features: {unapproved}")
    return names


def prepare_forecast_features(
    frame: pd.DataFrame, metric: str, features: Sequence[str]
) -> pd.DataFrame:
    """Derive approved calendar features from timezone-aware hourly origins."""
    names = validate_feature_names(metric, features)
    if not frame.columns.is_unique or "timestamp_utc" not in frame.columns:
        raise ValueError("Input must have unique columns including timestamp_utc")
    origins = []
    for value in frame["timestamp_utc"]:
        try:
            timestamp = pd.Timestamp(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"Invalid forecast origin: {value!r}") from exc
        if pd.isna(timestamp) or timestamp.tzinfo is None:
            raise ValueError("Forecast origins must be non-missing and timezone-aware")
        timestamp = timestamp.tz_convert("UTC")
        if timestamp != timestamp.floor("h"):
            raise ValueError("Forecast origins must be aligned to UTC hours")
        origins.append(timestamp)
    times = pd.DatetimeIndex(origins, tz="UTC")
    calendar = pd.DataFrame(index=frame.index)
    calendar["hour"] = times.hour
    calendar["day"] = times.day
    calendar["day_of_week"] = times.day_of_week
    calendar["month"] = times.month
    calendar["weekend"] = (times.day_of_week >= 5).astype("int8")
    for name, period in (("hour", 24), ("day_of_week", 7), ("month", 12)):
        angle = 2 * np.pi * calendar[name] / period
        calendar[f"{name}_sin"] = np.sin(angle)
        calendar[f"{name}_cos"] = np.cos(angle)
    return calendar.loc[:, list(names)]


class GuardedForecastModel:
    """Model boundary: pass only UTC origins and the configured calendar features."""

    def __init__(self, estimator: Any, metric: str, features: Sequence[str]) -> None:
        self._estimator = estimator
        self._metric = metric
        self._features = validate_feature_names(metric, features)

    def _checked_features(self, frame: pd.DataFrame) -> pd.DataFrame:
        if not frame.columns.is_unique:
            raise ValueError("Duplicate input columns are not allowed")
        expected = {"timestamp_utc", *self._features}
        actual = set(frame.columns)
        if actual != expected:
            raise ValueError(
                f"Model input columns do not match policy: "
                f"unexpected={sorted(actual - expected)}, missing={sorted(expected - actual)}"
            )
        derived = prepare_forecast_features(frame, self._metric, self._features)
        for name in self._features:
            values = pd.to_numeric(frame[name], errors="raise").to_numpy(dtype=float)
            if not np.allclose(values, derived[name].to_numpy(dtype=float), rtol=0, atol=1e-12):
                raise ValueError(f"Feature {name!r} does not match the forecast origin")
        return derived

    def fit(self, frame: pd.DataFrame, target: Any) -> GuardedForecastModel:
        checked = self._checked_features(frame)
        self._estimator.fit(
            frame if isinstance(self._estimator, GuardedForecastModel) else checked,
            target,
        )
        return self

    def predict(self, frame: pd.DataFrame) -> Any:
        checked = self._checked_features(frame)
        return self._estimator.predict(
            frame if isinstance(self._estimator, GuardedForecastModel) else checked
        )

    def predict_proba(self, frame: pd.DataFrame) -> Any:
        checked = self._checked_features(frame)
        return self._estimator.predict_proba(
            frame if isinstance(self._estimator, GuardedForecastModel) else checked
        )
