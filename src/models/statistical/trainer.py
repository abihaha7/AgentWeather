
"""Reusable SARIMAX training and rolling-origin evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.evaluation.metrics import (
    circular_direction_metrics,
    regression_metrics,
)
from src.features.training_adapter import (
    MetricTrainingData,
    load_training_sources,
)
from src.features.training_split_policy import FIXED_2023_2024_V1

TEMPERATURE_FIT_START_UTC = FIXED_2023_2024_V1.training_start_utc
TEMPERATURE_FIT_END_UTC = FIXED_2023_2024_V1.training_end_utc
TEMPERATURE_FIT_ROWS = int(
    (TEMPERATURE_FIT_END_UTC - TEMPERATURE_FIT_START_UTC)
    / pd.Timedelta(hours=1)
) + 1


@dataclass(frozen=True)
class StatisticalForecastModel:
    """Fitted SARIMAX components and their original training history."""

    target_name: str
    source_dataset: str
    source_column: str
    order: tuple[int, int, int]
    seasonal_order: tuple[int, int, int, int]
    trend: str | None
    fitted_model: Any
    training_history: pd.Series
    sine_model: Any | None = None
    cosine_model: Any | None = None


@dataclass(frozen=True)
class StatisticalTrainingResult:
    """Fitted statistical model and untouched validation evaluation."""

    target_name: str
    model_name: str
    model: StatisticalForecastModel
    metrics: dict[str, float]
    validation_predictions: np.ndarray


def _load_observed_series(
    sources: Any,
    data: MetricTrainingData,
) -> pd.Series:
    """Load and validate the original observed source timeline."""

    source_frame = getattr(sources, data.spec.source_dataset)
    source_column = data.spec.source_column

    if "timestamp_utc" not in source_frame.columns:
        raise ValueError("Source data must contain timestamp_utc.")

    if source_column not in source_frame.columns:
        raise ValueError(
            f"Observed source column {source_column!r} is missing."
        )

    timestamps = pd.to_datetime(
        source_frame["timestamp_utc"],
        utc=True,
        errors="raise",
    )

    if timestamps.isna().any():
        raise ValueError("Source timestamps cannot be missing.")

    if timestamps.duplicated().any():
        raise ValueError("Source timestamps must be unique.")

    values = pd.to_numeric(
        source_frame[source_column],
        errors="coerce",
    ).astype(float)

    values = values.replace([np.inf, -np.inf], np.nan)

    series = pd.Series(
        values.to_numpy(),
        index=pd.DatetimeIndex(timestamps),
        name=source_column,
    ).sort_index()

    complete_index = pd.date_range(
        start=series.index.min(),
        end=series.index.max(),
        freq="h",
        tz="UTC",
    )

    series = series.reindex(complete_index)
    series.index.name = "timestamp_utc"

    return series


def validate_temperature_training_history(
    history: pd.Series,
) -> pd.Series:
    """Require the exact canonical temperature fitting window."""

    if not isinstance(history, pd.Series):
        raise TypeError("Temperature training history must be a pandas Series.")

    index = pd.DatetimeIndex(history.index)
    if index.hasnans:
        raise ValueError("Temperature training timestamps cannot be missing.")
    if index.tz is None or any(
        timestamp.utcoffset() != pd.Timedelta(0) for timestamp in index
    ):
        raise ValueError("Temperature training timestamps must be UTC.")
    if index.has_duplicates:
        raise ValueError("Temperature training timestamps must be unique.")
    if not index.is_monotonic_increasing:
        raise ValueError("Temperature training timestamps must be ordered.")
    if len(index) and index[0] != TEMPERATURE_FIT_START_UTC:
        raise ValueError(
            "Temperature training history must start at "
            "2023-01-01T00:00:00Z."
        )
    if len(index) and index[-1] != TEMPERATURE_FIT_END_UTC:
        raise ValueError(
            "Temperature training history must end at "
            "2023-12-30T23:00:00Z."
        )
    if len(index) != TEMPERATURE_FIT_ROWS:
        raise ValueError(
            "Temperature training history must contain exactly "
            f"{TEMPERATURE_FIT_ROWS} rows."
        )
    if len(index) > 1 and not (
        index[1:] - index[:-1] == pd.Timedelta(hours=1)
    ).all():
        raise ValueError(
            "Temperature training history must be continuous hourly."
        )

    expected_index = pd.date_range(
        TEMPERATURE_FIT_START_UTC,
        TEMPERATURE_FIT_END_UTC,
        freq="h",
        tz="UTC",
        name="timestamp_utc",
    )
    if not index.equals(expected_index):
        raise ValueError(
            "Temperature training history does not match the exact "
            "2023-01-01 through 2023-12-30 fit window."
        )

    result = history.copy()
    result.index = expected_index
    return result


def _validate_temperature_source_window(
    sources: Any,
    data: MetricTrainingData,
) -> None:
    """Validate source timestamps before missing-hour reindexing."""

    source_frame = getattr(sources, data.spec.source_dataset)
    if "timestamp_utc" not in source_frame.columns:
        raise ValueError("Temperature source data must contain timestamp_utc.")

    timestamps = pd.DatetimeIndex(
        pd.to_datetime(source_frame["timestamp_utc"], utc=True, errors="raise")
    )
    if timestamps.has_duplicates:
        raise ValueError("Temperature source timestamps must be unique.")
    if not timestamps.is_monotonic_increasing:
        raise ValueError("Temperature source timestamps must be ordered.")

    window = timestamps[
        (timestamps >= TEMPERATURE_FIT_START_UTC)
        & (timestamps <= TEMPERATURE_FIT_END_UTC)
    ]
    expected = pd.date_range(
        TEMPERATURE_FIT_START_UTC,
        TEMPERATURE_FIT_END_UTC,
        freq="h",
        tz="UTC",
    )
    if not window.equals(expected):
        raise ValueError(
            "Temperature source is missing or malformed within the exact "
            "2023-01-01T00:00:00Z through 2023-12-30T23:00:00Z window."
        )


def _fit_sarimax(
    values: np.ndarray,
    *,
    order: tuple[int, int, int],
    seasonal_order: tuple[int, int, int, int],
    trend: str | None,
    maxiter: int,
) -> Any:
    """Fit one SARIMAX component without filling missing observations."""

    if np.isfinite(values).sum() < 100:
        raise ValueError(
            "SARIMAX requires at least 100 finite training observations."
        )

    model = SARIMAX(
        values,
        order=order,
        seasonal_order=seasonal_order,
        trend=trend,
        enforce_stationarity=False,
        enforce_invertibility=False,
    )

    return model.fit(
        disp=False,
        maxiter=maxiter,
    )


def _rolling_origin_predictions(
    fitted_model: Any,
    combined_values: np.ndarray,
    origin_positions: np.ndarray,
    *,
    order: tuple[int, int, int],
    seasonal_order: tuple[int, int, int, int],
    trend: str | None,
    horizon: int = 24,
) -> np.ndarray:
    """Generate rolling-origin forecasts using information available at each origin."""

    if horizon < 1 or horizon > 24:
        raise ValueError("Forecast horizon must be between 1 and 24.")

    filtering_model = SARIMAX(
        combined_values,
        order=order,
        seasonal_order=seasonal_order,
        trend=trend,
        enforce_stationarity=False,
        enforce_invertibility=False,
    )

    filtered_results = filtering_model.filter(fitted_model.params)

    predictions = np.full(len(origin_positions), np.nan, dtype=float)

    for index, origin_position in enumerate(origin_positions):
        forecast_start = int(origin_position + 1)
        forecast_end = int(origin_position + 24)

        if forecast_end >= len(combined_values):
            raise ValueError(
                "Source timeline does not contain the complete t+24 horizon."
            )

        forecast = filtered_results.get_prediction(
            start=forecast_start,
            end=forecast_end,
            dynamic=0,
        )

        predictions[index] = float(
            np.asarray(forecast.predicted_mean)[horizon - 1]
        )

    if not np.isfinite(predictions).all():
        raise ValueError(
            "SARIMAX produced non-finite validation predictions."
        )

    return predictions


def train_sarimax_model(
    data: MetricTrainingData,
    *,
    sources: Any | None = None,
    order: tuple[int, int, int] = (1, 0, 1),
    seasonal_order: tuple[int, int, int, int] = (0, 0, 0, 0),
    trend: str | None = "c",
    maxiter: int = 100,
    fit_start_utc: Any | None = None,
    fit_end_utc: Any | None = None,
) -> StatisticalTrainingResult:
    """Train SARIMAX and evaluate chronological rolling-origin forecasts."""

    if len(order) != 3 or any(value < 0 for value in order):
        raise ValueError("order must contain three non-negative integers.")

    if len(seasonal_order) != 4 or any(
        value < 0 for value in seasonal_order
    ):
        raise ValueError(
            "seasonal_order must contain four non-negative integers."
        )

    if maxiter < 1:
        raise ValueError("maxiter must be at least 1.")

    horizon = int(getattr(data.spec, "lead", 24))

    if horizon < 1 or horizon > 24:
        raise ValueError("Forecast horizon must be between 1 and 24.")

    if data.spec.task != "regression":
        raise ValueError(
            "SARIMAX regression cannot directly train classification targets."
        )

    if sources is None:
        sources = load_training_sources()

    is_temperature = (
        getattr(data.spec, "metric", None) == "temperature"
        or str(getattr(data.spec, "target_column", "")).startswith(
            "target_temperature_"
        )
    )

    if is_temperature:
        requested_fit_start = (
            TEMPERATURE_FIT_START_UTC
            if fit_start_utc is None
            else pd.Timestamp(fit_start_utc)
        )
        requested_fit_end = (
            TEMPERATURE_FIT_END_UTC
            if fit_end_utc is None
            else pd.Timestamp(fit_end_utc)
        )
        if (
            pd.isna(requested_fit_start)
            or requested_fit_start.tzinfo is None
            or requested_fit_start.utcoffset() != pd.Timedelta(0)
        ):
            raise ValueError("fit_start_utc must be timezone-aware UTC")
        if (
            pd.isna(requested_fit_end)
            or requested_fit_end.tzinfo is None
            or requested_fit_end.utcoffset() != pd.Timedelta(0)
        ):
            raise ValueError("fit_end_utc must be timezone-aware UTC")
        if requested_fit_start.tz_convert("UTC") != TEMPERATURE_FIT_START_UTC:
            raise ValueError(
                "Temperature fit history must start at 2023-01-01T00:00:00Z."
            )
        if requested_fit_end.tz_convert("UTC") != TEMPERATURE_FIT_END_UTC:
            raise ValueError(
                "Temperature fit history must end at 2023-12-30T23:00:00Z."
            )
        _validate_temperature_source_window(sources, data)

    observed = _load_observed_series(sources, data)

    train_origins = pd.DatetimeIndex(
        pd.to_datetime(data.train.timestamp_utc, utc=True)
    )

    validation_origins = pd.DatetimeIndex(
        pd.to_datetime(data.validation.timestamp_utc, utc=True)
    )

    if train_origins.empty or validation_origins.empty:
        raise ValueError("Training and validation splits must be non-empty.")

    if is_temperature:
        expected_origins = pd.date_range(
            TEMPERATURE_FIT_START_UTC,
            TEMPERATURE_FIT_END_UTC,
            freq="h",
            tz="UTC",
        )
        if not train_origins.equals(expected_origins):
            raise ValueError(
                "Temperature split must contain every hourly origin from "
                "2023-01-01T00:00:00Z through 2023-12-30T23:00:00Z."
            )
        training_start = TEMPERATURE_FIT_START_UTC
        requested_fit_end = TEMPERATURE_FIT_END_UTC
    else:
        training_start = observed.index.min()
        requested_fit_end = (
            train_origins.max() + pd.Timedelta(hours=24)
            if fit_end_utc is None
            else pd.Timestamp(fit_end_utc)
        )
    maximum_fit_end = (
        TEMPERATURE_FIT_END_UTC
        if is_temperature
        else train_origins.max() + pd.Timedelta(hours=24)
    )
    if (
        pd.isna(requested_fit_end)
        or requested_fit_end.tzinfo is None
        or requested_fit_end.utcoffset() != pd.Timedelta(0)
    ):
        raise ValueError("fit_end_utc must be timezone-aware UTC")
    training_end = requested_fit_end.tz_convert("UTC")
    if training_end != training_end.floor("h"):
        raise ValueError("fit_end_utc must align to a UTC hour")
    if training_end > maximum_fit_end:
        raise ValueError(
            "fit_end_utc cannot extend beyond the approved training "
            "history endpoint"
        )
    if is_temperature:
        training_series = observed.loc[observed.index <= training_end].copy()
    else:
        training_series = observed.loc[
            (observed.index >= training_start)
            & (observed.index <= training_end)
        ].copy()

    if training_series.empty or training_series.index[-1] != training_end:
        raise ValueError(
            "SARIMAX training history does not reach fit_end_utc"
        )
    if is_temperature:
        training_series = validate_temperature_training_history(
            training_series
        )

    if data.spec.circular:
        training_radians = np.deg2rad(
            np.mod(training_series.to_numpy(dtype=float), 360.0)
        )

        training_sine = np.sin(training_radians)
        training_cosine = np.cos(training_radians)

        sine_model = _fit_sarimax(
            training_sine,
            order=order,
            seasonal_order=seasonal_order,
            trend=trend,
            maxiter=maxiter,
        )

        cosine_model = _fit_sarimax(
            training_cosine,
            order=order,
            seasonal_order=seasonal_order,
            trend=trend,
            maxiter=maxiter,
        )

        full_radians = np.deg2rad(
            np.mod(observed.to_numpy(dtype=float), 360.0)
        )

        combined_sine = np.sin(full_radians)
        combined_cosine = np.cos(full_radians)

        missing = observed.isna().to_numpy()
        combined_sine[missing] = np.nan
        combined_cosine[missing] = np.nan

        origin_positions = observed.index.get_indexer(validation_origins)

        if (origin_positions < 0).any():
            raise ValueError(
                "Some validation origins are missing from the source timeline."
            )

        sine_predictions = _rolling_origin_predictions(
            sine_model,
            combined_sine,
            origin_positions,
            order=order,
            seasonal_order=seasonal_order,
            trend=trend,
            horizon=horizon,
        )

        cosine_predictions = _rolling_origin_predictions(
            cosine_model,
            combined_cosine,
            origin_positions,
            order=order,
            seasonal_order=seasonal_order,
            trend=trend,
            horizon=horizon,
        )

        predictions = np.mod(
            np.rad2deg(
                np.arctan2(sine_predictions, cosine_predictions)
            ),
            360.0,
        )

        metrics = circular_direction_metrics(
            data.validation.y.to_numpy(dtype=float),
            predictions,
        )

        fitted_model = sine_model

    else:
        fitted_model = _fit_sarimax(
            training_series.to_numpy(dtype=float),
            order=order,
            seasonal_order=seasonal_order,
            trend=trend,
            maxiter=maxiter,
        )

        origin_positions = observed.index.get_indexer(validation_origins)

        if (origin_positions < 0).any():
            raise ValueError(
                "Some validation origins are missing from the source timeline."
            )

        predictions = _rolling_origin_predictions(
            fitted_model,
            observed.to_numpy(dtype=float),
            origin_positions,
            order=order,
            seasonal_order=seasonal_order,
            trend=trend,
            horizon=horizon,
        )

        if data.spec.minimum is not None:
            predictions = np.maximum(predictions, data.spec.minimum)

        if data.spec.maximum is not None:
            predictions = np.minimum(predictions, data.spec.maximum)

        metrics = regression_metrics(
            data.validation.y.to_numpy(dtype=float),
            predictions,
        )

        sine_model = None
        cosine_model = None

    model = StatisticalForecastModel(
        target_name=data.name,
        source_dataset=data.spec.source_dataset,
        source_column=data.spec.source_column,
        order=order,
        seasonal_order=seasonal_order,
        trend=trend,
        fitted_model=fitted_model,
        training_history=training_series.copy(),
        sine_model=sine_model,
        cosine_model=cosine_model,
    )

    return StatisticalTrainingResult(
        target_name=data.name,
        model_name="sarimax",
        model=model,
        metrics=metrics,
        validation_predictions=predictions,
    )
