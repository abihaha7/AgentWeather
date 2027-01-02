"""Offline ERA5 target QA and chronological calendar-only split planning."""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np
import pandas as pd

from src.features.calendar_pipeline import prepare_calendar_pipeline
from src.features.forecast_feature_policy import prepare_forecast_features
from src.features.aqi_candidate import AQI_TARGETS, POLLUTANTS, pollutant_quality, validate_aqi_timeline
from src.features.training_split_policy import FIXED_2023_2024_V1


_EXACT_TARGETS = {
    "target_temperature_t24_c": ("era5_temperature_2m_c", -273.15, None),
    "target_precipitation_t24_mm": ("era5_precipitation_mm", 0.0, None),
    "target_humidity_t24_pct": ("era5_relative_humidity_2m_pct", 0.0, 100.0),
    "target_wind_speed_t24_kmh": ("era5_wind_speed_10m_kmh", 0.0, None),
    "target_wind_direction_t24_deg": ("era5_wind_direction_10m_deg", 0.0, 360.0),
}
_ACCUMULATED = "target_precipitation_accumulated_t1_to_t24_mm"
_ANY_WET = "target_rain_any_hour_t1_to_t24"
_TARGETS = (*_EXACT_TARGETS, _ACCUMULATED, _ANY_WET)
_TRAIN_START = FIXED_2023_2024_V1.training_start_utc
_VALIDATION_START = FIXED_2023_2024_V1.validation_start_utc
_RESERVED_START = FIXED_2023_2024_V1.target_end_utc
_RESERVED_END = FIXED_2023_2024_V1.reserved_end_utc
_EMBARGO = pd.Timedelta(hours=FIXED_2023_2024_V1.embargo_hours)


class TargetCoverage(NamedTuple):
    present: int
    missing: int
    missing_with_source_available: int


class HistoricalQA(NamedTuple):
    row_count: int
    first_utc: pd.Timestamp
    last_utc: pd.Timestamp
    source_missing: dict[str, int]
    target_coverage: dict[str, TargetCoverage]
    forecast_only_rows: int


class HistoricalSplitPlan(NamedTuple):
    target_column: str
    qa: HistoricalQA
    train_inputs: pd.DataFrame
    validation_inputs: pd.DataFrame
    embargoed_rows: int
    reserved_rows: int


class T24SplitMasks(NamedTuple):
    eligible: np.ndarray
    training_period: np.ndarray
    validation_period: np.ndarray
    training: np.ndarray
    validation: np.ndarray
    training_embargo: np.ndarray
    targets_entering_2025: np.ndarray


class AQIHistoricalQA(NamedTuple):
    row_count: int
    eligible: int
    invalid_inputs: dict[str, int]
    target_coverage: dict[str, TargetCoverage]
    complete_windows: int


class AQISplitPlan(NamedTuple):
    target_columns: tuple[str, ...]
    qa: AQIHistoricalQA
    train_inputs: pd.DataFrame
    validation_inputs: pd.DataFrame
    embargoed_rows: int


def inspect_multihorizon_weather_targets(frame: pd.DataFrame):
    """Validate in-memory exact t+1 through t+24 weather and rain labels."""
    from src.features.multihorizon_targets import inspect_weather_horizon_targets

    return inspect_weather_horizon_targets(frame)


def _numeric(frame: pd.DataFrame, column: str, lower: float, upper: float | None) -> pd.Series:
    values = frame[column]
    if values.map(lambda value: isinstance(value, (bool, np.bool_))).any():
        raise ValueError(f"{column} contains boolean values")
    try:
        numeric = pd.to_numeric(values, errors="raise").astype(float)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{column} contains non-numeric values") from exc
    if (values.notna() & numeric.isna()).any():
        raise ValueError(f"{column} contains non-numeric values")
    present = numeric.notna()
    if (
        (~np.isfinite(numeric[present])).any()
        or (numeric[present] < lower).any()
        or (upper is not None and (numeric[present] > upper).any())
    ):
        raise ValueError(f"{column} contains invalid values")
    return numeric


def _check_target(actual: pd.Series, expected: pd.Series, column: str) -> TargetCoverage:
    actual_present = actual.notna()
    expected_present = expected.notna()
    if (actual_present & ~expected_present).any():
        raise ValueError(f"{column} has values without a complete source target")
    both = actual_present & expected_present
    if not np.isclose(
        actual[both].to_numpy(), expected[both].to_numpy(), rtol=0, atol=1e-10
    ).all():
        raise ValueError(f"{column} does not match its target time or window")
    return TargetCoverage(
        present=int(actual_present.sum()),
        missing=int((~actual_present).sum()),
        missing_with_source_available=int((~actual_present & expected_present).sum()),
    )


def build_t24_split_masks(
    times: pd.DatetimeIndex,
    target_present: Sequence[bool],
) -> T24SplitMasks:
    """Build the shared single-lead t+24 masks for 2023 training and 2024 validation."""
    present = np.asarray(target_present, dtype=bool)
    if len(times) != len(present):
        raise ValueError("Timestamps and target availability must have equal lengths")
    target_in_scope = (times + pd.Timedelta(hours=24)) < _RESERVED_START
    training_period = (times >= _TRAIN_START) & (times < _VALIDATION_START - _EMBARGO)
    validation_period = (times >= _VALIDATION_START) & (times < _RESERVED_START - _EMBARGO)
    training_embargo = (
        (times >= _VALIDATION_START - _EMBARGO) & (times < _VALIDATION_START)
    )
    historical = (times >= _TRAIN_START) & (times < _RESERVED_START)
    return T24SplitMasks(
        eligible=np.asarray(target_in_scope & present),
        training_period=np.asarray(training_period),
        validation_period=np.asarray(validation_period),
        training=np.asarray(training_period & target_in_scope & present),
        validation=np.asarray(validation_period & target_in_scope & present),
        training_embargo=np.asarray(training_embargo),
        targets_entering_2025=np.asarray(historical & ~target_in_scope),
    )


def inspect_era5_targets(frame: pd.DataFrame) -> HistoricalQA:
    """Validate existing labels without generating, filling, or saving any targets."""
    required = {"timestamp_utc", *_TARGETS, *(item[0] for item in _EXACT_TARGETS.values())}
    if not frame.columns.is_unique or not required.issubset(frame.columns):
        raise ValueError(f"Input must have unique columns and all required ERA5 fields: {sorted(required)}")
    if frame.empty:
        raise ValueError("Historical input must not be empty")
    data = frame.reset_index(drop=True)
    try:
        last = pd.Timestamp(data["timestamp_utc"].iloc[-1])
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Invalid final historical timestamp") from exc
    prepare_calendar_pipeline(
        data[["timestamp_utc"]], origin_utc=last, data_kind="observation",
        timestamp_column="timestamp_utc", metric="weather", features=("hour",),
    )
    times = pd.DatetimeIndex([pd.Timestamp(value).tz_convert("UTC") for value in data["timestamp_utc"]])
    if times.has_duplicates:
        raise ValueError("Historical timestamps contain duplicates")
    if not times.is_monotonic_increasing:
        raise ValueError("Historical timestamps must be ordered and continuous hourly")
    if len(times) > 1 and not (
        times[1:] - times[:-1] == pd.Timedelta(hours=1)
    ).all():
        raise ValueError("Historical timestamps must be ordered and continuous hourly")
    if times[0] < _TRAIN_START or times[-1] >= _RESERVED_END:
        raise ValueError("Historical timestamps must be within 2023 through 2025")

    sources: dict[str, pd.Series] = {}
    coverage: dict[str, TargetCoverage] = {}
    for target, (source, lower, upper) in _EXACT_TARGETS.items():
        if source not in sources:
            sources[source] = _numeric(data, source, lower, upper)
        actual = _numeric(data, target, lower, upper)
        coverage[target] = _check_target(actual, sources[source].shift(-24), target)

    precipitation = sources["era5_precipitation_mm"]
    future = precipitation.shift(-1).iloc[::-1]
    expected_total = future.rolling(24, min_periods=24).sum().iloc[::-1]
    expected_wet = (
        future.ge(0.1).where(future.notna()).astype(float)
        .rolling(24, min_periods=24).max().iloc[::-1]
    )
    coverage[_ACCUMULATED] = _check_target(
        _numeric(data, _ACCUMULATED, 0.0, None), expected_total, _ACCUMULATED
    )
    any_wet = _numeric(data, _ANY_WET, 0.0, 1.0)
    if not any_wet.dropna().isin((0.0, 1.0)).all():
        raise ValueError(f"{_ANY_WET} must contain binary values")
    coverage[_ANY_WET] = _check_target(any_wet, expected_wet, _ANY_WET)

    return HistoricalQA(
        row_count=len(data), first_utc=times[0], last_utc=times[-1],
        source_missing={name: int(values.isna().sum()) for name, values in sources.items()},
        target_coverage=coverage, forecast_only_rows=min(24, len(data)),
    )


def plan_era5_split(
    frame: pd.DataFrame, target_column: str, features: Sequence[str],
) -> HistoricalSplitPlan:
    """Plan calendar-only inputs; this does not authorize or perform training."""
    if target_column not in _TARGETS:
        raise ValueError("Only existing approved ERA5 target definitions can be planned")
    qa = inspect_era5_targets(frame)
    data = frame.reset_index(drop=True)
    times = pd.DatetimeIndex([pd.Timestamp(value).tz_convert("UTC") for value in data["timestamp_utc"]])
    target_present = data[target_column].notna().to_numpy()
    split_masks = build_t24_split_masks(times, target_present)
    embargo = (
        ((times >= _VALIDATION_START - _EMBARGO) & (times < _VALIDATION_START))
        | ((times >= _RESERVED_START - _EMBARGO) & (times < _RESERVED_START))
    )
    if not split_masks.training.any() or not split_masks.validation.any():
        raise ValueError("The chosen target must have eligible training and validation rows")

    def calendar_inputs(mask: np.ndarray) -> pd.DataFrame:
        origins = pd.DataFrame({"timestamp_utc": times[mask]})
        return pd.concat(
            [origins, prepare_forecast_features(origins, "weather", features)], axis=1
        )

    return HistoricalSplitPlan(
        target_column=target_column, qa=qa,
        train_inputs=calendar_inputs(split_masks.training),
        validation_inputs=calendar_inputs(split_masks.validation),
        embargoed_rows=int(embargo.sum()), reserved_rows=int((times >= _RESERVED_START).sum()),
    )


def inspect_aqi_targets(frame: pd.DataFrame) -> AQIHistoricalQA:
    """Validate strict eligibility and exact timestamp-aligned AQI labels."""
    data = frame.reset_index(drop=True)
    validate_aqi_timeline(data)
    required = {
        *AQI_TARGETS, "epa_aqi_estimate", "epa_aqi_strict_eligible",
        "epa_aqi_estimate_valid_input_count", "epa_aqi_available_subindices",
        *(subindex for _, subindex in POLLUTANTS.values()),
    }
    if not required.issubset(data.columns):
        raise ValueError(f"Missing AQI fields: {sorted(required.difference(data.columns))}")
    cleaned, invalid = pollutant_quality(data)
    subindices = pd.DataFrame({
        column: _numeric(data, column, 0.0, None)
        for _, column in POLLUTANTS.values()
    })
    for column in subindices:
        if (subindices[column].dropna() % 1 != 0).any():
            raise ValueError(f"{column} must contain integer subindices")
    expected = cleaned.notna().all(axis=1) & subindices.notna().all(axis=1)
    flags = data["epa_aqi_strict_eligible"]
    if not flags.map(lambda value: isinstance(value, (bool, np.bool_))).all():
        raise ValueError("AQI eligibility must contain boolean values")
    if not flags.eq(expected).all():
        raise ValueError("AQI strict eligibility does not match the five inputs and subindices")
    for column, counts in (
        ("epa_aqi_estimate_valid_input_count", cleaned.notna().sum(axis=1)),
        ("epa_aqi_available_subindices", subindices.notna().sum(axis=1)),
    ):
        if not _numeric(data, column, 0.0, 5.0).eq(counts).all():
            raise ValueError(f"{column} does not match source availability")
    estimates = _numeric(data, "epa_aqi_estimate", 0.0, None)
    expected_estimates = subindices.max(axis=1).where(expected)
    estimate_coverage = _check_target(estimates, expected_estimates, "epa_aqi_estimate")
    if estimate_coverage.missing_with_source_available:
        raise ValueError("AQI estimate is missing for an eligible timestamp")
    coverage = {}
    for lead, column in enumerate(AQI_TARGETS, 1):
        actual = _numeric(data, column, 0.0, None)
        coverage[column] = _check_target(actual, estimates.shift(-lead), column)
        if coverage[column].missing_with_source_available:
            raise ValueError(f"{column} is missing for an eligible target time")
    return AQIHistoricalQA(
        row_count=len(data), eligible=int(expected.sum()),
        invalid_inputs={column: int(invalid[column].sum()) for column in invalid},
        target_coverage=coverage,
        complete_windows=int(data[list(AQI_TARGETS)].notna().all(axis=1).sum()),
    )


def plan_aqi_split(
    frame: pd.DataFrame, target_columns: Sequence[str], features: Sequence[str],
) -> AQISplitPlan:
    """Plan calendar-only 2023/2024 inputs for one or more AQI leads."""
    if isinstance(target_columns, (str, bytes)) or not target_columns:
        raise ValueError("Provide one or more AQI target columns")
    targets = tuple(target_columns)
    if len(set(targets)) != len(targets) or any(target not in AQI_TARGETS for target in targets):
        raise ValueError("AQI targets must be unique approved lead columns")
    qa = inspect_aqi_targets(frame)
    data = frame.reset_index(drop=True)
    times = validate_aqi_timeline(data)
    present = data[list(targets)].notna().all(axis=1).to_numpy()
    train = (times >= _TRAIN_START) & (times < _VALIDATION_START - _EMBARGO) & present
    validation = (times >= _VALIDATION_START) & (times < _RESERVED_START) & present
    embargo = (times >= _VALIDATION_START - _EMBARGO) & (times < _VALIDATION_START)
    if not train.any() or not validation.any():
        raise ValueError("The chosen AQI targets need eligible training and validation rows")

    def calendar_inputs(mask: np.ndarray) -> pd.DataFrame:
        origins = pd.DataFrame({"timestamp_utc": times[mask]})
        return pd.concat([origins, prepare_forecast_features(origins, "aqi", features)], axis=1)

    return AQISplitPlan(targets, qa, calendar_inputs(train), calendar_inputs(validation), int(embargo.sum()))
