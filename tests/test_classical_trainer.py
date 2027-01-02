
"""Tests for AgentWeather classical model training."""

from __future__ import annotations

from io import BytesIO
import sys
from types import SimpleNamespace

import joblib
import numpy as np
import pandas as pd
import pytest

import scripts.train_from_hopsworks as artifact_runner
from src.evaluation.selection import SelectionResult
from src.features.forecast_feature_policy import GuardedForecastModel
from src.features.multihorizon_contract import HORIZONS, METRIC_SPECS
from src.features.training_adapter import (
    MetricTrainingData,
    SplitCounts,
    TargetSpec,
    TrainingBatch,
)
import src.models.classical.trainer as classical_trainer
import src.models.deep_learning.lstm as lstm_trainer
from src.models.classical.trainer import (
    BoundedRegressionModel,
    CircularDirectionModel,
    _build_estimator,
    train_classical_model,
)
from src.models.forecast_bundle import (
    BUNDLE_ARTIFACT_KIND,
    BUNDLE_FORMAT_VERSION,
    BundleMember,
    ForecastBundle,
    load_bundle_artifact,
    save_bundle_artifact,
)


FEATURES = [
    "hour",
    "day",
    "day_of_week",
    "month",
    "weekend",
    "hour_sin",
    "hour_cos",
    "day_of_week_sin",
    "day_of_week_cos",
    "month_sin",
    "month_cos",
]


class SyntheticEstimator:
    classes_ = np.asarray([0, 1])

    def fit(self, _X, _y):
        return self

    def predict(self, X):
        hours = X["hour"].to_numpy(dtype=int) % 3
        return np.asarray([-5.0, 50.0, 105.0])[hours]

    def predict_proba(self, X):
        hours = X["hour"].to_numpy(dtype=int) % 3
        positive = np.asarray([0.2, 0.8, 0.2])[hours]
        return np.column_stack((1.0 - positive, positive))


class NonFiniteEstimator(SyntheticEstimator):
    def __init__(self, value):
        self.value = value

    def predict(self, X):
        return np.full(len(X), self.value)


class UnserializableEstimator(SyntheticEstimator):
    def __reduce__(self):
        raise TypeError("Synthetic estimator cannot be serialized")


class ReloadChangesBoundsModel(BoundedRegressionModel):
    def __setstate__(self, state):
        self.__dict__.update(state)
        self.maximum = 99.0


class SyntheticLSTMEstimator:
    def fit(self, X, y, **kwargs):
        return SimpleNamespace(history={"loss": [0.0]})

    def predict(self, sequences, verbose=0):
        hours = sequences[:, -1, 0].astype(int) % 3
        return np.asarray([-5.0, 50.0, 105.0])[hours].reshape(-1, 1)


class SyntheticIdentityScaler:
    def fit_transform(self, values):
        return values

    def transform(self, values):
        return values


def _mock_estimator(monkeypatch):
    monkeypatch.setattr(
        classical_trainer,
        "_build_estimator",
        lambda *_args, **_kwargs: SyntheticEstimator(),
    )


def _validation_frame(data):
    frame = data.validation.X.copy()
    frame.insert(0, "timestamp_utc", data.validation.timestamp_utc)
    return frame


def _make_features(timestamps: pd.Series) -> pd.DataFrame:
    """Create valid calendar features for the supplied UTC timestamps."""

    # Derive calendar values directly from the timestamps.
    hour = timestamps.dt.hour.to_numpy(dtype=float)
    day = timestamps.dt.day.to_numpy(dtype=float)
    day_of_week = timestamps.dt.day_of_week.to_numpy(dtype=float)
    month = timestamps.dt.month.to_numpy(dtype=float)

    # Build the approved calendar-only feature set.
    return pd.DataFrame({
        "hour": hour,
        "day": day,
        "day_of_week": day_of_week,
        "month": month,
        "weekend": (day_of_week >= 5).astype(float),
        "hour_sin": np.sin(2 * np.pi * hour / 24),
        "hour_cos": np.cos(2 * np.pi * hour / 24),
        "day_of_week_sin": np.sin(2 * np.pi * day_of_week / 7),
        "day_of_week_cos": np.cos(2 * np.pi * day_of_week / 7),
        "month_sin": np.sin(2 * np.pi * month / 12),
        "month_cos": np.cos(2 * np.pi * month / 12),
    })


def _make_batch(
    timestamps: pd.Series,
    target: np.ndarray,
) -> TrainingBatch:
    """Build a training batch with matching timestamps and targets."""

    # Keep timestamps in UTC and align the target index.
    timestamps = pd.Series(
        pd.to_datetime(timestamps, utc=True),
    ).reset_index(drop=True)

    # Construct the batch using approved calendar features.
    features = _make_features(timestamps)

    return TrainingBatch(
        timestamp_utc=timestamps,
        X=features,
        y=pd.Series(np.asarray(target, dtype=float)),
    )


def _make_data(
    target_name: str,
    train_target: np.ndarray,
    validation_target: np.ndarray,
    *,
    task: str = "regression",
    circular: bool = False,
    minimum: float | None = None,
    maximum: float | None = None,
) -> MetricTrainingData:
    """Create a small synthetic chronological metric dataset."""

    # Use separate chronological periods for training and validation.
    train_timestamps = pd.Series(
        pd.date_range(
            "2023-01-01",
            periods=len(train_target),
            freq="h",
            tz="UTC",
        )
    )
    validation_timestamps = pd.Series(
        pd.date_range(
            "2024-01-01",
            periods=len(validation_target),
            freq="h",
            tz="UTC",
        )
    )

    # Build the target specification.
    spec = TargetSpec(
        source_dataset="weather",
        source_column="synthetic_source",
        target_column=target_name,
        unit="degrees" if circular else "synthetic",
        task=task,
        feature_policy="weather",
        circular=circular,
        minimum=minimum,
        maximum=maximum,
    )

    # Construct split counts for the synthetic dataset.
    counts = SplitCounts(
        source_observations=len(train_target) + len(validation_target),
        eligible_t24_targets=len(train_target) + len(validation_target),
        training_rows=len(train_target),
        validation_rows=len(validation_target),
        embargo_rows=0,
        training_missing_targets=0,
        validation_missing_targets=0,
        targets_entering_2025=0,
    )

    return MetricTrainingData(
        name=target_name,
        spec=spec,
        train=_make_batch(train_timestamps, train_target),
        validation=_make_batch(validation_timestamps, validation_target),
        counts=counts,
    )


def test_ridge_trainer_handles_ordinary_regression():
    """Ordinary regression should return finite predictions and metrics."""

    # Create a synthetic temperature-like target.
    train_target = np.linspace(5.0, 15.0, 240)
    validation_target = np.linspace(6.0, 14.0, 120)

    data = _make_data(
        "target_temperature_t24_c",
        train_target,
        validation_target,
        minimum=-90.0,
        maximum=60.0,
    )

    # Fit and evaluate Ridge using the chronological split.
    result = train_classical_model(data, "ridge")

    assert result.target_name == "target_temperature_t24_c"
    assert len(result.validation_predictions) == len(validation_target)
    assert np.isfinite(result.validation_predictions).all()
    assert set(result.metrics) == {"rmse", "mae", "r2"}


def test_circular_ridge_trains_two_component_models():
    """Wind direction should use separate sine and cosine estimators."""

    # Create a target that crosses the 360-degree boundary.
    train_target = np.mod(np.linspace(330.0, 390.0, 240), 360.0)
    validation_target = np.mod(
        np.linspace(350.0, 410.0, 120),
        360.0,
    )

    data = _make_data(
        "target_wind_direction_t24_deg",
        train_target,
        validation_target,
        circular=True,
    )

    # Fit the circular Ridge model.
    result = train_classical_model(data, "ridge")

    assert isinstance(result.model, CircularDirectionModel)
    assert len(result.validation_predictions) == len(validation_target)
    assert np.isfinite(result.validation_predictions).all()

    # All reconstructed angles must be in the normalized range.
    assert np.all(result.validation_predictions >= 0.0)
    assert np.all(result.validation_predictions < 360.0)

    # Circular evaluation must return angular error metrics.
    assert set(result.metrics) == {
        "circular_mae_deg",
        "circular_rmse_deg",
    }


def test_circular_random_forest_trains_two_component_models():
    """Random Forest wind direction should also use circular components."""

    # Create deterministic direction values for both chronological splits.
    train_target = np.mod(
        np.arange(240, dtype=float) * 7.0,
        360.0,
    )
    validation_target = np.mod(
        np.arange(120, dtype=float) * 9.0,
        360.0,
    )

    data = _make_data(
        "target_wind_direction_t24_deg",
        train_target,
        validation_target,
        circular=True,
    )

    # Fit the circular Random Forest model.
    result = train_classical_model(data, "random_forest")

    assert isinstance(result.model, CircularDirectionModel)
    assert len(result.validation_predictions) == len(validation_target)
    assert np.isfinite(result.validation_predictions).all()
    assert np.all(result.validation_predictions >= 0.0)
    assert np.all(result.validation_predictions < 360.0)


def test_logistic_trainer_returns_probability_metrics():
    """Rain classification should return probabilities and classification metrics."""

    # Create a balanced binary target for a small synthetic example.
    train_target = np.tile([0.0, 1.0], 120)
    validation_target = np.tile([0.0, 1.0], 60)

    data = _make_data(
        "rain_event_t24",
        train_target,
        validation_target,
        task="classification",
    )

    # Fit the logistic classifier.
    result = train_classical_model(data, "logistic_regression")

    assert len(result.validation_predictions) == len(validation_target)
    assert np.isfinite(result.validation_predictions).all()
    assert np.all(result.validation_predictions >= 0.0)
    assert np.all(result.validation_predictions <= 1.0)

    # Check probability and classification evaluation fields.
    assert {
        "brier_score",
        "log_loss",
        "roc_auc",
        "pr_auc",
        "threshold",
        "accuracy",
        "balanced_accuracy",
        "precision",
        "recall",
        "f1",
        "confusion_matrix",
    } == set(result.metrics)


def test_trainer_rejects_unsupported_model_for_classification():
    """A regression-only estimator must not be used for classification."""

    # Build a valid binary classification dataset.
    train_target = np.tile([0.0, 1.0], 60)
    validation_target = np.tile([0.0, 1.0], 30)

    data = _make_data(
        "rain_event_t24",
        train_target,
        validation_target,
        task="classification",
    )

    # Ridge is not a supported classification estimator.
    with pytest.raises(ValueError, match="not supported"):
        train_classical_model(data, "ridge")


def test_controlled_random_forest_job_override_preserves_legacy_default():
    legacy = _build_estimator("random_forest", "regression")
    controlled = _build_estimator(
        "random_forest",
        "regression",
        random_forest_n_jobs=1,
    )
    assert legacy.n_jobs == -1
    assert controlled.n_jobs == 1


def test_hist_gradient_boosting_is_supported_for_classification():
    """HistGradientBoosting must expose probabilities for rain classification."""

    model = _build_estimator(
        "hist_gradient_boosting",
        "classification",
    )

    assert hasattr(model, "predict_proba")


def _humidity_bundle(model, metrics, model_family="ridge"):
    spec = METRIC_SPECS["humidity"]
    members = {
        horizon: BundleMember(
            horizon=horizon,
            target_column=spec.target_name(horizon),
            model_family=model_family,
            model=model,
            task=spec.task,
            feature_policy=spec.feature_policy,
            circular=spec.circular,
            minimum=spec.minimum,
            maximum=spec.maximum,
            validation_metrics=metrics,
            baseline_metrics={"rmse": 1.0},
            promoted=True,
            operationally_eligible=True,
        )
        for horizon in HORIZONS
    }
    return ForecastBundle(
        metric="humidity",
        members=members,
        bundle_version=1,
        metadata={
            "artifact_kind": BUNDLE_ARTIFACT_KIND,
            "bundle_format_version": BUNDLE_FORMAT_VERSION,
            "metric": "humidity",
            "unit": spec.unit,
            "horizons": list(HORIZONS),
            "feature_policy_version": "calendar_v1",
            "input_features": FEATURES,
            "bundle_eligible": True,
            "members": {},
        },
    )


def test_bounded_regression_matches_direct_bundle_and_in_memory_reload(monkeypatch):
    _mock_estimator(monkeypatch)
    data = _make_data(
        "target_humidity_t01_pct",
        np.asarray([10.0, 20.0, 30.0]),
        np.asarray([0.0, 50.0, 100.0]),
        minimum=0.0,
        maximum=100.0,
    )
    result = train_classical_model(data, "ridge")
    frame = _validation_frame(data)
    expected = np.asarray([0.0, 50.0, 100.0])
    np.testing.assert_array_equal(result.validation_predictions, expected)
    np.testing.assert_array_equal(result.model.predict(frame), expected)

    bundle = _humidity_bundle(result.model, result.metrics)
    buffer = BytesIO()
    joblib.dump((result.model, bundle), buffer)
    buffer.seek(0)
    reloaded_model, reloaded_bundle = joblib.load(buffer)
    np.testing.assert_array_equal(reloaded_model.predict(frame), expected)
    for origin, value in zip(data.validation.timestamp_utc, expected, strict=True):
        np.testing.assert_array_equal(bundle.predict(origin), np.full(24, value))
        np.testing.assert_array_equal(
            reloaded_bundle.predict(origin), np.full(24, value)
        )


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_bounded_regression_rejects_nonfinite_before_clipping(
    monkeypatch, value,
):
    data = _make_data(
        "target_humidity_t01_pct",
        np.asarray([10.0, 20.0, 30.0]),
        np.asarray([0.0, 50.0, 100.0]),
        minimum=0.0,
        maximum=100.0,
    )
    model = BoundedRegressionModel(
        NonFiniteEstimator(value), "weather", FEATURES, 0.0, 100.0,
    )
    with pytest.raises(ValueError, match="predictions must be finite"):
        model.predict(_validation_frame(data))
    with pytest.raises(ValueError, match="predictions must be finite"):
        _humidity_bundle(model, {}).predict(data.validation.timestamp_utc.iloc[0])

    monkeypatch.setattr(
        classical_trainer,
        "_build_estimator",
        lambda *_args, **_kwargs: NonFiniteEstimator(value),
    )
    with pytest.raises(ValueError, match="predictions must be finite"):
        train_classical_model(data, "ridge")


def test_bounded_regression_bundle_artifact_save_load_parity(monkeypatch, tmp_path):
    _mock_estimator(monkeypatch)
    data = _make_data(
        "target_humidity_t01_pct",
        np.asarray([10.0, 20.0, 30.0]),
        np.asarray([0.0, 50.0, 100.0]),
        minimum=0.0,
        maximum=100.0,
    )
    result = train_classical_model(data, "ridge")
    bundle = _humidity_bundle(result.model, result.metrics)
    saved = save_bundle_artifact(bundle, tmp_path / "synthetic-bundle")
    loaded, _ = load_bundle_artifact(saved, require_bounded_inference=True)
    np.testing.assert_array_equal(
        loaded.members[1].model.predict(_validation_frame(data)),
        result.validation_predictions,
    )
    for origin, value in zip(
        data.validation.timestamp_utc, result.validation_predictions, strict=True,
    ):
        np.testing.assert_array_equal(bundle.predict(origin), np.full(24, value))
        np.testing.assert_array_equal(loaded.predict(origin), np.full(24, value))

    for value in (np.nan, np.inf, -np.inf):
        for candidate in (bundle, loaded):
            candidate.members[1].model._estimator = NonFiniteEstimator(value)
            with pytest.raises(ValueError, match="predictions must be finite"):
                candidate.predict(data.validation.timestamp_utc.iloc[0])


def _promotion_inputs():
    target = "target_humidity_t24_pct"
    data = _make_data(
        target,
        np.asarray([10.0, 20.0, 30.0]),
        np.asarray([0.0, 50.0, 100.0]),
        minimum=0.0,
        maximum=100.0,
    )
    metadata = {
        "target_name": target,
        "target_column": target,
        "task": "regression",
        "circular": False,
        "minimum": 0.0,
        "maximum": 100.0,
    }
    return target, data, metadata


@pytest.mark.parametrize("failure", [
    "legacy", "bounds", "metadata", "metadata_roundtrip",
    "serialization", "reload_bounds", "predictions",
])
def test_promotion_preflight_rejects_invalid_model_without_writes(tmp_path, failure):
    target, data, metadata = _promotion_inputs()
    model = BoundedRegressionModel(
        SyntheticEstimator(), "weather", FEATURES, 0.0, 100.0,
    )
    expected = np.asarray([0.0, 50.0, 100.0])
    if failure == "legacy":
        model = GuardedForecastModel(SyntheticEstimator(), "weather", FEATURES)
        error, message = ValueError, "supported prediction wrapper"
    elif failure == "bounds":
        model.maximum = 99.0
        error, message = ValueError, "bounds do not match"
    elif failure == "metadata":
        metadata["extra"] = float("nan")
        error, message = ValueError, "JSON compliant"
    elif failure == "metadata_roundtrip":
        metadata["extra"] = (1, 2)
        error, message = ValueError, "JSON round trip"
    elif failure == "serialization":
        model._estimator = UnserializableEstimator()
        error, message = TypeError, "cannot be serialized"
    elif failure == "reload_bounds":
        model = ReloadChangesBoundsModel(
            SyntheticEstimator(), "weather", FEATURES, 0.0, 100.0,
        )
        error, message = ValueError, "bounds do not match"
    else:
        expected = np.asarray([1.0, 2.0, 3.0])
        error, message = ValueError, "Prediction-equivalence check failed"

    root = tmp_path / "not-created"
    with pytest.raises(error, match=message):
        artifact_runner.save_promoted_artifact(
            target, "synthetic", model, metadata, root, data, expected, None,
        )
    assert not root.exists()


def test_promotion_preflight_preserves_valid_synthetic_artifact(tmp_path):
    target, data, metadata = _promotion_inputs()
    model = BoundedRegressionModel(
        SyntheticEstimator(), "weather", FEATURES, 0.0, 100.0,
    )
    saved = artifact_runner.save_promoted_artifact(
        target, "synthetic", model, metadata, tmp_path,
        data, np.asarray([0.0, 50.0, 100.0]), None,
    )
    reloaded, actual_metadata = artifact_runner.load_model_artifact(saved)
    assert actual_metadata == metadata
    np.testing.assert_array_equal(
        reloaded.predict(_validation_frame(data)), [0.0, 50.0, 100.0],
    )


def test_promoted_model_manifest_preserves_baseline_evidence(tmp_path):
    target, data, _ = _promotion_inputs()
    selection = SelectionResult(
        primary_metric="rmse", baseline_metrics={"rmse": 1.0},
        candidate_metrics={"ridge": {"rmse": 0.0}}, best_candidate="ridge",
        best_score=0.0, baseline_score=1.0, promoted=True,
        validation_rows=3, compared_rows=3, excluded_baseline_rows=0,
        baseline_context="retrospective", baseline_version="legacy_v1",
    )
    metadata = artifact_runner.build_artifact_metadata(
        target, "ridge", data, selection, selection.candidate_metrics["ridge"],
    )
    model = BoundedRegressionModel(
        SyntheticEstimator(), "weather", FEATURES, 0.0, 100.0,
    )
    saved = artifact_runner.save_promoted_artifact(
        target, "ridge", model, metadata, tmp_path, data,
        np.asarray([0.0, 50.0, 100.0]), None,
    )
    _, reloaded = artifact_runner.load_model_artifact(saved)
    assert reloaded["baseline_metrics"] == {"rmse": 1.0}
    assert reloaded["baseline_context"] == "retrospective"
    assert reloaded["baseline_version"] == "legacy_v1"


@pytest.mark.parametrize("pathway", ["classification", "circular", "unbounded"])
def test_promotion_preflight_accepts_other_synthetic_pathways(
    tmp_path, monkeypatch, pathway,
):
    if pathway == "classification":
        target = "rain_event_t24"
        data = _make_data(
            target, np.asarray([0.0, 1.0, 0.0]), np.asarray([0.0, 1.0, 0.0]),
            task="classification", minimum=0.0, maximum=1.0,
        )
        model = GuardedForecastModel(SyntheticEstimator(), "weather", FEATURES)
        expected = np.asarray([0.2, 0.8, 0.2])
    elif pathway == "circular":
        target = "target_wind_direction_t24_deg"
        data = _make_data(
            target, np.asarray([10.0, 20.0, 30.0]), np.asarray([0.0, 45.0, 90.0]),
            circular=True, minimum=0.0, maximum=360.0,
        )
        model = CircularDirectionModel(
            GuardedForecastModel(SyntheticEstimator(), "weather", FEATURES),
            GuardedForecastModel(SyntheticEstimator(), "weather", FEATURES),
        )
        expected = np.asarray([225.0, 45.0, 45.0])
    else:
        target = "synthetic_unbounded"
        data = _make_data(
            target, np.asarray([10.0, 20.0, 30.0]), np.asarray([0.0, 50.0, 100.0]),
        )
        monkeypatch.setattr(
            artifact_runner, "TARGET_SPECS",
            {**artifact_runner.TARGET_SPECS, target: data.spec},
        )
        model = GuardedForecastModel(SyntheticEstimator(), "weather", FEATURES)
        expected = np.asarray([-5.0, 50.0, 105.0])

    metadata = {
        "target_name": target,
        "target_column": target,
        "task": data.spec.task,
        "circular": data.spec.circular,
        "minimum": data.spec.minimum,
        "maximum": data.spec.maximum,
    }
    saved = artifact_runner.save_promoted_artifact(
        target, "synthetic", model, metadata, tmp_path, data, expected, None,
    )
    reloaded, _ = artifact_runner.load_model_artifact(saved)
    actual = (
        reloaded.predict_proba(_validation_frame(data))[:, 1]
        if pathway == "classification"
        else reloaded.predict(_validation_frame(data))
    )
    np.testing.assert_allclose(actual, expected)


def test_lstm_bounded_validation_direct_bundle_and_artifact_parity(
    monkeypatch, tmp_path,
):
    keras = SimpleNamespace(
        utils=SimpleNamespace(set_random_seed=lambda seed: None),
        callbacks=SimpleNamespace(EarlyStopping=lambda **kwargs: None),
    )
    monkeypatch.setitem(sys.modules, "tensorflow", SimpleNamespace(keras=keras))
    monkeypatch.setattr(lstm_trainer, "StandardScaler", SyntheticIdentityScaler)
    monkeypatch.setattr(
        lstm_trainer, "_build_model", lambda *_args: SyntheticLSTMEstimator(),
    )
    data = _make_data(
        "target_humidity_t01_pct",
        np.linspace(10.0, 30.0, 48),
        np.asarray([0.0, 50.0, 100.0]),
        minimum=0.0,
        maximum=100.0,
    )
    result = lstm_trainer.train_lstm_model(data, epochs=1)
    expected = np.asarray([0.0, 50.0, 100.0])
    np.testing.assert_array_equal(result.validation_predictions, expected)

    origins = data.validation.timestamp_utc
    timestamps = pd.Series(pd.date_range(
        start=origins.iloc[0] - pd.Timedelta(hours=23),
        end=origins.iloc[-1],
        freq="h",
    ))
    frame = _make_features(timestamps)
    frame.insert(0, "timestamp_utc", timestamps)
    np.testing.assert_array_equal(result.model.predict(frame), expected)

    bundle = _humidity_bundle(result.model, result.metrics, model_family="lstm")
    saved = save_bundle_artifact(bundle, tmp_path / "synthetic-lstm-bundle")
    loaded, _ = load_bundle_artifact(saved, require_bounded_inference=True)
    np.testing.assert_array_equal(loaded.members[1].model.predict(frame), expected)
    for origin, value in zip(origins, expected, strict=True):
        np.testing.assert_array_equal(bundle.predict(origin), np.full(24, value))
        np.testing.assert_array_equal(loaded.predict(origin), np.full(24, value))


@pytest.mark.parametrize(
    ("minimum", "maximum", "expected"),
    [
        (0.0, None, [0.0, 50.0, 105.0]),
        (None, 100.0, [-5.0, 50.0, 100.0]),
        (None, None, [-5.0, 50.0, 105.0]),
    ],
)
def test_regression_inference_respects_only_configured_bounds(
    monkeypatch, minimum, maximum, expected,
):
    _mock_estimator(monkeypatch)
    data = _make_data(
        "synthetic",
        np.asarray([1.0, 2.0, 3.0]),
        np.asarray([0.0, 50.0, 100.0]),
        minimum=minimum,
        maximum=maximum,
    )
    result = train_classical_model(data, "ridge")
    np.testing.assert_array_equal(result.validation_predictions, expected)
    np.testing.assert_array_equal(
        result.model.predict(_validation_frame(data)), expected
    )
    if minimum is None and maximum is None:
        assert type(result.model) is GuardedForecastModel


def test_classification_prediction_behavior_is_unchanged(monkeypatch):
    _mock_estimator(monkeypatch)
    data = _make_data(
        "rain_event_t01",
        np.asarray([0.0, 1.0, 0.0]),
        np.asarray([0.0, 1.0, 0.0]),
        task="classification",
        minimum=0.0,
        maximum=1.0,
    )
    result = train_classical_model(data, "logistic_regression")
    frame = _validation_frame(data)
    assert type(result.model) is GuardedForecastModel
    np.testing.assert_allclose(result.validation_predictions, [0.2, 0.8, 0.2])
    np.testing.assert_array_equal(
        result.model.predict(frame), [-5.0, 50.0, 105.0]
    )
    np.testing.assert_allclose(
        result.model.predict_proba(frame)[:, 1], result.validation_predictions
    )
