import sys
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from src.features.forecast_feature_policy import (
    FEATURE_POLICIES,
    prepare_forecast_features,
)
from src.features.multihorizon_contract import target_spec
from src.features.training_adapter import (
    HorizonMetricTrainingData,
    HorizonTrainingBatch,
    SplitCounts,
)
from src.models.classical.trainer import train_classical_model
from src.models.deep_learning import lstm
from src.models.statistical import trainer as statistical


FEATURES = tuple(FEATURE_POLICIES["weather"])


def _horizon_data(lead=1, task="regression", metric="temperature"):
    spec = target_spec(metric, lead)
    train_times = pd.Series(pd.date_range(
        "2023-01-01", periods=120, freq="h", tz="UTC"
    ))
    validation_times = pd.Series(pd.date_range(
        "2024-01-01", periods=12, freq="h", tz="UTC"
    ))
    train_y = (
        pd.Series(np.tile([0.0, 1.0], 60))
        if task == "classification"
        else pd.Series(np.arange(120, dtype=float))
    )
    validation_y = (
        pd.Series(np.tile([0.0, 1.0], 6))
        if task == "classification"
        else pd.Series(np.arange(12, dtype=float) + 200)
    )
    train_features = prepare_forecast_features(
        pd.DataFrame({"timestamp_utc": train_times}),
        spec.feature_policy,
        FEATURES,
    )
    validation_features = prepare_forecast_features(
        pd.DataFrame({"timestamp_utc": validation_times}),
        spec.feature_policy,
        FEATURES,
    )
    train = HorizonTrainingBatch(
        timestamp_utc=train_times,
        target_timestamp_utc=train_times + pd.Timedelta(hours=lead),
        X=train_features,
        y=train_y,
    )
    validation = HorizonTrainingBatch(
        timestamp_utc=validation_times,
        target_timestamp_utc=validation_times + pd.Timedelta(hours=lead),
        X=validation_features,
        y=validation_y,
    )
    return HorizonMetricTrainingData(
        name=spec.target_column,
        spec=spec,
        train=train,
        validation=validation,
        counts=SplitCounts(132, 132, 120, 12, 0, 0, 0, 0),
    )


def test_classical_trainer_accepts_horizon_batch():
    data = _horizon_data(lead=7)
    result = train_classical_model(data, "ridge")
    assert result.target_name == "target_temperature_t07_c"
    assert result.validation_predictions.shape == (12,)


def test_classical_rain_returns_probabilities():
    data = _horizon_data(
        lead=3,
        task="classification",
        metric="rain_probability",
    )
    result = train_classical_model(data, "logistic_regression")
    assert result.validation_predictions.shape == (12,)
    assert ((result.validation_predictions >= 0.0)
            & (result.validation_predictions <= 1.0)).all()


def test_sarimax_path_selects_requested_horizon(monkeypatch):
    calls = []

    class FakeFilteredResults:
        def get_prediction(self, *, start, end, dynamic):
            calls.append((start, end, dynamic))
            return SimpleNamespace(
                predicted_mean=np.arange(start, start + 24, dtype=float)
            )

    class FakeSarimax:
        def __init__(self, values, **kwargs):
            self.values = values

        def filter(self, params):
            return FakeFilteredResults()

    monkeypatch.setattr(statistical, "SARIMAX", FakeSarimax)
    predictions = statistical._rolling_origin_predictions(
        SimpleNamespace(params=np.asarray([1.0])),
        np.arange(100, dtype=float),
        np.asarray([10, 30]),
        order=(1, 0, 1),
        seasonal_order=(0, 0, 0, 0),
        trend="c",
        horizon=3,
    )
    np.testing.assert_array_equal(predictions, [13.0, 33.0])
    assert calls == [(11, 34, 0), (31, 54, 0)]


def test_sarimax_legacy_default_still_selects_horizon_24(monkeypatch):
    class FakeFilteredResults:
        def get_prediction(self, *, start, end, dynamic):
            return SimpleNamespace(
                predicted_mean=np.arange(start, end + 1, dtype=float)
            )

    class FakeSarimax:
        def __init__(self, values, **kwargs):
            pass

        def filter(self, params):
            return FakeFilteredResults()

    monkeypatch.setattr(statistical, "SARIMAX", FakeSarimax)
    predictions = statistical._rolling_origin_predictions(
        SimpleNamespace(params=np.asarray([1.0])),
        np.arange(100, dtype=float),
        np.asarray([10]),
        order=(1, 0, 1),
        seasonal_order=(0, 0, 0, 0),
        trend="c",
    )
    np.testing.assert_array_equal(predictions, [34.0])


def test_internal_lstm_split_is_chronological_with_2023_only():
    times = pd.date_range(
        "2023-01-01T00:00:00Z",
        "2023-12-30T23:00:00Z",
        freq="h",
        tz="UTC",
    )
    fit, early = lstm._internal_lstm_split(times, sequence_length=24)
    assert fit[0] == times[0]
    assert fit[-1] < early[0]
    assert early[-1] == times[-1]
    assert fit[-1].year == 2023
    assert early[0].year == 2023


def test_isolated_lstm_uses_2023_early_stopping_not_2024(monkeypatch):
    captured = {}
    stages = []

    class FakeModel:
        def fit(self, X, y, **kwargs):
            captured["fit_rows"] = len(X)
            captured["early_rows"] = len(kwargs["validation_data"][0])
            captured["validation_data"] = kwargs["validation_data"]
            return SimpleNamespace(history={"loss": [1.0, 0.5]})

        def predict(self, sequences, verbose=0):
            return np.zeros((len(sequences), 1), dtype=float)

    fake_keras = SimpleNamespace(
        utils=SimpleNamespace(set_random_seed=lambda seed: None),
        callbacks=SimpleNamespace(
            EarlyStopping=lambda **kwargs: SimpleNamespace(**kwargs)
        ),
    )
    monkeypatch.setitem(
        sys.modules,
        "tensorflow",
        SimpleNamespace(keras=fake_keras),
    )
    monkeypatch.setattr(lstm, "_build_model", lambda *args: FakeModel())

    times = pd.date_range(
        "2023-01-01T00:00:00Z",
        "2023-12-30T23:00:00Z",
        freq="h",
        tz="UTC",
    )
    validation = pd.date_range(
        "2024-01-01", periods=48, freq="h", tz="UTC"
    )
    spec = target_spec("temperature", 1)
    frame_features = prepare_forecast_features(
        pd.DataFrame({"timestamp_utc": times}),
        spec.feature_policy,
        FEATURES,
    )
    validation_features = prepare_forecast_features(
        pd.DataFrame({"timestamp_utc": validation}),
        spec.feature_policy,
        FEATURES,
    )
    data = HorizonMetricTrainingData(
        name=spec.target_column,
        spec=spec,
        train=HorizonTrainingBatch(
            timestamp_utc=pd.Series(times),
            target_timestamp_utc=pd.Series(times)
            + pd.Timedelta(hours=1),
            X=frame_features,
            y=pd.Series(np.arange(len(times), dtype=float)),
        ),
        validation=HorizonTrainingBatch(
            timestamp_utc=pd.Series(validation),
            target_timestamp_utc=pd.Series(validation)
            + pd.Timedelta(hours=1),
            X=validation_features,
            y=pd.Series(np.arange(len(validation), dtype=float)),
        ),
        counts=SplitCounts(
            len(times) + len(validation),
            len(times) + len(validation),
            len(times),
            len(validation),
            24,
            0,
            0,
            0,
        ),
    )

    result = lstm.train_lstm_model(
        data,
        sequence_length=24,
        epochs=2,
        batch_size=64,
        isolate_early_stopping=True,
        progress=stages.append,
    )

    assert captured["early_rows"] > 0
    assert captured["fit_rows"] < len(times)
    assert result.fit_end_utc.startswith("2023-")
    assert result.early_stopping_start_utc.startswith("2023-")
    assert result.early_stopping_end_utc.startswith("2023-")
    assert result.validation_start_utc.startswith("2024-")
    assert result.validation_end_utc.startswith("2024-")
    assert stages == [
        "tensorflow_import_complete",
        "lstm_model_construction_complete",
        "lstm_fitting_start",
        "lstm_fitting_complete",
        "lstm_prediction_start",
        "lstm_prediction_complete",
    ]
