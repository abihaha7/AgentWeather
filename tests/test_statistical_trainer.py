
"""Tests for AgentWeather statistical SARIMAX training."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

import src.models.statistical.trainer as trainer
from src.features.multihorizon_contract import HORIZONS
from src.features.training_adapter import (
    assemble_horizon_training_data,
    load_training_sources,
)
from tests.test_classical_trainer import _make_data


def _make_sources(data, *, missing_timestamp=None):
    """Build a continuous synthetic source timeline for SARIMAX tests."""

    # Include the final validation target hour in the source timeline.
    start = pd.Timestamp("2023-01-01", tz="UTC")
    end = (
        pd.Timestamp(data.validation.timestamp_utc.max())
        + pd.Timedelta(hours=24)
    )

    timestamps = pd.date_range(start, end, freq="h")

    # Use a deterministic observed series.
    values = 10.0 + np.sin(np.arange(len(timestamps)) / 24.0)

    frame = pd.DataFrame({
        "timestamp_utc": timestamps,
        "synthetic_source": values,
    })

    # Preserve missing observations rather than imputing them.
    if missing_timestamp is not None:
        frame.loc[
            frame["timestamp_utc"] == missing_timestamp,
            "synthetic_source",
        ] = np.nan

    return SimpleNamespace(weather=frame)


def test_load_observed_series_preserves_missing_values():
    """Missing source observations must remain missing."""

    # Create a short source timeline with one missing observation.
    timestamps = pd.date_range(
        "2024-01-01",
        periods=5,
        freq="h",
        tz="UTC",
    )

    sources = SimpleNamespace(
        weather=pd.DataFrame({
            "timestamp_utc": timestamps,
            "synthetic_source": [1.0, 2.0, np.nan, 4.0, 5.0],
        })
    )

    data = _make_data(
        "target_temperature_t24_c",
        np.linspace(1.0, 5.0, 120),
        np.linspace(2.0, 6.0, 5),
    )

    # Load the original observations without filling the missing value.
    observed = trainer._load_observed_series(sources, data)

    assert len(observed) == 5
    assert observed.isna().sum() == 1
    assert np.isnan(observed.iloc[2])


def test_load_observed_series_reindexes_missing_hours():
    """Missing timestamps must be inserted as NaN, not interpolated."""

    # Leave a one-hour gap in the original source timestamps.
    timestamps = pd.to_datetime([
        "2024-01-01 00:00:00+00:00",
        "2024-01-01 01:00:00+00:00",
        "2024-01-01 03:00:00+00:00",
    ])

    sources = SimpleNamespace(
        weather=pd.DataFrame({
            "timestamp_utc": timestamps,
            "synthetic_source": [1.0, 2.0, 4.0],
        })
    )

    data = _make_data(
        "target_temperature_t24_c",
        np.linspace(1.0, 5.0, 120),
        np.linspace(2.0, 6.0, 5),
    )

    # The absent 02:00 hour should be represented as NaN.
    observed = trainer._load_observed_series(sources, data)

    assert len(observed) == 4
    assert observed.index.is_monotonic_increasing
    assert observed.index.freq == pd.tseries.frequencies.to_offset("h")
    assert np.isnan(observed.loc["2024-01-01 02:00:00+00:00"])


def test_rolling_origin_uses_exact_t_plus_24_forecast(monkeypatch):
    """Each forecast must start after its origin and end at t+24."""

    # Record the requested forecast boundaries.
    calls = []

    class FakeFilteredResults:
        def get_prediction(self, *, start, end, dynamic):
            calls.append((start, end, dynamic))

            # Return distinguishable predictions for every forecast step.
            return SimpleNamespace(
                predicted_mean=np.arange(start, end + 1, dtype=float)
            )

    class FakeSarimax:
        def __init__(self, values, **kwargs):
            self.values = values

        def filter(self, params):
            return FakeFilteredResults()

    monkeypatch.setattr(trainer, "SARIMAX", FakeSarimax)

    # Use a source timeline long enough for both 24-hour horizons.
    values = np.arange(100, dtype=float)
    origins = np.array([10, 30])

    predictions = trainer._rolling_origin_predictions(
        fitted_model=SimpleNamespace(params=np.array([1.0])),
        combined_values=values,
        origin_positions=origins,
        order=(1, 0, 1),
        seasonal_order=(0, 0, 0, 0),
        trend="c",
    )

    assert calls == [
        (11, 34, 0),
        (31, 54, 0),
    ]

    # The final value in each 24-step forecast is the t+24 prediction.
    np.testing.assert_array_equal(predictions, [34.0, 54.0])


def test_rolling_origin_rejects_incomplete_horizon(monkeypatch):
    """A forecast must not extend beyond the available source timeline."""

    class FakeSarimax:
        def __init__(self, values, **kwargs):
            pass

        def filter(self, params):
            return SimpleNamespace()

    monkeypatch.setattr(trainer, "SARIMAX", FakeSarimax)

    # Origin 80 has no complete t+24 horizon in a 100-row timeline.
    with pytest.raises(ValueError, match="complete t\\+24 horizon"):
        trainer._rolling_origin_predictions(
            fitted_model=SimpleNamespace(params=np.array([1.0])),
            combined_values=np.arange(100, dtype=float),
            origin_positions=np.array([80]),
            order=(1, 0, 1),
            seasonal_order=(0, 0, 0, 0),
            trend="c",
        )


def test_ordinary_regression_trains_and_applies_target_bounds(monkeypatch):
    """Ordinary regression should return finite bounded predictions."""

    # Create a small chronological synthetic regression dataset.
    data = _make_data(
        "target_humidity_t24_pct",
        np.linspace(5.0, 15.0, 120),
        np.linspace(6.0, 14.0, 5),
        minimum=0.0,
        maximum=10.0,
    )
    sources = _make_sources(data)

    # Avoid expensive SARIMAX fitting in this unit test.
    monkeypatch.setattr(
        trainer,
        "_fit_sarimax",
        Mock(return_value=SimpleNamespace(params=np.array([1.0]))),
    )

    monkeypatch.setattr(
        trainer,
        "_rolling_origin_predictions",
        Mock(return_value=np.array([-2.0, 2.0, 5.0, 12.0, 15.0])),
    )

    result = trainer.train_sarimax_model(data, sources=sources)

    assert result.target_name == data.name
    assert result.model_name == "sarimax"
    assert len(result.validation_predictions) == 5
    assert np.isfinite(result.validation_predictions).all()

    # Predictions must respect the adapter's configured bounds.
    np.testing.assert_array_equal(
        result.validation_predictions,
        [0.0, 2.0, 5.0, 10.0, 10.0],
    )

    assert set(result.metrics) == {"rmse", "mae", "r2"}
    assert result.model.training_history.index[-1] == (
        pd.Timestamp(data.train.timestamp_utc.max())
        + pd.Timedelta(hours=24)
    )


def test_non_temperature_sarimax_restores_t_plus_24_training_history(
    monkeypatch,
):
    data = _make_data(
        "target_humidity_t24_pct",
        np.linspace(5.0, 15.0, 120),
        np.linspace(6.0, 14.0, 5),
    )
    sources = _make_sources(data)
    captured = []

    def capture_fit(values, **kwargs):
        captured.append(np.asarray(values, dtype=float))
        return SimpleNamespace(params=np.asarray([1.0]))

    monkeypatch.setattr(trainer, "_fit_sarimax", capture_fit)
    monkeypatch.setattr(
        trainer,
        "_rolling_origin_predictions",
        lambda *args, **kwargs: np.zeros(len(data.validation.y)),
    )

    result = trainer.train_sarimax_model(data, sources=sources)

    expected_end = (
        pd.Timestamp(data.train.timestamp_utc.max())
        + pd.Timedelta(hours=24)
    )
    assert result.model.training_history.index[-1] == expected_end
    assert len(captured) == 1
    assert len(captured[0]) == len(result.model.training_history)


def test_temperature_horizons_fit_exactly_through_december_30(monkeypatch):
    sources = load_training_sources()
    captured_histories = []

    def capture_fit(values, **kwargs):
        captured_histories.append(np.asarray(values, dtype=float))
        return SimpleNamespace(params=np.asarray([1.0]))

    monkeypatch.setattr(trainer, "_fit_sarimax", capture_fit)
    monkeypatch.setattr(
        trainer,
        "_rolling_origin_predictions",
        lambda *args, **kwargs: np.zeros(8760),
    )

    for horizon in HORIZONS:
        data = assemble_horizon_training_data(
            sources,
            f"target_temperature_t{horizon:02d}_c",
        )
        before = len(captured_histories)
        result = trainer.train_sarimax_model(data, sources=sources)
        assert len(captured_histories) == before + 1
        history = result.model.training_history
        assert len(history) == 8736
        assert history.index[0] == pd.Timestamp("2023-01-01T00:00:00Z")
        assert history.index[-1] == pd.Timestamp(
            "2023-12-30T23:00:00Z"
        )
        assert history.index.is_unique
        assert history.index.is_monotonic_increasing
        assert (
            history.index[1:] - history.index[:-1]
            == pd.Timedelta(hours=1)
        ).all()
        assert not (history.index.date == pd.Timestamp(
            "2023-12-31"
        ).date()).any()
        assert len(captured_histories[-1]) == 8736


def test_sarimax_rejects_temperature_fit_endpoint_after_december_30(
    monkeypatch,
):
    sources = load_training_sources()
    data = assemble_horizon_training_data(
        sources,
        "target_temperature_t24_c",
    )
    fit = Mock()
    monkeypatch.setattr(trainer, "_fit_sarimax", fit)

    with pytest.raises(ValueError, match="cannot extend|must end"):
        trainer.train_sarimax_model(
            data,
            sources=sources,
            fit_end_utc=pd.Timestamp("2023-12-31T23:00:00Z"),
        )
    fit.assert_not_called()


def _valid_temperature_history():
    index = pd.date_range(
        "2023-01-01T00:00:00Z",
        "2023-12-30T23:00:00Z",
        freq="h",
        tz="UTC",
        name="timestamp_utc",
    )
    return pd.Series(
        np.arange(len(index), dtype=float),
        index=index,
        name="era5_temperature_2m_c",
    )


def test_temperature_training_history_accepts_exact_window():
    history = _valid_temperature_history()

    validated = trainer.validate_temperature_training_history(history)

    assert validated is not history
    assert validated.index.equals(history.index)
    assert validated.to_numpy() is not history.to_numpy()
    assert len(validated) == 8736


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (
            lambda history: history.iloc[1:],
            "start",
        ),
        (
            lambda history: history.iloc[:-1],
            "8736 rows|end",
        ),
        (
            lambda history: history.drop(history.index[500]),
            "continuous hourly|8736 rows",
        ),
        (
            lambda history: history.set_axis(
                history.index.to_list()[:500]
                + [history.index[499]]
                + history.index.to_list()[501:]
            ),
            "unique",
        ),
        (
            lambda history: history.iloc[::-1],
            "ordered",
        ),
        (
            lambda history: pd.concat([
                pd.Series(
                    [-1.0],
                    index=[pd.Timestamp("2022-12-31T23:00:00Z")],
                ),
                history,
            ]),
            "8736 rows|start",
        ),
        (
            lambda history: pd.concat([
                history,
                pd.Series(
                    [999.0],
                    index=[pd.Timestamp("2023-12-31T00:00:00Z")],
                ),
            ]),
            "8736 rows|end",
        ),
    ],
    ids=[
        "missing-first",
        "missing-last",
        "missing-interior",
        "duplicate",
        "unordered",
        "extra-before-start",
        "extra-after-end",
    ],
)
def test_temperature_training_history_rejects_malformed_window(
    mutation,
    message,
):
    with pytest.raises((TypeError, ValueError), match=message):
        trainer.validate_temperature_training_history(
            mutation(_valid_temperature_history())
        )


def test_temperature_split_rejects_noncanonical_origin_count(monkeypatch):
    sources = load_training_sources()
    data = assemble_horizon_training_data(
        sources,
        "target_temperature_t24_c",
    )
    malformed = data._replace(
        train=data.train._replace(
            timestamp_utc=data.train.timestamp_utc.iloc[1:].reset_index(
                drop=True
            ),
            target_timestamp_utc=(
                data.train.target_timestamp_utc.iloc[1:].reset_index(drop=True)
            ),
            X=data.train.X.iloc[1:].reset_index(drop=True),
            y=data.train.y.iloc[1:].reset_index(drop=True),
        )
    )
    fit = Mock()
    monkeypatch.setattr(trainer, "_fit_sarimax", fit)

    with pytest.raises(ValueError, match="every hourly origin"):
        trainer.train_sarimax_model(malformed, sources=sources)

    fit.assert_not_called()


@pytest.mark.parametrize("missing_position", [0, 500, -1])
def test_temperature_source_rejects_missing_hour_before_fit(
    monkeypatch,
    missing_position,
):
    sources = load_training_sources()
    training_mask = (
        sources.weather["timestamp_utc"]
        >= trainer.TEMPERATURE_FIT_START_UTC
    ) & (
        sources.weather["timestamp_utc"]
        <= trainer.TEMPERATURE_FIT_END_UTC
    )
    training_indices = sources.weather.index[training_mask].to_list()
    missing_index = training_indices[missing_position]
    malformed_weather = sources.weather.drop(index=missing_index).reset_index(
        drop=True
    )
    malformed_sources = sources._replace(weather=malformed_weather)
    data = assemble_horizon_training_data(
        sources,
        "target_temperature_t24_c",
    )
    fit = Mock()
    monkeypatch.setattr(trainer, "_fit_sarimax", fit)

    with pytest.raises(ValueError, match="missing or malformed"):
        trainer.train_sarimax_model(data, sources=malformed_sources)

    fit.assert_not_called()


def test_circular_direction_trains_two_components(monkeypatch):
    """Circular wind direction must train and forecast sine and cosine."""

    # Build a direction target crossing the 360-degree boundary.
    data = _make_data(
        "target_wind_direction_t24_deg",
        np.mod(np.linspace(330.0, 390.0, 120), 360.0),
        np.mod(np.linspace(350.0, 410.0, 5), 360.0),
        circular=True,
    )
    sources = _make_sources(data)

    # Return two distinguishable fitted component models.
    fit_mock = Mock(side_effect=[
        SimpleNamespace(params=np.array([1.0])),
        SimpleNamespace(params=np.array([2.0])),
    ])

    monkeypatch.setattr(trainer, "_fit_sarimax", fit_mock)

    # Forecast sine=0 and cosine=1, which reconstructs to 0 degrees.
    rolling_mock = Mock(
        side_effect=[
            np.zeros(5),
            np.ones(5),
        ]
    )
    monkeypatch.setattr(
        trainer,
        "_rolling_origin_predictions",
        rolling_mock,
    )

    result = trainer.train_sarimax_model(data, sources=sources)

    assert fit_mock.call_count == 2
    assert rolling_mock.call_count == 2
    assert result.model.sine_model is not None
    assert result.model.cosine_model is not None

    assert len(result.validation_predictions) == 5
    assert np.isfinite(result.validation_predictions).all()
    assert np.all(result.validation_predictions >= 0.0)
    assert np.all(result.validation_predictions < 360.0)

    np.testing.assert_allclose(
        result.validation_predictions,
        np.zeros(5),
        atol=1e-10,
    )

    assert set(result.metrics) == {
        "circular_mae_deg",
        "circular_rmse_deg",
    }


def test_trainer_rejects_classification_target():
    """SARIMAX regression must reject rain-event classification."""

    # Construct a classification target.
    data = _make_data(
        "rain_event_t24",
        np.tile([0.0, 1.0], 60),
        np.tile([0.0, 1.0], 5),
        task="classification",
    )

    # The rejection must happen before loading sources or fitting.
    with pytest.raises(ValueError, match="cannot directly train classification"):
        trainer.train_sarimax_model(data, sources=SimpleNamespace())


@pytest.mark.parametrize(
    "kwargs",
    [
        {"order": (-1, 0, 1)},
        {"order": (1, 0)},
        {"seasonal_order": (-1, 0, 0, 0)},
        {"seasonal_order": (0, 0, 0)},
        {"maxiter": 0},
    ],
)
def test_trainer_rejects_invalid_configuration(kwargs):
    """Invalid SARIMAX configuration must fail before fitting."""

    # Build a valid regression target.
    data = _make_data(
        "target_temperature_t24_c",
        np.linspace(5.0, 15.0, 120),
        np.linspace(6.0, 14.0, 5),
    )

    with pytest.raises(ValueError):
        trainer.train_sarimax_model(data, **kwargs)
