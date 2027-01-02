
"""Training and chronological evaluation for AgentWeather classical models."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from src.evaluation.metrics import (
    circular_direction_metrics,
    probability_metrics,
    regression_metrics,
)
from src.features.forecast_feature_policy import GuardedForecastModel
from src.features.training_adapter import MetricTrainingData
from src.models.classical.models import (
    create_hist_gradient_boosting_classifier,
    create_logistic_classifier,
    create_random_forest_classifier,
    create_random_forest_regressor,
    create_ridge_regressor,
)


class BoundedRegressionModel(GuardedForecastModel):
    """Apply target bounds to guarded regression predictions."""

    def __init__(
        self,
        estimator: Any,
        metric: str,
        features: Sequence[str],
        minimum: float | None,
        maximum: float | None,
    ) -> None:
        super().__init__(estimator, metric, features)
        self.minimum = minimum
        self.maximum = maximum

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        predictions = np.asarray(super().predict(frame), dtype=float)

        if not np.isfinite(predictions).all():
            raise ValueError("Bounded regression predictions must be finite")

        if self.minimum is not None:
            predictions = np.maximum(predictions, self.minimum)

        if self.maximum is not None:
            predictions = np.minimum(predictions, self.maximum)

        return predictions


@dataclass(frozen=True)
class CircularDirectionModel:
    """Pair of guarded models for circular wind-direction prediction."""

    sine_model: GuardedForecastModel
    cosine_model: GuardedForecastModel

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        """Predict direction angles from separately predicted sine/cosine."""

        predicted_sine = np.asarray(
            self.sine_model.predict(frame),
            dtype=float,
        )
        predicted_cosine = np.asarray(
            self.cosine_model.predict(frame),
            dtype=float,
        )

        return np.mod(
            np.rad2deg(np.arctan2(predicted_sine, predicted_cosine)),
            360.0,
        )


@dataclass(frozen=True)
class ClassicalTrainingResult:
    """Fitted model and its untouched validation evaluation."""

    target_name: str
    model_name: str
    model: GuardedForecastModel | CircularDirectionModel
    metrics: dict[str, Any]
    validation_predictions: np.ndarray


def _model_input(batch: Any) -> pd.DataFrame:
    """Combine UTC origins and approved calendar features."""

    frame = batch.X.copy()
    frame.insert(0, "timestamp_utc", batch.timestamp_utc.reset_index(drop=True))

    return frame


def _build_estimator(
    model_name: str,
    task: str,
    random_forest_n_jobs: int | None = None,
):
    """Create a supported estimator for the requested task."""

    if task == "classification":
        factories = {
            "logistic_regression": create_logistic_classifier,
            "random_forest": create_random_forest_classifier,
            "hist_gradient_boosting": create_hist_gradient_boosting_classifier,
        }
    elif task == "regression":
        factories = {
            "ridge": create_ridge_regressor,
            "random_forest": create_random_forest_regressor,
        }
    else:
        raise ValueError(f"Unsupported training task: {task!r}")

    if model_name not in factories:
        raise ValueError(
            f"Model {model_name!r} is not supported for {task!r}."
        )

    if (
        model_name == "random_forest"
        and random_forest_n_jobs is not None
    ):
        return factories[model_name](n_jobs=random_forest_n_jobs)

    return factories[model_name]()


def _train_circular_direction_model(
    data: MetricTrainingData,
    model_name: str,
    train_frame: pd.DataFrame,
    random_forest_n_jobs: int | None = None,
) -> CircularDirectionModel:
    """Fit separate guarded estimators for sine and cosine components."""

    train_angles = np.deg2rad(
        np.mod(np.asarray(data.train.y, dtype=float), 360.0)
    )

    train_sine = np.sin(train_angles)
    train_cosine = np.cos(train_angles)

    sine_estimator = _build_estimator(
        model_name,
        "regression",
        random_forest_n_jobs,
    )
    cosine_estimator = _build_estimator(
        model_name,
        "regression",
        random_forest_n_jobs,
    )

    sine_model = GuardedForecastModel(
        sine_estimator,
        data.spec.feature_policy,
        list(data.train.X.columns),
    )
    sine_model.fit(train_frame, train_sine)

    cosine_model = GuardedForecastModel(
        cosine_estimator,
        data.spec.feature_policy,
        list(data.train.X.columns),
    )
    cosine_model.fit(train_frame, train_cosine)

    return CircularDirectionModel(
        sine_model=sine_model,
        cosine_model=cosine_model,
    )


def _get_classifier_classes(estimator: Any) -> np.ndarray:
    """Retrieve classes from either a pipeline or a direct classifier."""

    # Support sklearn Pipelines and estimators returned directly.
    if hasattr(estimator, "named_steps"):
        fitted_estimator = estimator.named_steps.get("model")

        if fitted_estimator is None:
            raise ValueError(
                "Classifier pipeline does not contain a 'model' step."
            )
    else:
        fitted_estimator = estimator

    # Ensure the underlying estimator exposes fitted class labels.
    if not hasattr(fitted_estimator, "classes_"):
        raise ValueError(
            "Fitted classifier does not expose classes_."
        )

    return np.asarray(fitted_estimator.classes_)


def train_classical_model(
    data: MetricTrainingData,
    model_name: str,
    *,
    probability_threshold: float = 0.5,
    random_forest_n_jobs: int | None = None,
) -> ClassicalTrainingResult:
    """Fit one classical model and evaluate it on chronological validation.

    The validation split is never used for fitting or threshold selection.
    Wind direction is fitted using separate sine and cosine estimators.
    Rain-event classification is evaluated using predicted probabilities.
    """

    spec = data.spec

    if spec.circular and spec.task != "regression":
        raise ValueError("Circular direction targets must use regression.")

    if not spec.circular:
        _build_estimator(
            model_name,
            spec.task,
            random_forest_n_jobs,
        )

    train_frame = _model_input(data.train)
    validation_frame = _model_input(data.validation)

    if spec.circular:
        circular_model = _train_circular_direction_model(
            data,
            model_name,
            train_frame,
            random_forest_n_jobs,
        )

        predictions = circular_model.predict(validation_frame)

        metrics = circular_direction_metrics(
            data.validation.y,
            predictions,
        )

        return ClassicalTrainingResult(
            target_name=data.name,
            model_name=model_name,
            model=circular_model,
            metrics=metrics,
            validation_predictions=np.asarray(predictions, dtype=float),
        )

    estimator = _build_estimator(
        model_name,
        spec.task,
        random_forest_n_jobs,
    )

    guarded_model: GuardedForecastModel

    if spec.task == "regression" and (
        spec.minimum is not None or spec.maximum is not None
    ):
        guarded_model = BoundedRegressionModel(
            estimator,
            spec.feature_policy,
            list(data.train.X.columns),
            spec.minimum,
            spec.maximum,
        )
    else:
        guarded_model = GuardedForecastModel(
            estimator,
            spec.feature_policy,
            list(data.train.X.columns),
        )

    guarded_model.fit(train_frame, data.train.y)

    if spec.task == "classification":
        probabilities = guarded_model.predict_proba(validation_frame)

        # Read fitted classes from the actual underlying classifier.
        classes = _get_classifier_classes(estimator)
        positive_columns = np.flatnonzero(classes == 1)

        if positive_columns.size != 1:
            raise ValueError(
                "Classifier must expose exactly one positive class."
            )

        predictions = probabilities[:, positive_columns[0]]

        metrics = probability_metrics(
            data.validation.y,
            predictions,
            threshold=probability_threshold,
        )

    else:
        predictions = np.asarray(
            guarded_model.predict(validation_frame),
            dtype=float,
        )

        metrics = regression_metrics(
            data.validation.y,
            predictions,
        )

    return ClassicalTrainingResult(
        target_name=data.name,
        model_name=model_name,
        model=guarded_model,
        metrics=metrics,
        validation_predictions=np.asarray(predictions, dtype=float),
    )
