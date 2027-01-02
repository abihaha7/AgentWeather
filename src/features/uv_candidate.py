"""Versioned NASA POWER UV target construction and offline split QA."""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np
import pandas as pd
from src.features.training_split_policy import FIXED_2023_2024_V1

from src.features.forecast_feature_policy import prepare_forecast_features


UV_METHOD_VERSION = "nasa-power-syn1deg-hourly-uv-index-v1"
UV_SOURCE_COLUMN = "nasa_power_uv_index"
UV_TARGETS = tuple(f"target_uv_index_t{lead:02d}" for lead in range(1, 25))
_PERIOD_START = FIXED_2023_2024_V1.training_start_utc
_PERIOD_END = FIXED_2023_2024_V1.target_end_utc
_TRAIN_END = FIXED_2023_2024_V1.embargo_start_utc
_VALIDATION_START = FIXED_2023_2024_V1.validation_start_utc
_VALIDATION_END = FIXED_2023_2024_V1.target_end_utc
_EXPECTED_MISSING = {
    pd.Timestamp("2023-12-12T13:00:00Z"),
    pd.Timestamp("2024-12-01T12:00:00Z"),
}
_EXPECTED_SOURCE = {
    "provider": "NASA POWER",
    "parameter": "ALLSKY_SFC_UV_INDEX",
    "source": "CERES SYN1DEG",
    "spatial_resolution": "1 degree latitude x 1 degree longitude",
    "units": "UV Index (dimensionless; erythemal W/m2 x 40)",
    "source_timestamp": "UTC start of hourly averaging interval",
    "timestamp_utc": "end of hourly averaging interval, source timestamp plus one hour",
    "classification": "satellite/model-derived gridded estimate, not station observation",
}


class UVTargetCoverage(NamedTuple):
    present: int
    missing: int


class UVHistoricalQA(NamedTuple):
    row_count: int
    valid_source_values: int
    missing_source_values: int
    target_coverage: dict[str, UVTargetCoverage]
    complete_windows: int


class UVSplitPlan(NamedTuple):
    qa: UVHistoricalQA
    train_inputs: pd.DataFrame
    validation_inputs: pd.DataFrame
    train_windows: int
    validation_windows: int
    embargoed_rows: int


def _validate_values(values: pd.Series, column: str) -> pd.Series:
    if values.map(lambda value: isinstance(value, (bool, np.bool_))).any():
        raise ValueError(f"{column} contains boolean values")
    try:
        numeric = pd.to_numeric(values, errors="raise").astype(float)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{column} contains non-numeric values") from exc
    present = numeric.notna()
    if (
        (~np.isfinite(numeric[present])).any()
        or (numeric[present] < 0).any()
    ):
        raise ValueError(f"{column} contains invalid values")
    return numeric


def _utc_times(values: pd.Series) -> pd.DatetimeIndex:
    timestamps = []
    for value in values:
        try:
            timestamp = pd.Timestamp(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("UV timestamps must be valid UTC timestamps") from exc
        if pd.isna(timestamp) or timestamp.tzinfo is None or timestamp.utcoffset() != pd.Timedelta(0):
            raise ValueError("UV timestamps must be timezone-aware UTC timestamps")
        timestamp = timestamp.tz_convert("UTC")
        if timestamp != timestamp.floor("h"):
            raise ValueError("UV timestamps must be aligned to UTC hours")
        timestamps.append(timestamp)
    return pd.DatetimeIndex(timestamps, tz="UTC")


def validate_snapshot_metadata(metadata: dict[str, object]) -> None:
    for key, expected in _EXPECTED_SOURCE.items():
        if metadata.get(key) != expected:
            raise ValueError(f"Unexpected NASA POWER metadata field {key}: {metadata.get(key)!r}")
    if metadata.get("availability") != "retrospective target/reference only; not a contemporaneous feature":
        raise ValueError("NASA POWER UV must remain retrospective target data")


def validate_uv_snapshot(frame: pd.DataFrame, metadata: dict[str, object]) -> pd.DataFrame:
    """Validate the saved 2023-2025 snapshot without changing it."""
    validate_snapshot_metadata(metadata)
    if set(frame.columns) != {"timestamp_utc", "uv_index"}:
        raise ValueError("Unexpected NASA POWER UV snapshot columns")
    times = _utc_times(frame["timestamp_utc"])
    expected = pd.date_range(
        "2023-01-01T00:00:00Z", "2025-12-31T23:00:00Z", freq="h"
    )
    if times.has_duplicates or not times.equals(expected):
        raise ValueError("NASA POWER UV snapshot must be a complete, unique hourly UTC timeline")
    values = _validate_values(frame["uv_index"], "uv_index")
    if int(values.isna().sum()) != metadata.get("missing_values"):
        raise ValueError("NASA POWER UV missing-value count does not match metadata")
    period = (times >= _PERIOD_START) & (times < _PERIOD_END)
    target_times = times[period & values.isna().to_numpy()]
    if set(target_times) != _EXPECTED_MISSING:
        raise ValueError("2023-2024 NASA POWER missing timestamps differ from the approved snapshot")
    result = frame.copy()
    result["timestamp_utc"] = times
    result["uv_index"] = values.to_numpy()
    return result


def _validate_candidate_timeline(frame: pd.DataFrame) -> pd.DatetimeIndex:
    if frame.empty or not frame.columns.is_unique or "timestamp_utc" not in frame:
        raise ValueError("UV candidate input must have unique columns and timestamps")
    times = _utc_times(frame["timestamp_utc"])
    expected = pd.date_range(_PERIOD_START, _PERIOD_END - pd.Timedelta(hours=1), freq="h")
    if times.has_duplicates or not times.equals(expected):
        raise ValueError("UV candidate must contain only the continuous 2023-2024 UTC timeline")
    return times


def build_uv_candidate(
    source: pd.DataFrame,
    source_metadata: dict[str, object],
) -> pd.DataFrame:
    """Build 2023-2024 target rows; values are never filled or shifted again."""
    validate_snapshot_metadata(source_metadata)
    times = _validate_candidate_timeline(source)
    if UV_SOURCE_COLUMN not in source:
        raise ValueError(f"Missing explicit historical UV source column: {UV_SOURCE_COLUMN}")
    values = _validate_values(source[UV_SOURCE_COLUMN], UV_SOURCE_COLUMN)
    actual_missing = set(times[values.isna().to_numpy()])
    if actual_missing != _EXPECTED_MISSING:
        raise ValueError("UV candidate missing timestamps differ from the approved snapshot")

    candidate = pd.DataFrame({
        "timestamp_utc": times,
        UV_SOURCE_COLUMN: values.to_numpy(),
    })
    for lead, column in enumerate(UV_TARGETS, 1):
        valid_times = times + pd.Timedelta(hours=lead)
        target = values.shift(-lead)
        target = target.where((valid_times >= _PERIOD_START) & (valid_times < _PERIOD_END))
        candidate[column] = target.to_numpy()
    return candidate


def inspect_uv_targets(frame: pd.DataFrame) -> UVHistoricalQA:
    """Check all lead labels against the source series and historical bounds."""
    required = {"timestamp_utc", UV_SOURCE_COLUMN, *UV_TARGETS}
    if not required.issubset(frame.columns):
        raise ValueError(f"UV candidate is missing columns: {sorted(required.difference(frame.columns))}")
    data = frame.reset_index(drop=True)
    times = _validate_candidate_timeline(data)
    values = _validate_values(data[UV_SOURCE_COLUMN], UV_SOURCE_COLUMN)
    if set(times[values.isna().to_numpy()]) != _EXPECTED_MISSING:
        raise ValueError("UV source missing timestamps differ from the approved snapshot")

    coverage: dict[str, UVTargetCoverage] = {}
    for lead, column in enumerate(UV_TARGETS, 1):
        actual = _validate_values(data[column], column)
        target_times = times + pd.Timedelta(hours=lead)
        expected = values.shift(-lead).where(
            (target_times >= _PERIOD_START) & (target_times < _PERIOD_END)
        )
        actual_present = actual.notna()
        expected_present = expected.notna()
        if (actual_present & ~expected_present).any():
            raise ValueError(f"{column} contains labels outside 2023-2024")
        if (actual_present & expected_present & ~np.isclose(
            actual.fillna(0).to_numpy(), expected.fillna(0).to_numpy(),
            rtol=0, atol=1e-12,
        )).any():
            raise ValueError(f"{column} is not aligned to its exact future UTC hour")
        if ((~actual_present) & expected_present).any():
            raise ValueError(f"{column} is missing a source value that is available")
        coverage[column] = UVTargetCoverage(
            present=int(actual_present.sum()),
            missing=int((~actual_present).sum()),
        )

    complete = data[list(UV_TARGETS)].notna().all(axis=1)
    return UVHistoricalQA(
        row_count=len(data),
        valid_source_values=int(values.notna().sum()),
        missing_source_values=int(values.isna().sum()),
        target_coverage=coverage,
        complete_windows=int(complete.sum()),
    )


def plan_uv_split(frame: pd.DataFrame, features: Sequence[str]) -> UVSplitPlan:
    """Plan calendar-only 2023 training and 2024 validation with 24h embargo."""
    qa = inspect_uv_targets(frame)
    data = frame.reset_index(drop=True)
    times = _validate_candidate_timeline(data)
    complete = data[list(UV_TARGETS)].notna().all(axis=1).to_numpy()
    train_mask = (times < _TRAIN_END) & complete
    validation_mask = (
        (times >= _VALIDATION_START) & (times < _VALIDATION_END) & complete
    )
    embargo_mask = (times >= _TRAIN_END) & (times < _VALIDATION_START)
    if not train_mask.any() or not validation_mask.any():
        raise ValueError("UV candidate must contain complete training and validation windows")

    def calendar_inputs(mask: np.ndarray) -> pd.DataFrame:
        origins = pd.DataFrame({"timestamp_utc": times[mask]})
        return pd.concat(
            [origins, prepare_forecast_features(origins, "uv", features)], axis=1
        )

    return UVSplitPlan(
        qa=qa,
        train_inputs=calendar_inputs(train_mask),
        validation_inputs=calendar_inputs(validation_mask),
        train_windows=int(train_mask.sum()),
        validation_windows=int(validation_mask.sum()),
        embargoed_rows=int(embargo_mask.sum()),
    )
