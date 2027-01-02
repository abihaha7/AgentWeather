
"""Read-only assembly of approved metric-specific training and validation rows."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from types import MappingProxyType
from typing import BinaryIO, Literal, NamedTuple

import numpy as np
import pandas as pd

from src.features.forecast_feature_policy import (
    FEATURE_POLICIES,
    prepare_forecast_features,
)
from src.features.historical_qa import (
    build_t24_split_masks,
    inspect_aqi_targets,
    inspect_era5_targets,
)
from src.features.multihorizon_contract import (
    HORIZON_TARGET_SPECS,
    HORIZONS,
    HorizonTargetSpec,
    available_horizon_targets as contract_horizon_targets,
)
from src.features.multihorizon_targets import (
    build_weather_horizon_targets,
    validate_hourly_utc_timeline,
)
from src.features.uv_candidate import inspect_uv_targets
from src.features.training_split_policy import FIXED_2023_2024_V1


ROOT = Path(__file__).resolve().parents[2]
CANONICAL_DATASET = (
    ROOT / "data" / "historical" / "forecasting"
    / "london_historical_forecasting_2023_2025.csv"
)
AQI_DATASET = (
    ROOT / "data" / "historical" / "forecasting" / "aqi_candidate_v1"
    / "london_cams_aqi_2023_2024_v1.csv"
)
UV_DATASET = (
    ROOT / "data" / "historical" / "forecasting" / "uv_candidate_v1"
    / "london_nasa_power_uv_2023_2024_v1.csv"
)

_TARGET_END = FIXED_2023_2024_V1.target_end_utc


@dataclass(frozen=True)
class TargetSpec:
    source_dataset: Literal["weather", "aqi", "uv"]
    source_column: str
    target_column: str
    unit: str
    task: Literal["regression", "classification"]
    feature_policy: Literal["weather", "aqi", "uv"]
    circular: bool = False
    minimum: float | None = None
    maximum: float | None = None


TARGET_SPECS = MappingProxyType({
    "target_aqi_estimate_t24": TargetSpec(
        "aqi", "epa_aqi_estimate", "target_aqi_estimate_t24",
        "US AQI index", "regression", "aqi", minimum=0.0, maximum=500.0,
    ),
    "target_temperature_t24_c": TargetSpec(
        "weather", "era5_temperature_2m_c", "target_temperature_t24_c",
        "degC", "regression", "weather", minimum=-273.15,
    ),
    "target_precipitation_t24_mm": TargetSpec(
        "weather", "era5_precipitation_mm", "target_precipitation_t24_mm",
        "mm", "regression", "weather", minimum=0.0,
    ),
    "rain_event_t24": TargetSpec(
        "weather", "era5_precipitation_mm", "rain_event_t24",
        "probability", "classification", "weather", minimum=0.0, maximum=1.0,
    ),
    "target_humidity_t24_pct": TargetSpec(
        "weather", "era5_relative_humidity_2m_pct", "target_humidity_t24_pct",
        "%", "regression", "weather", minimum=0.0, maximum=100.0,
    ),
    "target_uv_index_t24": TargetSpec(
        "uv", "nasa_power_uv_index", "target_uv_index_t24",
        "UV Index", "regression", "uv", minimum=0.0,
    ),
    "target_wind_speed_t24_kmh": TargetSpec(
        "weather", "era5_wind_speed_10m_kmh", "target_wind_speed_t24_kmh",
        "km/h", "regression", "weather", minimum=0.0,
    ),
    "target_wind_direction_t24_deg": TargetSpec(
        "weather", "era5_wind_direction_10m_deg", "target_wind_direction_t24_deg",
        "degrees clockwise from north", "regression", "weather",
        circular=True, minimum=0.0, maximum=360.0,
    ),
})


class TrainingSources(NamedTuple):
    weather: pd.DataFrame
    aqi: pd.DataFrame
    uv: pd.DataFrame


class TrainingBatch(NamedTuple):
    timestamp_utc: pd.Series
    X: pd.DataFrame
    y: pd.Series


class SplitCounts(NamedTuple):
    source_observations: int
    eligible_t24_targets: int
    training_rows: int
    validation_rows: int
    embargo_rows: int
    training_missing_targets: int
    validation_missing_targets: int
    targets_entering_2025: int


class MetricTrainingData(NamedTuple):
    name: str
    spec: TargetSpec
    train: TrainingBatch
    validation: TrainingBatch
    counts: SplitCounts


class HorizonTrainingBatch(NamedTuple):
    timestamp_utc: pd.Series
    target_timestamp_utc: pd.Series
    X: pd.DataFrame
    y: pd.Series


class HorizonMetricTrainingData(NamedTuple):
    name: str
    spec: HorizonTargetSpec
    train: HorizonTrainingBatch
    validation: HorizonTrainingBatch
    counts: SplitCounts


class HorizonSplitMasks(NamedTuple):
    horizon: int
    eligible: np.ndarray
    training_period: np.ndarray
    validation_period: np.ndarray
    training: np.ndarray
    validation: np.ndarray
    training_embargo: np.ndarray
    targets_entering_2025: np.ndarray


def _parse_utc(frame: pd.DataFrame) -> pd.DataFrame:
    parsed = frame.copy()
    parsed["timestamp_utc"] = pd.to_datetime(
        parsed["timestamp_utc"], utc=True, errors="raise"
    )
    return parsed


def load_training_sources(
    canonical_path: Path | BinaryIO = CANONICAL_DATASET,
    aqi_path: Path | BinaryIO = AQI_DATASET,
    uv_path: Path | BinaryIO = UV_DATASET,
) -> TrainingSources:
    """Load and validate the three source artifacts without changing them."""
    weather = pd.read_csv(canonical_path, engine="python")
    aqi = pd.read_csv(aqi_path, engine="python")
    uv = pd.read_csv(uv_path, engine="python")

    inspect_era5_targets(weather)
    inspect_aqi_targets(aqi)
    inspect_uv_targets(uv)

    return TrainingSources(
        weather=_parse_utc(weather),
        aqi=_parse_utc(aqi),
        uv=_parse_utc(uv),
    )


def load_training_sources_with_hashes(
    canonical_path: Path = CANONICAL_DATASET,
    aqi_path: Path = AQI_DATASET,
    uv_path: Path = UV_DATASET,
) -> tuple[TrainingSources, dict[str, str]]:
    """Hash and parse the same immutable bytes for each source."""
    contents = {
        "weather": canonical_path.read_bytes(),
        "aqi": aqi_path.read_bytes(),
        "uv": uv_path.read_bytes(),
    }
    hashes = {
        name: hashlib.sha256(data).hexdigest()
        for name, data in contents.items()
    }
    sources = load_training_sources(
        BytesIO(contents["weather"]),
        BytesIO(contents["aqi"]),
        BytesIO(contents["uv"]),
    )
    return sources, hashes


def _target_frame(sources: TrainingSources, spec: TargetSpec) -> pd.DataFrame:
    frame = {
        "weather": sources.weather,
        "aqi": sources.aqi,
        "uv": sources.uv,
    }[spec.source_dataset]

    if spec.target_column != "rain_event_t24":
        required = {"timestamp_utc", spec.source_column, spec.target_column}
        missing = required.difference(frame.columns)

        if missing:
            raise ValueError(
                f"Selected dataset is missing columns: {sorted(missing)}"
            )

        return frame.loc[
            :, ["timestamp_utc", spec.source_column, spec.target_column]
        ].copy()

    required = {"timestamp_utc", "target_precipitation_t24_mm"}
    missing = required.difference(frame.columns)

    if missing:
        raise ValueError(
            f"Selected dataset is missing columns: {sorted(missing)}"
        )

    result = frame.loc[
        :, ["timestamp_utc", "target_precipitation_t24_mm"]
    ].copy()

    precipitation = pd.to_numeric(
        result["target_precipitation_t24_mm"], errors="raise"
    )

    result["rain_event_t24"] = (
        precipitation.ge(0.1).where(precipitation.notna()).astype("Int8")
    )

    return result


def _split_batch(
    frame: pd.DataFrame,
    mask: pd.Series,
    target_column: str,
    feature_policy: str,
    features: Sequence[str],
) -> TrainingBatch:
    selected = frame.loc[mask].copy()

    timestamps = selected["timestamp_utc"].reset_index(drop=True)
    feature_source = pd.DataFrame({"timestamp_utc": timestamps})

    X = prepare_forecast_features(
        feature_source, feature_policy, features
    )

    y = pd.to_numeric(
        selected[target_column], errors="raise"
    ).reset_index(drop=True)

    return TrainingBatch(
        timestamps,
        X.reset_index(drop=True),
        y,
    )


def _split_horizon_batch(
    frame: pd.DataFrame,
    mask: pd.Series,
    spec: HorizonTargetSpec,
    features: Sequence[str],
) -> HorizonTrainingBatch:
    selected = frame.loc[mask].copy()
    timestamps = selected["timestamp_utc"].reset_index(drop=True)
    target_timestamps = (
        timestamps + pd.Timedelta(hours=spec.lead)
    ).reset_index(drop=True)
    feature_source = pd.DataFrame({"timestamp_utc": timestamps})
    X = prepare_forecast_features(
        feature_source,
        spec.feature_policy,
        features,
    )
    y = pd.to_numeric(
        selected[spec.target_column],
        errors="raise",
    ).reset_index(drop=True)
    return HorizonTrainingBatch(
        timestamp_utc=timestamps,
        target_timestamp_utc=target_timestamps,
        X=X.reset_index(drop=True),
        y=y,
    )


def _validate_hourly_timeline(times: pd.DatetimeIndex) -> None:
    """Validate unique, ordered and continuous hourly timestamps."""
    if len(times) == 0:
        raise ValueError("Selected target timeline is empty")

    if times.has_duplicates:
        raise ValueError(
            "Selected target timestamps contain duplicates"
        )

    if not times.is_monotonic_increasing:
        raise ValueError(
            "Selected target timestamps are not chronologically ordered"
        )

    if len(times) > 1:
        # Explicitly normalize to nanoseconds before using integer values.
        # asi8 alone follows the index's existing datetime resolution.
        timestamps_ns = times.as_unit("ns").asi8

        elapsed_ns = timestamps_ns[1:] - timestamps_ns[:-1]
        one_hour_ns = pd.Timedelta(hours=1).value

        if not (elapsed_ns == one_hour_ns).all():
            bad_positions = (
                (elapsed_ns != one_hour_ns).nonzero()[0][:10]
            )

            raise ValueError(
                "Selected target timestamps must be continuous hourly. "
                f"First invalid interval positions: {bad_positions.tolist()}"
            )


def build_horizon_split_masks(
    times: pd.DatetimeIndex,
    target_present: Sequence[bool],
    horizon: int,
) -> HorizonSplitMasks:
    """Build common-origin split masks for one exact forecast lead."""
    if horizon not in HORIZONS:
        raise ValueError(f"Horizon must be between 1 and 24, got {horizon}")
    if times.has_duplicates or not times.is_monotonic_increasing:
        raise ValueError("Origin timestamps must be unique and chronological")
    if any(timestamp.tzinfo is None or timestamp.utcoffset() != pd.Timedelta(0)
           for timestamp in times):
        raise ValueError("Origin timestamps must be timezone-aware UTC")

    present = np.asarray(target_present, dtype=bool)
    if len(times) != len(present):
        raise ValueError("Timestamps and target availability must have equal lengths")

    target_in_scope = (
        times + pd.Timedelta(hours=horizon)
    ) < _TARGET_END
    training_period = (
        (times >= FIXED_2023_2024_V1.training_start_utc)
        & (times <= FIXED_2023_2024_V1.training_end_utc)
    )
    validation_period = (
        (times >= FIXED_2023_2024_V1.validation_start_utc)
        & (times <= FIXED_2023_2024_V1.validation_end_utc)
    )
    training_embargo = (
        (times >= FIXED_2023_2024_V1.embargo_start_utc)
        & (times <= FIXED_2023_2024_V1.embargo_end_utc)
    )
    historical = (
        (times >= FIXED_2023_2024_V1.training_start_utc)
        & (times < _TARGET_END)
    )

    return HorizonSplitMasks(
        horizon=horizon,
        eligible=np.asarray(target_in_scope & present),
        training_period=np.asarray(training_period),
        validation_period=np.asarray(validation_period),
        training=np.asarray(
            training_period & target_in_scope & present
        ),
        validation=np.asarray(
            validation_period & target_in_scope & present
        ),
        training_embargo=np.asarray(training_embargo),
        targets_entering_2025=np.asarray(
            historical & ~target_in_scope
        ),
    )


def _horizon_target_frame(
    sources: TrainingSources,
    spec: HorizonTargetSpec,
) -> pd.DataFrame:
    frame = {
        "weather": sources.weather,
        "aqi": sources.aqi,
        "uv": sources.uv,
    }[spec.source_dataset]

    if (
        spec.source_dataset == "weather"
        and spec.target_column not in frame.columns
    ):
        frame = build_weather_horizon_targets(frame)

    validate_hourly_utc_timeline(
        frame,
        context=f"{spec.source_dataset} horizon source",
    )
    required = {
        "timestamp_utc",
        spec.source_column,
        spec.target_column,
    }
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(
            f"Selected horizon dataset is missing columns: {sorted(missing)}"
        )
    return frame.loc[:, ["timestamp_utc", spec.source_column, spec.target_column]].copy()


def assemble_training_data(
    sources: TrainingSources,
    target_name: str,
    features: Sequence[str] | None = None,
) -> MetricTrainingData:
    """Build one target's approved t+24 chronological train/validation data."""
    if target_name not in TARGET_SPECS:
        raise ValueError(f"Unknown training target: {target_name!r}")

    spec = TARGET_SPECS[target_name]

    selected_features = (
        tuple(FEATURE_POLICIES[spec.feature_policy])
        if features is None else features
    )

    frame = _target_frame(sources, spec)
    times = pd.DatetimeIndex(frame["timestamp_utc"])

    _validate_hourly_timeline(times)

    target = pd.to_numeric(
        frame[spec.target_column], errors="raise"
    )

    present = target.notna()
    split_masks = build_t24_split_masks(times, present)

    train_mask = pd.Series(
        split_masks.training, index=frame.index
    )

    validation_mask = pd.Series(
        split_masks.validation, index=frame.index
    )

    if not train_mask.any() or not validation_mask.any():
        raise ValueError(
            "Selected target has no eligible training or validation rows"
        )

    counts = SplitCounts(
        source_observations=int(
            (
                (times >= FIXED_2023_2024_V1.training_start_utc)
                & (times < _TARGET_END)
            ).sum()
        ),
        eligible_t24_targets=int(split_masks.eligible.sum()),
        training_rows=int(train_mask.sum()),
        validation_rows=int(validation_mask.sum()),
        embargo_rows=int(split_masks.training_embargo.sum()),
        training_missing_targets=int(
            (split_masks.training_period & ~present).sum()
        ),
        validation_missing_targets=int(
            (split_masks.validation_period & ~present).sum()
        ),
        targets_entering_2025=int(
            split_masks.targets_entering_2025.sum()
        ),
    )

    return MetricTrainingData(
        target_name,
        spec,
        _split_batch(
            frame,
            train_mask,
            spec.target_column,
            spec.feature_policy,
            selected_features,
        ),
        _split_batch(
            frame,
            validation_mask,
            spec.target_column,
            spec.feature_policy,
            selected_features,
        ),
        counts,
    )


def assemble_horizon_training_data(
    sources: TrainingSources,
    target_name: str,
    features: Sequence[str] | None = None,
) -> HorizonMetricTrainingData:
    """Build one exact-lead target with the preserved common-origin split."""
    if target_name not in HORIZON_TARGET_SPECS:
        raise ValueError(f"Unknown horizon training target: {target_name!r}")

    spec = HORIZON_TARGET_SPECS[target_name]
    selected_features = (
        tuple(FEATURE_POLICIES[spec.feature_policy])
        if features is None else features
    )
    frame = _horizon_target_frame(sources, spec)
    times = pd.DatetimeIndex(frame["timestamp_utc"])
    _validate_hourly_timeline(times)
    target = pd.to_numeric(frame[spec.target_column], errors="raise")
    present = target.notna()
    split_masks = build_horizon_split_masks(
        times,
        present,
        spec.lead,
    )

    train_mask = pd.Series(split_masks.training, index=frame.index)
    validation_mask = pd.Series(
        split_masks.validation,
        index=frame.index,
    )
    if not train_mask.any() or not validation_mask.any():
        raise ValueError(
            "Selected horizon target has no eligible training "
            "or validation rows"
        )

    counts = SplitCounts(
        source_observations=int(
            (
                (times >= FIXED_2023_2024_V1.training_start_utc)
                & (times < _TARGET_END)
            ).sum()
        ),
        eligible_t24_targets=int(split_masks.eligible.sum()),
        training_rows=int(train_mask.sum()),
        validation_rows=int(validation_mask.sum()),
        embargo_rows=int(split_masks.training_embargo.sum()),
        training_missing_targets=int(
            (split_masks.training_period & ~present).sum()
        ),
        validation_missing_targets=int(
            (split_masks.validation_period & ~present).sum()
        ),
        targets_entering_2025=int(
            split_masks.targets_entering_2025.sum()
        ),
    )

    return HorizonMetricTrainingData(
        name=target_name,
        spec=spec,
        train=_split_horizon_batch(
            frame,
            train_mask,
            spec,
            selected_features,
        ),
        validation=_split_horizon_batch(
            frame,
            validation_mask,
            spec,
            selected_features,
        ),
        counts=counts,
    )


def available_targets() -> tuple[str, ...]:
    """Return the supported t+24 target identifiers in requirement order."""
    return tuple(TARGET_SPECS)


def available_horizon_targets() -> tuple[str, ...]:
    """Return all supported exact-lead target identifiers."""
    return contract_horizon_targets()
