"""Exact-lead contracts for AgentWeather's next-24-hour forecasts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from types import MappingProxyType
from typing import Literal

import pandas as pd

from src.features.forecast_feature_policy import FEATURE_POLICIES


HORIZONS = tuple(range(1, 25))


def validate_forecast_origin(value: object) -> pd.Timestamp:
    """Require a timezone-aware, UTC-aligned forecast origin."""
    if not isinstance(value, (str, datetime)):
        raise ValueError("Forecast origin must be a valid UTC timestamp")
    try:
        origin = pd.Timestamp(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Forecast origin must be a valid UTC timestamp") from exc
    if pd.isna(origin) or origin.tzinfo is None or origin.utcoffset() != pd.Timedelta(0):
        raise ValueError("Forecast origin must be timezone-aware UTC")
    origin = origin.tz_convert("UTC")
    if origin != origin.floor("h"):
        raise ValueError("Forecast origin must align to a UTC hour")
    return origin


@dataclass(frozen=True)
class ForecastTimeline:
    """Timeline with caller-supplied issuance evidence, if it exists.

    The caller must supply the actual publication timestamp; this value object
    validates ordering, not the authenticity of external evidence.
    """

    forecast_origin_utc: pd.Timestamp
    issued_at_utc: pd.Timestamp | None = None

    def __post_init__(self) -> None:
        origin = validate_forecast_origin(self.forecast_origin_utc)
        object.__setattr__(self, "forecast_origin_utc", origin)
        if self.issued_at_utc is None:
            return
        if not isinstance(self.issued_at_utc, (str, datetime)):
            raise ValueError("Issuance must be a timezone-aware timestamp")
        try:
            issued = pd.Timestamp(self.issued_at_utc)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Issuance must be a timezone-aware timestamp") from exc
        if pd.isna(issued) or issued.tzinfo is None:
            raise ValueError("Issuance must be a timezone-aware timestamp")
        issued = issued.tz_convert("UTC")
        if issued < origin:
            raise ValueError("Issuance cannot precede the forecast origin")
        if issued >= origin + pd.Timedelta(hours=1):
            raise ValueError("Forecast issuance is late for its origin")
        object.__setattr__(self, "issued_at_utc", issued)

    @property
    def status(self) -> Literal["issued", "retrospective"]:
        return "issued" if self.issued_at_utc is not None else "retrospective"

    @property
    def valid_times_utc(self) -> tuple[pd.Timestamp, ...]:
        return tuple(self.forecast_origin_utc + pd.Timedelta(hours=h) for h in HORIZONS)

    @property
    def baseline_times_utc(self) -> tuple[pd.Timestamp, ...]:
        return tuple(time - pd.Timedelta(hours=24) for time in self.valid_times_utc)


@dataclass(frozen=True)
class MetricSpec:
    """One forecast metric and its preserved target conventions."""

    name: str
    source_dataset: Literal["weather", "aqi", "uv"]
    source_column: str
    target_prefix: str
    target_suffix: str
    unit: str
    task: Literal["regression", "classification"]
    feature_policy: Literal["weather", "aqi", "uv"]
    circular: bool = False
    minimum: float | None = None
    maximum: float | None = None

    def target_name(self, lead: int) -> str:
        if lead not in HORIZONS:
            raise ValueError(f"Lead must be between 1 and 24, got {lead}")
        return f"{self.target_prefix}_t{lead:02d}{self.target_suffix}"


@dataclass(frozen=True)
class HorizonTargetSpec:
    """Exact source-to-label contract for one metric and forecast lead."""

    metric: str
    lead: int
    source_dataset: Literal["weather", "aqi", "uv"]
    source_column: str
    target_column: str
    unit: str
    task: Literal["regression", "classification"]
    feature_policy: Literal["weather", "aqi", "uv"]
    circular: bool = False
    minimum: float | None = None
    maximum: float | None = None

    @property
    def input_features(self) -> tuple[str, ...]:
        """Return the approved operational input features."""
        return tuple(FEATURE_POLICIES[self.feature_policy])


METRIC_SPECS = MappingProxyType({
    "aqi": MetricSpec(
        "aqi",
        "aqi",
        "epa_aqi_estimate",
        "target_aqi_estimate",
        "",
        "US AQI index",
        "regression",
        "aqi",
        minimum=0.0,
        maximum=500.0,
    ),
    "temperature": MetricSpec(
        "temperature",
        "weather",
        "era5_temperature_2m_c",
        "target_temperature",
        "_c",
        "degC",
        "regression",
        "weather",
        minimum=-273.15,
    ),
    "precipitation": MetricSpec(
        "precipitation",
        "weather",
        "era5_precipitation_mm",
        "target_precipitation",
        "_mm",
        "mm",
        "regression",
        "weather",
        minimum=0.0,
    ),
    "rain_probability": MetricSpec(
        "rain_probability",
        "weather",
        "era5_precipitation_mm",
        "rain_event",
        "",
        "probability",
        "classification",
        "weather",
        minimum=0.0,
        maximum=1.0,
    ),
    "humidity": MetricSpec(
        "humidity",
        "weather",
        "era5_relative_humidity_2m_pct",
        "target_humidity",
        "_pct",
        "%",
        "regression",
        "weather",
        minimum=0.0,
        maximum=100.0,
    ),
    "uv": MetricSpec(
        "uv",
        "uv",
        "nasa_power_uv_index",
        "target_uv_index",
        "",
        "UV Index",
        "regression",
        "uv",
        minimum=0.0,
    ),
    "wind_speed": MetricSpec(
        "wind_speed",
        "weather",
        "era5_wind_speed_10m_kmh",
        "target_wind_speed",
        "_kmh",
        "km/h",
        "regression",
        "weather",
        minimum=0.0,
    ),
    "wind_direction": MetricSpec(
        "wind_direction",
        "weather",
        "era5_wind_direction_10m_deg",
        "target_wind_direction",
        "_deg",
        "degrees clockwise from north",
        "regression",
        "weather",
        circular=True,
        minimum=0.0,
        maximum=360.0,
    ),
})


def _build_target_specs() -> dict[str, HorizonTargetSpec]:
    specs: dict[str, HorizonTargetSpec] = {}
    for metric in METRIC_SPECS.values():
        for lead in HORIZONS:
            target_column = metric.target_name(lead)
            specs[target_column] = HorizonTargetSpec(
                metric=metric.name,
                lead=lead,
                source_dataset=metric.source_dataset,
                source_column=metric.source_column,
                target_column=target_column,
                unit=metric.unit,
                task=metric.task,
                feature_policy=metric.feature_policy,
                circular=metric.circular,
                minimum=metric.minimum,
                maximum=metric.maximum,
            )
    return specs


HORIZON_TARGET_SPECS = MappingProxyType(_build_target_specs())


def target_spec(metric: str, lead: int) -> HorizonTargetSpec:
    """Return the exact-lead contract for one metric."""
    if metric not in METRIC_SPECS:
        raise ValueError(f"Unknown forecast metric: {metric!r}")
    return HORIZON_TARGET_SPECS[METRIC_SPECS[metric].target_name(lead)]


def metric_target_specs(metric: str) -> tuple[HorizonTargetSpec, ...]:
    """Return all 24 exact-lead contracts for one metric."""
    if metric not in METRIC_SPECS:
        raise ValueError(f"Unknown forecast metric: {metric!r}")
    return tuple(target_spec(metric, lead) for lead in HORIZONS)


def available_horizon_targets() -> tuple[str, ...]:
    """Return all 192 exact-lead target identifiers."""
    return tuple(HORIZON_TARGET_SPECS)
