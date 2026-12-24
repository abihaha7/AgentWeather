
"""Evaluation metrics for AgentWeather forecasting models."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)


def _validate_numeric_arrays(
    y_true: Any,
    y_pred: Any,
    *,
    name: str,
) -> tuple[np.ndarray, np.ndarray]:
    """Validate two equally sized, finite, one-dimensional arrays."""

    # Convert inputs into numeric NumPy arrays.
    actual = np.asarray(y_true, dtype=float)
    predicted = np.asarray(y_pred, dtype=float)

    # Require one-dimensional inputs.
    if actual.ndim != 1 or predicted.ndim != 1:
        raise ValueError(f"{name} inputs must be one-dimensional.")

    # Require matching, non-empty arrays.
    if actual.size == 0 or actual.size != predicted.size:
        raise ValueError(
            f"{name} inputs must be non-empty and have equal lengths."
        )

    # Reject missing and infinite values rather than silently dropping them.
    if not np.isfinite(actual).all():
        raise ValueError(f"{name} actual values must all be finite.")

    if not np.isfinite(predicted).all():
        raise ValueError(f"{name} predicted values must all be finite.")

    return actual, predicted


def regression_metrics(
    y_true: Any,
    y_pred: Any,
) -> dict[str, float]:
    """Calculate standard regression metrics."""

    # Validate actual and predicted target values.
    actual, predicted = _validate_numeric_arrays(
        y_true,
        y_pred,
        name="Regression",
    )

    # R-squared requires at least two observations.
    if actual.size < 2:
        raise ValueError(
            "Regression evaluation requires at least two observations."
        )

    # Calculate metrics without modifying the supplied arrays.
    return {
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "mae": float(mean_absolute_error(actual, predicted)),
        "r2": float(r2_score(actual, predicted)),
    }


def probability_metrics(
    y_true: Any,
    y_probability: Any,
    *,
    threshold: float = 0.5,
) -> dict[str, Any]:
    """Evaluate binary-event probabilities and threshold-based predictions.

    PR AUC is reported as average precision, matching sklearn's
    average_precision_score definition.
    """

    # Validate the binary targets and predicted probabilities.
    actual, probability = _validate_numeric_arrays(
        y_true,
        y_probability,
        name="Probability",
    )

    # Require binary labels.
    if not np.isin(actual, [0.0, 1.0]).all():
        raise ValueError("Probability targets must contain only 0 and 1.")

    # ROC AUC and average precision require both classes.
    if np.unique(actual).size != 2:
        raise ValueError(
            "Probability evaluation requires both target classes."
        )

    # Probabilities must be between zero and one.
    if ((probability < 0.0) | (probability > 1.0)).any():
        raise ValueError("Predicted probabilities must be between 0 and 1.")

    # Validate the requested classification threshold.
    if not np.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError("Threshold must be between 0 and 1.")

    # Convert probabilities to event predictions at the chosen threshold.
    predicted_class = (probability >= threshold).astype(int)

    # Calculate probability quality and classification metrics.
    return {
        "brier_score": float(brier_score_loss(actual, probability)),
        "log_loss": float(log_loss(actual, probability, labels=[0, 1])),
        "roc_auc": float(roc_auc_score(actual, probability)),
        "pr_auc": float(average_precision_score(actual, probability)),
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(actual, predicted_class)),
        "balanced_accuracy": float(
            balanced_accuracy_score(actual, predicted_class)
        ),
        "precision": float(
            precision_score(actual, predicted_class, zero_division=0)
        ),
        "recall": float(
            recall_score(actual, predicted_class, zero_division=0)
        ),
        "f1": float(f1_score(actual, predicted_class, zero_division=0)),
        "confusion_matrix": confusion_matrix(
            actual,
            predicted_class,
            labels=[0, 1],
        ).tolist(),
    }


def circular_direction_metrics(
    y_true: Any,
    y_pred: Any,
) -> dict[str, float]:
    """Calculate circular wind-direction errors in degrees.

    Directions are normalized modulo 360. Errors use the shortest
    signed angular difference, so 359 degrees and 1 degree differ by 2.
    """

    # Validate actual and predicted directions.
    actual, predicted = _validate_numeric_arrays(
        y_true,
        y_pred,
        name="Circular direction",
    )

    # Normalize directions so 360 degrees is equivalent to 0 degrees.
    actual = np.mod(actual, 360.0)
    predicted = np.mod(predicted, 360.0)

    # Calculate shortest signed angular differences in [-180, 180).
    signed_error = (predicted - actual + 180.0) % 360.0 - 180.0

    # Calculate circular errors.
    absolute_error = np.abs(signed_error)

    return {
        "circular_mae_deg": float(np.mean(absolute_error)),
        "circular_rmse_deg": float(
            np.sqrt(np.mean(np.square(signed_error)))
        ),
    }
