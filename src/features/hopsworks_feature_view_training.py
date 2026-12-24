"""Verified retrieval of metric training batches from Hopsworks Feature Views."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.features.forecast_feature_policy import FEATURE_POLICIES
from src.features.training_adapter import (
    MetricTrainingData,
    TrainingBatch,
)


FEATURE_VIEW_SPECS = {
    "target_temperature_t24_c": {
        "name": "london_weather_training",
        "version": 1,
        "label": "weather_target_temperature_t24_c",
    },
    "target_precipitation_t24_mm": {
        "name": "london_weather_training",
        "version": 1,
        "label": "weather_target_precipitation_t24_mm",
    },
    "target_humidity_t24_pct": {
        "name": "london_weather_training",
        "version": 1,
        "label": "weather_target_humidity_t24_pct",
    },
    "target_wind_speed_t24_kmh": {
        "name": "london_weather_training",
        "version": 1,
        "label": "weather_target_wind_speed_t24_kmh",
    },
    "target_wind_direction_t24_deg": {
        "name": "london_weather_training",
        "version": 1,
        "label": "weather_target_wind_direction_t24_deg",
    },
    "rain_event_t24": {
        "name": "london_weather_training",
        "version": 1,
        "label": "weather_rain_event_t24",
    },
    "target_aqi_estimate_t24": {
        "name": "london_aqi_training",
        "version": 1,
        "label": "aqi_target_aqi_estimate_t24",
    },
    "target_uv_index_t24": {
        "name": "london_uv_training",
        "version": 1,
        "label": "uv_target_uv_index_t24",
    },
}


def _timestamp_series(values: Any) -> pd.Series:
    """Normalize timestamps to UTC without changing their order."""

    return pd.Series(
        pd.to_datetime(values, utc=True, errors="raise")
    ).reset_index(drop=True)


def _verify_timestamps(
    expected: pd.Series,
    actual: pd.Series,
    *,
    context: str,
) -> None:
    """Require exact element-by-element timestamp agreement."""

    expected_times = _timestamp_series(expected)
    actual_times = _timestamp_series(actual)

    if len(expected_times) != len(actual_times):
        raise ValueError(
            f"{context}: timestamp row count differs: "
            f"expected {len(expected_times)}, got {len(actual_times)}."
        )

    mismatches = expected_times.ne(actual_times)

    if mismatches.any():
        positions = np.flatnonzero(mismatches.to_numpy())[:10]

        raise ValueError(
            f"{context}: {int(mismatches.sum())} timestamp mismatches. "
            f"First positions: {positions.tolist()}."
        )


def _verify_numeric_values(
    expected: Any,
    actual: Any,
    *,
    context: str,
    tolerance: float = 1e-12,
) -> None:
    """Require matching numeric values, including missing-value positions."""

    expected_values = pd.to_numeric(
        pd.Series(expected), errors="raise"
    ).to_numpy(dtype=float)

    actual_values = pd.to_numeric(
        pd.Series(actual), errors="raise"
    ).to_numpy(dtype=float)

    if expected_values.shape != actual_values.shape:
        raise ValueError(
            f"{context}: value shapes differ: "
            f"{expected_values.shape} versus {actual_values.shape}."
        )

    if not np.array_equal(
        np.isnan(expected_values),
        np.isnan(actual_values),
    ):
        raise ValueError(
            f"{context}: missing-value positions differ."
        )

    if (
        np.isinf(expected_values).any()
        or np.isinf(actual_values).any()
    ):
        raise ValueError(
            f"{context}: infinite numeric values are not permitted."
        )

    finite = np.isfinite(expected_values)

    if not np.allclose(
        expected_values[finite],
        actual_values[finite],
        rtol=0.0,
        atol=tolerance,
    ):
        maximum_difference = float(
            np.max(
                np.abs(
                    expected_values[finite]
                    - actual_values[finite]
                )
            )
        )

        raise ValueError(
            f"{context}: numeric values differ. "
            f"Maximum absolute difference: {maximum_difference:.12g}."
        )


def _retrieve_verified_batch(
    feature_view: Any,
    batch: TrainingBatch,
    feature_names: tuple[str, ...],
    label_name: str,
    *,
    context: str,
) -> TrainingBatch:
    """Retrieve one exact timestamp spine and verify all returned values."""

    timestamps = _timestamp_series(batch.timestamp_utc)

    if len(timestamps) == 0:
        raise ValueError(f"{context}: cannot retrieve an empty batch.")

    if "hour" not in batch.X.columns:
        raise ValueError(
            f"{context}: the approved calendar feature 'hour' is missing."
        )

    # The spine identifies the exact adapter-selected timestamps.
    # The hour feature is included because it is part of the Feature View.
    spine = pd.DataFrame(
        {
            "timestamp_utc": timestamps,
            "hour": batch.X["hour"].reset_index(drop=True),
        }
    )

    # Retrieve the existing in-memory training dataset version.
    # Supplying the spine selects the exact rows for this split.
    features, labels = feature_view.get_training_data(
        training_dataset_version=1,
        spine_df=spine,
        event_time=True,
    )

    features = pd.DataFrame(features).reset_index(drop=True)
    labels = pd.DataFrame(labels).reset_index(drop=True)

    if "timestamp_utc" not in features.columns:
        raise ValueError(
            f"{context}: Feature View retrieval did not return timestamp_utc."
        )

    if label_name not in labels.columns:
        raise ValueError(
            f"{context}: expected label {label_name!r} is missing. "
            f"Returned labels: {list(labels.columns)}."
        )

    _verify_timestamps(
        timestamps,
        features["timestamp_utc"],
        context=f"{context} Feature View",
    )

    missing_features = [
        name for name in feature_names
        if name not in features.columns
    ]

    if missing_features:
        raise ValueError(
            f"{context}: Feature View is missing approved inputs: "
            f"{missing_features}."
        )

    if len(labels) != len(batch.y):
        raise ValueError(
            f"{context}: Feature View returned {len(labels)} labels "
            f"for {len(batch.y)} expected rows."
        )

    # Compare every approved feature against the independently assembled
    # adapter output before allowing the Feature View data into training.
    for feature_name in feature_names:
        _verify_numeric_values(
            batch.X[feature_name],
            features[feature_name],
            context=f"{context} feature {feature_name}",
        )

    _verify_numeric_values(
        batch.y,
        labels[label_name],
        context=f"{context} label {label_name}",
    )

    # Use the verified Feature View values as the actual training inputs.
    verified_X = features.loc[:, list(feature_names)].copy()
    verified_X = verified_X.reset_index(drop=True)

    verified_y = pd.to_numeric(
        labels[label_name],
        errors="raise",
    ).reset_index(drop=True)

    print(
        f"{context}: Feature View verification PASSED "
        f"({len(verified_y):,} rows, "
        f"{len(feature_names)} features, label={label_name})."
    )

    return TrainingBatch(
        timestamp_utc=timestamps,
        X=verified_X,
        y=verified_y,
    )


def assemble_feature_view_training_data(
    feature_store: Any,
    adapter_data: MetricTrainingData,
) -> tuple[MetricTrainingData, dict[str, Any]]:
    """Replace adapter batches with independently verified Feature View data."""

    if adapter_data.name not in FEATURE_VIEW_SPECS:
        raise ValueError(
            f"No Feature View mapping exists for {adapter_data.name!r}."
        )

    specification = FEATURE_VIEW_SPECS[adapter_data.name]

    feature_view = feature_store.get_feature_view(
        specification["name"],
        version=specification["version"],
    )

    feature_names = tuple(
        FEATURE_POLICIES[adapter_data.spec.feature_policy]
    )

    train = _retrieve_verified_batch(
        feature_view,
        adapter_data.train,
        feature_names,
        specification["label"],
        context=f"{adapter_data.name} training",
    )

    validation = _retrieve_verified_batch(
        feature_view,
        adapter_data.validation,
        feature_names,
        specification["label"],
        context=f"{adapter_data.name} validation",
    )

    verified_data = MetricTrainingData(
        name=adapter_data.name,
        spec=adapter_data.spec,
        train=train,
        validation=validation,
        counts=adapter_data.counts,
    )

    provenance = {
        "feature_view_name": specification["name"],
        "feature_view_version": specification["version"],
        "training_dataset_version": 1,
        "label_name": specification["label"],
        "verification": "passed",
        "feature_names": list(feature_names),
    }

    return verified_data, provenance