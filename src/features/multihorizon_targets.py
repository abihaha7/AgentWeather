"""In-memory construction and validation of exact t+1 through t+24 labels."""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
import pandas as pd

from src.features.multihorizon_contract import (
    HORIZONS,
    HORIZON_TARGET_SPECS,
    HorizonTargetSpec,
    METRIC_SPECS,
)


WEATHER_METRICS = (
    "temperature",
    "precipitation",
    "rain_probability",
    "humidity",
    "wind_speed",
    "wind_direction",
)
REUSED_TARGET_METRICS = ("aqi", "uv")


class HorizonTargetCoverage(NamedTuple):
    present: int
    missing: int
    missing_with_source_available: int


class WeatherHorizonQA(NamedTuple):
    row_count: int
    first_utc: pd.Timestamp
    last_utc: pd.Timestamp
    target_coverage: dict[str, HorizonTargetCoverage]


def validate_hourly_utc_timeline(
    frame: pd.DataFrame,
    *,
    context: str = "source",
) -> pd.DatetimeIndex:
    """Require a unique, sorted, continuous timezone-aware UTC timeline."""
    if (
        not isinstance(frame, pd.DataFrame)
        or frame.empty
        or not frame.columns.is_unique
        or "timestamp_utc" not in frame.columns
    ):
        raise ValueError(
            f"{context} must be a nonempty DataFrame with unique columns "
            "including timestamp_utc"
        )

    timestamps: list[pd.Timestamp] = []
    for value in frame["timestamp_utc"]:
        try:
            timestamp = pd.Timestamp(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"{context} contains an invalid UTC timestamp") from exc
        if (
            pd.isna(timestamp)
            or timestamp.tzinfo is None
            or timestamp.utcoffset() != pd.Timedelta(0)
        ):
            raise ValueError(
                f"{context} timestamps must be timezone-aware UTC values"
            )
        timestamp = timestamp.tz_convert("UTC")
        if timestamp != timestamp.floor("h"):
            raise ValueError(f"{context} timestamps must align to UTC hours")
        timestamps.append(timestamp)

    times = pd.DatetimeIndex(timestamps, tz="UTC")
    if times.has_duplicates:
        raise ValueError(f"{context} timestamps contain duplicates")
    if not times.is_monotonic_increasing:
        raise ValueError(f"{context} timestamps are not sorted")
    if not times.equals(pd.date_range(times[0], periods=len(times), freq="h")):
        raise ValueError(f"{context} timestamps are not continuous hourly")
    return times


def _numeric_source(
    frame: pd.DataFrame,
    column: str,
    spec: HorizonTargetSpec,
) -> pd.Series:
    if column not in frame.columns:
        raise ValueError(f"Source column {column!r} is missing")
    values = frame[column]
    if values.map(lambda value: isinstance(value, (bool, np.bool_))).any():
        raise ValueError(f"{column} contains boolean values")
    try:
        numeric = pd.to_numeric(values, errors="raise").astype(float)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{column} contains non-numeric values") from exc
    present = numeric.notna()
    if (~np.isfinite(numeric[present])).any():
        raise ValueError(f"{column} contains non-finite values")
    if spec.minimum is not None and (numeric[present] < spec.minimum).any():
        raise ValueError(f"{column} contains values below {spec.minimum}")
    if (
        spec.task == "regression"
        and spec.maximum is not None
        and (numeric[present] > spec.maximum).any()
    ):
        raise ValueError(f"{column} contains values above {spec.maximum}")
    return numeric


def _expected_target(
    frame: pd.DataFrame,
    spec: HorizonTargetSpec,
) -> pd.Series:
    source = _numeric_source(frame, spec.source_column, spec)
    shifted = source.shift(-spec.lead)
    if spec.task == "classification":
        return shifted.ge(0.1).where(shifted.notna()).astype("Float64")
    return shifted


def _assert_exact_alignment(
    actual: pd.Series,
    expected: pd.Series,
    target_column: str,
) -> HorizonTargetCoverage:
    numeric = pd.to_numeric(actual, errors="raise").astype(float)
    actual_present = numeric.notna()
    expected_present = expected.notna()
    if (actual_present & ~expected_present).any():
        raise ValueError(
            f"{target_column} has a value without an available exact target"
        )
    if ((~actual_present) & expected_present).any():
        raise ValueError(
            f"{target_column} is missing a value available at its exact target time"
        )
    both = actual_present & expected_present
    if not np.isclose(
        numeric[both].to_numpy(),
        expected[both].to_numpy(dtype=float),
        rtol=0,
        atol=1e-10,
        equal_nan=True,
    ).all():
        raise ValueError(
            f"{target_column} does not match origin timestamp + lead"
        )
    return HorizonTargetCoverage(
        present=int(actual_present.sum()),
        missing=int((~actual_present).sum()),
        missing_with_source_available=int(
            ((~actual_present) & expected_present).sum()
        ),
    )


def build_weather_horizon_targets(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with exact weather and rain targets for every lead."""
    validate_hourly_utc_timeline(frame, context="weather source")
    result = frame.copy(deep=True)
    generated: dict[str, np.ndarray] = {}

    for metric in WEATHER_METRICS:
        definition = METRIC_SPECS[metric]
        for lead in HORIZONS:
            spec = HORIZON_TARGET_SPECS[definition.target_name(lead)]
            expected = _expected_target(frame, spec)
            target_column = spec.target_column
            if target_column in result.columns:
                _assert_exact_alignment(
                    result[target_column],
                    expected,
                    target_column,
                )
            else:
                generated[target_column] = expected.to_numpy()

    if generated:
        result = pd.concat(
            [result, pd.DataFrame(generated, index=result.index)],
            axis=1,
        )
    return result


def inspect_weather_horizon_targets(frame: pd.DataFrame) -> WeatherHorizonQA:
    """Validate all exact weather/rain targets without changing the frame."""
    times = validate_hourly_utc_timeline(frame, context="weather targets")
    coverage: dict[str, HorizonTargetCoverage] = {}

    for metric in WEATHER_METRICS:
        definition = METRIC_SPECS[metric]
        for lead in HORIZONS:
            spec = HORIZON_TARGET_SPECS[definition.target_name(lead)]
            if spec.target_column not in frame.columns:
                raise ValueError(
                    f"Weather horizon target is missing: {spec.target_column}"
                )
            coverage[spec.target_column] = _assert_exact_alignment(
                frame[spec.target_column],
                _expected_target(frame, spec),
                spec.target_column,
            )

    return WeatherHorizonQA(
        row_count=len(frame),
        first_utc=times[0],
        last_utc=times[-1],
        target_coverage=coverage,
    )


def inspect_reused_horizon_targets(
    frame: pd.DataFrame,
    metric: str,
) -> dict[str, HorizonTargetCoverage]:
    """Validate existing AQI or UV t+1 through t+24 targets."""
    if metric not in REUSED_TARGET_METRICS:
        raise ValueError(
            f"Metric must be one of {list(REUSED_TARGET_METRICS)}, got {metric!r}"
        )
    validate_hourly_utc_timeline(frame, context=f"{metric} targets")
    definition = METRIC_SPECS[metric]
    coverage: dict[str, HorizonTargetCoverage] = {}

    for lead in HORIZONS:
        spec = HORIZON_TARGET_SPECS[definition.target_name(lead)]
        if spec.target_column not in frame.columns:
            raise ValueError(
                f"{metric} horizon target is missing: {spec.target_column}"
            )
        coverage[spec.target_column] = _assert_exact_alignment(
            frame[spec.target_column],
            _expected_target(frame, spec),
            spec.target_column,
        )
    return coverage


def legacy_target_name(metric: str) -> str:
    """Return the unchanged exact-t+24 identifier for a metric."""
    return METRIC_SPECS[metric].target_name(24)
