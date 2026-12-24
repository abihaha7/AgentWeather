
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


@dataclass(frozen=True)
class StatisticalForecastModel:
    """Fitted SARIMAX model components and their configuration."""

    target_name: str
    source_dataset: str
    source_column: str
    order: tuple[int, int, int]
    seasonal_order: tuple[int, int, int, int]
    trend: str | None
    fitted_model: Any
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

    # Select the source dataset and observed column defined by the adapter.
    source_frame = getattr(sources, data.spec.source_dataset)
    source_column = data.spec.source_column

    if "timestamp_utc" not in source_frame.columns:
        raise ValueError("Source data must contain timestamp_utc.")

    if source_column not in source_frame.columns:
        raise ValueError(
            f"Observed source column {source_column!r} is missing."
        )

    # Parse timestamps consistently as UTC.
    timestamps = pd.to_datetime(
        source_frame["timestamp_utc"],
        utc=True,
        errors="raise",
    )

    if timestamps.isna().any():
        raise ValueError("Source timestamps cannot be missing.")

    if timestamps.duplicated().any():
        raise ValueError("Source timestamps must be unique.")

    # Convert observed values without imputing missing observations.
    values = pd.to_numeric(
        source_frame[source_column],
        errors="coerce",
    ).astype(float)

    values = values.replace([np.inf, -np.inf], np.nan)

    # Create an ordered UTC-indexed series.
    series = pd.Series(
        values.to_numpy(),
        index=pd.DatetimeIndex(timestamps),
        name=source_column,
    ).sort_index()

    # Require a continuous hourly timeline; missing values remain NaN.
    complete_index = pd.date_range(
        start=series.index.min(),
        end=series.index.max(),
        freq="h",
        tz="UTC",
    )

    series = series.reindex(complete_index)
    series.index.name = "timestamp_utc"

    return series


def _fit_sarimax(
    values: np.ndarray,
    *,
    order: tuple[int, int, int],
    seasonal_order: tuple[int, int, int, int],
    trend: str | None,
    maxiter: int,
) -> Any:
    """Fit one SARIMAX component without filling missing observations."""

    # Require enough usable observations to estimate a model.
    if np.isfinite(values).sum() < 100:
        raise ValueError(
            "SARIMAX requires at least 100 finite training observations."
        )

    # Fit using only the training-period observations.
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
    """Generate 24-step forecasts using information available at each origin."""
    if horizon < 1 or horizon > 24:
        raise ValueError("Forecast horizon must be between 1 and 24.")

    # Filter the complete timeline with fixed training-period parameters.
    # The filtered state at each origin uses only observations up to that point.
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

    # Forecast from each origin without repeatedly extending result objects.
    for index, origin_position in enumerate(origin_positions):
        forecast_start = int(origin_position + 1)
        forecast_end = int(origin_position + 24)

        # Require the complete t+24 target to exist in the source timeline.
        if forecast_end >= len(combined_values):
            raise ValueError(
                "Source timeline does not contain the complete t+24 horizon."
            )

        # Dynamic offset 0 starts recursive forecasting immediately.
        # No observations after the forecast origin enter this forecast.
        forecast = filtered_results.get_prediction(
            start=forecast_start,
            end=forecast_end,
            dynamic=0,
        )

        # Keep only the forecast exactly 24 hours after the origin.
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
) -> StatisticalTrainingResult:
    """Train SARIMAX and evaluate chronological 24-step validation forecasts."""

    # Validate model configuration.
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

    # Load validated sources when none were supplied.
    if sources is None:
        sources = load_training_sources()

    # Load the original observations and chronological split boundaries.
    observed = _load_observed_series(sources, data)

    train_origins = pd.DatetimeIndex(
        pd.to_datetime(data.train.timestamp_utc, utc=True)
    )

    validation_origins = pd.DatetimeIndex(
        pd.to_datetime(data.validation.timestamp_utc, utc=True)
    )

    if train_origins.empty or validation_origins.empty:
        raise ValueError("Training and validation splits must be non-empty.")

    # Include observations through the final training target hour.
    training_end = train_origins.max() + pd.Timedelta(hours=24)
    training_series = observed.loc[observed.index <= training_end]

    if training_series.empty:
        raise ValueError("No observed values are available for SARIMAX.")

    # Convert circular directions into separate sine and cosine components.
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

        # Convert the complete observed source timeline to circular components.
        full_radians = np.deg2rad(
            np.mod(observed.to_numpy(dtype=float), 360.0)
        )

        combined_sine = np.sin(full_radians)
        combined_cosine = np.cos(full_radians)

        # Preserve missing source observations in both components.
        missing = observed.isna().to_numpy()
        combined_sine[missing] = np.nan
        combined_cosine[missing] = np.nan

        # Map validation origins to exact positions in the hourly timeline.
        origin_positions = observed.index.get_indexer(validation_origins)

        if (origin_positions < 0).any():
            raise ValueError(
                "Some validation origins are missing from the source timeline."
            )

        # Forecast the two components independently.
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

        # Reconstruct directions and normalize them to [0, 360).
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
        # Fit the ordinary univariate SARIMAX model.
        fitted_model = _fit_sarimax(
            training_series.to_numpy(dtype=float),
            order=order,
            seasonal_order=seasonal_order,
            trend=trend,
            maxiter=maxiter,
        )

        # Map validation origins to exact positions in the source timeline.
        origin_positions = observed.index.get_indexer(validation_origins)

        if (origin_positions < 0).any():
            raise ValueError(
                "Some validation origins are missing from the source timeline."
            )

        # Generate genuine rolling-origin 24-step forecasts.
        predictions = _rolling_origin_predictions(
            fitted_model,
            observed.to_numpy(dtype=float),
            origin_positions,
            order=order,
            seasonal_order=seasonal_order,
            trend=trend,
            horizon=horizon,
        )

        # Apply target bounds when defined by the adapter.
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

    # Package the fitted model and validation results.
    model = StatisticalForecastModel(
        target_name=data.name,
        source_dataset=data.spec.source_dataset,
        source_column=data.spec.source_column,
        order=order,
        seasonal_order=seasonal_order,
        trend=trend,
        fitted_model=fitted_model,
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
