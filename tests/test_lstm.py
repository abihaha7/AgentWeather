
"""Unit tests for AgentWeather LSTM training and prediction."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from sklearn.preprocessing import StandardScaler

from src.features.forecast_feature_policy import (
    FEATURE_POLICIES,
    prepare_forecast_features,
)
from src.features.training_adapter import TARGET_SPECS
from src.models.artifacts import (
    load_model_artifact,
    save_model_artifact,
)
from src.models.deep_learning.lstm import (
    LSTMForecastModel,
    _make_sequences,
)


class FakeKerasModel:
    """Small deterministic stand-in for a fitted Keras model."""

    def __init__(self, predictions: np.ndarray) -> None:
        # Store deterministic predictions for the requested test rows.
        self.predictions = np.asarray(predictions, dtype=float)
        self.received_sequences = None

    def predict(self, sequences, verbose=0):
        # Record the exact sequences passed to the model.
        self.received_sequences = np.asarray(sequences).copy()

        # Return one prediction per requested sequence.
        if len(self.predictions) != len(sequences):
            raise ValueError("Fake prediction count does not match input.")

        return self.predictions.copy()


def make_timestamps(start: str, periods: int) -> pd.DatetimeIndex:
    """Create a continuous UTC hourly timeline for tests."""

    return pd.date_range(
        start=start,
        periods=periods,
        freq="h",
        tz="UTC",
    )


def make_feature_frame(
    metric: str,
    timestamps: pd.DatetimeIndex,
) -> pd.DataFrame:
    """Build approved calendar features for a metric."""

    feature_names = tuple(FEATURE_POLICIES[metric])

    source = pd.DataFrame(
        {"timestamp_utc": timestamps}
    )

    features = prepare_forecast_features(
        source,
        metric,
        feature_names,
    )

    features.insert(
        0,
        "timestamp_utc",
        timestamps,
    )

    return features


def make_wrapper(
    metric: str,
    predictions: np.ndarray,
) -> LSTMForecastModel:
    """Build a serializable wrapper around a fake Keras model."""

    feature_names = tuple(FEATURE_POLICIES[metric])

    # Fit the scaler using synthetic calendar features.
    timestamps = make_timestamps(
        "2024-01-01 00:00:00",
        72,
    )

    features = make_feature_frame(
        metric,
        timestamps,
    )

    scaler = StandardScaler()
    scaler.fit(
        features.loc[:, feature_names].to_numpy(dtype=float)
    )

    return LSTMForecastModel(
        FakeKerasModel(predictions),
        scaler,
        metric,
        feature_names,
        TARGET_SPECS[
            {
                "uv": "target_uv_index_t24",
                "weather": "target_temperature_t24_c",
                "aqi": "target_aqi_estimate_t24",
            }[metric]
        ],
    )


def test_make_sequences_builds_consecutive_hourly_windows():
    """Every sequence must contain the requested consecutive hours."""

    # Create 30 hourly rows with two distinguishable features.
    timestamps = make_timestamps(
        "2024-01-01 00:00:00",
        30,
    )

    values = np.column_stack(
        [
            np.arange(30),
            np.arange(30) * 10,
        ]
    ).astype(np.float32)

    targets = timestamps[[23, 25, 29]]

    # Build one 24-hour sequence for each requested target.
    sequences = _make_sequences(
        values,
        timestamps,
        targets,
        24,
    )

    assert sequences.shape == (3, 24, 2)

    # Confirm each sequence ends at its requested target position.
    np.testing.assert_array_equal(
        sequences[0, :, 0],
        np.arange(0, 24),
    )

    np.testing.assert_array_equal(
        sequences[1, :, 0],
        np.arange(2, 26),
    )

    np.testing.assert_array_equal(
        sequences[2, :, 0],
        np.arange(6, 30),
    )


def test_make_sequences_rejects_insufficient_history():
    """A target without 24 preceding rows must be rejected."""

    timestamps = make_timestamps(
        "2024-01-01 00:00:00",
        10,
    )

    values = np.ones((10, 2), dtype=np.float32)

    with pytest.raises(ValueError, match="Insufficient preceding history"):
        _make_sequences(
            values,
            timestamps,
            timestamps[[5]],
            24,
        )


def test_make_sequences_rejects_target_missing_from_grid():
    """A target timestamp absent from the feature grid must be rejected."""

    timestamps = make_timestamps(
        "2024-01-01 00:00:00",
        30,
    )

    values = np.ones((30, 2), dtype=np.float32)

    missing_target = pd.DatetimeIndex(
        ["2024-01-03 00:00:00"],
        tz="UTC",
    )

    with pytest.raises(ValueError, match="absent from the feature grid"):
        _make_sequences(
            values,
            timestamps,
            missing_target,
            24,
        )


def test_predict_with_context_handles_missing_target_hours():
    """Missing target timestamps must not break continuous input windows."""

    # Create a wrapper with two deterministic UV predictions.
    wrapper = make_wrapper(
        "uv",
        np.array([[1.5], [2.5]]),
    )

    # Request two predictions separated by a missing target hour.
    requested_times = make_timestamps(
        "2024-06-01 00:00:00",
        3,
    )[[0, 2]]

    frame = make_feature_frame(
        "uv",
        requested_times,
    )

    # Supply exactly 23 consecutive preceding context hours.
    context_times = pd.date_range(
        end=requested_times[0] - pd.Timedelta(hours=1),
        periods=23,
        freq="h",
        tz="UTC",
    )

    context = pd.DataFrame(
        {"timestamp_utc": context_times}
    )

    predictions = wrapper.predict_with_context(
        frame,
        context,
    )

    np.testing.assert_allclose(
        predictions,
        [1.5, 2.5],
    )

    # The model receives two complete 24-hour sequences.
    assert wrapper.keras_model.received_sequences.shape == (
        2,
        24,
        len(wrapper.feature_names),
    )


def test_predict_with_context_rejects_invalid_context():
    """Prediction context must contain the exact preceding 23 hours."""

    wrapper = make_wrapper(
        "uv",
        np.array([[1.0]]),
    )

    requested_times = make_timestamps(
        "2024-06-01 00:00:00",
        1,
    )

    frame = make_feature_frame(
        "uv",
        requested_times,
    )

    # This context ends two hours before the requested timestamp.
    invalid_context_times = pd.date_range(
        end=requested_times[0] - pd.Timedelta(hours=2),
        periods=23,
        freq="h",
        tz="UTC",
    )

    invalid_context = pd.DataFrame(
        {"timestamp_utc": invalid_context_times}
    )

    with pytest.raises(ValueError, match="immediately preceding"):
        wrapper.predict_with_context(
            frame,
            invalid_context,
        )


@pytest.mark.parametrize("interface", ["predict", "predict_with_context"])
@pytest.mark.parametrize("problem", ["naive", "non_hourly", "missing"])
def test_direct_prediction_rejects_invalid_origin_timestamps(interface, problem):
    wrapper = make_wrapper("uv", np.array([[1.0]]))
    timestamps = make_timestamps("2024-06-01", 24)
    frame = make_feature_frame("uv", timestamps)
    if interface == "predict_with_context":
        context = frame.iloc[:-1][["timestamp_utc"]].copy()
        frame = frame.iloc[[-1]].copy()
    if problem == "naive":
        frame["timestamp_utc"] = frame["timestamp_utc"].dt.tz_localize(None)
    elif problem == "non_hourly":
        frame["timestamp_utc"] += pd.Timedelta(minutes=1)
    else:
        frame.loc[frame.index[-1], "timestamp_utc"] = pd.NaT

    with pytest.raises(ValueError, match="timezone-aware|UTC hours"):
        if interface == "predict":
            wrapper.predict(frame)
        else:
            wrapper.predict_with_context(frame, context)


@pytest.mark.parametrize("problem", ["naive", "non_hourly", "duplicate", "out_of_order"])
def test_direct_prediction_rejects_invalid_context_timestamps(problem):
    wrapper = make_wrapper("uv", np.array([[1.0]]))
    timestamps = make_timestamps("2024-06-01", 24)
    frame = make_feature_frame("uv", timestamps[-1:])
    context = pd.DataFrame({"timestamp_utc": timestamps[:-1]})
    if problem == "naive":
        context["timestamp_utc"] = context["timestamp_utc"].dt.tz_localize(None)
    elif problem == "non_hourly":
        context["timestamp_utc"] += pd.Timedelta(minutes=1)
    elif problem == "duplicate":
        context.loc[1, "timestamp_utc"] = context.loc[0, "timestamp_utc"]
    else:
        context = context.iloc[::-1].reset_index(drop=True)
    with pytest.raises(ValueError):
        wrapper.predict_with_context(frame, context)


def test_direct_prediction_accepts_valid_utc_hourly_sequence_and_context():
    wrapper = make_wrapper("uv", np.array([[1.5]]))
    timestamps = make_timestamps("2024-06-01", 24)
    frame = make_feature_frame("uv", timestamps)
    np.testing.assert_array_equal(wrapper.predict(frame), [1.5])
    np.testing.assert_array_equal(
        wrapper.predict_with_context(
            frame.iloc[[-1]], frame.iloc[:-1][["timestamp_utc"]],
        ),
        [1.5],
    )


def test_predict_rejects_non_continuous_hourly_input():
    """The standard predict interface requires continuous hourly rows."""

    wrapper = make_wrapper(
        "uv",
        np.array([[1.0]]),
    )

    timestamps = make_timestamps(
        "2024-06-01 00:00:00",
        25,
    )

    # Remove one hour to create a gap in the input timeline.
    timestamps = timestamps.delete(12)

    frame = make_feature_frame(
        "uv",
        timestamps,
    )

    with pytest.raises(ValueError, match="continuous hourly"):
        wrapper.predict(frame)


def test_predict_rejects_calendar_feature_mismatch():
    """Supplied calendar values must match their UTC timestamps."""

    wrapper = make_wrapper(
        "uv",
        np.array([[1.0]]),
    )

    timestamps = make_timestamps(
        "2024-06-01 00:00:00",
        24,
    )

    frame = make_feature_frame(
        "uv",
        timestamps,
    )

    # Deliberately corrupt one approved calendar feature.
    frame.loc[0, wrapper.feature_names[0]] += 1

    with pytest.raises(ValueError, match="does not match its UTC timestamp"):
        wrapper.predict(frame)


def test_classification_predictions_are_clipped_to_probability_range():
    """Rain probabilities must remain between zero and one."""

    wrapper = make_wrapper(
        "weather",
        np.array([[1.2], [-0.2], [0.35]]),
    )

    wrapper.spec = TARGET_SPECS["rain_event_t24"]

    predictions = wrapper._postprocess(
        np.array([[1.2], [-0.2], [0.35]])
    )

    np.testing.assert_allclose(
        predictions,
        [1.0, 0.0, 0.35],
    )

    assert np.all(predictions >= 0.0)
    assert np.all(predictions <= 1.0)


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_bounded_lstm_regression_rejects_nonfinite_before_clipping(value):
    wrapper = LSTMForecastModel(
        None,
        None,
        "weather",
        tuple(FEATURE_POLICIES["weather"]),
        TARGET_SPECS["target_humidity_t24_pct"],
    )
    with pytest.raises(ValueError, match="predictions must be finite"):
        wrapper._postprocess(np.asarray([[value]]))


def test_circular_predictions_wrap_degrees_correctly():
    """Circular outputs must be converted into the 0-to-360 range."""

    wrapper = make_wrapper(
        "weather",
        np.array(
            [
                [0.0, 1.0],
                [1.0, 0.0],
                [-1.0, 0.0],
            ]
        ),
    )

    wrapper.spec = TARGET_SPECS[
        "target_wind_direction_t24_deg"
    ]

    predictions = wrapper._postprocess(
        np.array(
            [
                [np.sin(np.deg2rad(-1.0)), np.cos(np.deg2rad(-1.0))],
                [0.0, 1.0],
                [0.0, -1.0],
            ]
        )
    )

    assert predictions[0] == pytest.approx(359.0)
    assert predictions[1] == pytest.approx(0.0)
    assert predictions[2] == pytest.approx(180.0)

    assert np.all(predictions >= 0.0)
    assert np.all(predictions < 360.0)


def test_regression_predictions_respect_target_bounds():
    """Regression postprocessing must enforce the target's valid bounds."""

    wrapper = make_wrapper(
        "weather",
        np.array([[-10.0], [50.0], [120.0]]),
    )

    wrapper.spec = TARGET_SPECS[
        "target_humidity_t24_pct"
    ]

    predictions = wrapper._postprocess(
        np.array([[-10.0], [50.0], [120.0]])
    )

    np.testing.assert_allclose(
        predictions,
        [0.0, 50.0, 100.0],
    )


def test_lstm_wrapper_round_trips_through_project_artifact_format(tmp_path):
    """The complete wrapper must survive the standard artifact format."""

    # Build a fitted-style wrapper with deterministic predictions.
    wrapper = make_wrapper(
        "uv",
        np.array([[1.0], [2.0]]),
    )

    metadata = {
        "target": "target_uv_index_t24",
        "model_family": "lstm",
        "test_artifact": True,
    }

    artifact_dir = tmp_path / "lstm_artifact"

    # Save using the same artifact API as the production pipeline.
    save_model_artifact(
        wrapper,
        artifact_dir,
        metadata,
    )

    # Reload the model and manifest through the production loader.
    loaded, loaded_metadata = load_model_artifact(
        artifact_dir
    )

    assert isinstance(loaded, LSTMForecastModel)
    assert isinstance(loaded.scaler, StandardScaler)
    assert isinstance(loaded.keras_model, FakeKerasModel)
    assert loaded_metadata == metadata

    # Verify prediction equivalence after serialization.
    np.testing.assert_allclose(
        loaded.keras_model.predictions,
        wrapper.keras_model.predictions,
    )
