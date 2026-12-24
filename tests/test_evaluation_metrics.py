
"""Tests for AgentWeather evaluation metrics."""

import numpy as np
import pytest

from src.evaluation.metrics import (
    circular_direction_metrics,
    probability_metrics,
    regression_metrics,
)


def test_regression_metrics():
    # Check standard regression metrics against known values.
    result = regression_metrics(
        [1.0, 2.0, 3.0],
        [1.0, 2.0, 4.0],
    )

    assert result["rmse"] == pytest.approx(np.sqrt(1.0 / 3.0))
    assert result["mae"] == pytest.approx(1.0 / 3.0)
    assert result["r2"] == pytest.approx(0.5)


def test_regression_rejects_missing_values():
    # Missing targets must not be silently ignored.
    with pytest.raises(ValueError, match="finite"):
        regression_metrics([1.0, np.nan], [1.0, 2.0])


def test_regression_rejects_unequal_lengths():
    # Actual and predicted arrays must align.
    with pytest.raises(ValueError, match="equal lengths"):
        regression_metrics([1.0, 2.0], [1.0])


def test_probability_metrics():
    # Check probability metrics and classification output.
    result = probability_metrics(
        [0, 0, 1, 1],
        [0.1, 0.4, 0.6, 0.9],
        threshold=0.5,
    )

    # Verify the expected probability evaluation metrics.
    assert result["brier_score"] == pytest.approx(0.085)
    assert result["roc_auc"] == pytest.approx(1.0)
    assert result["pr_auc"] == pytest.approx(1.0)

    # Verify the threshold-based classification metrics.
    assert result["accuracy"] == pytest.approx(1.0)
    assert result["precision"] == pytest.approx(1.0)
    assert result["recall"] == pytest.approx(1.0)
    assert result["f1"] == pytest.approx(1.0)
    assert result["confusion_matrix"] == [[2, 0], [0, 2]]


def test_probability_metrics_allow_no_positive_predictions():
    # A threshold above all probabilities must return zero event metrics.
    result = probability_metrics(
        [0, 0, 1, 1],
        [0.1, 0.2, 0.3, 0.4],
        threshold=0.5,
    )

    assert result["precision"] == 0.0
    assert result["recall"] == 0.0
    assert result["f1"] == 0.0
    assert result["confusion_matrix"] == [[2, 0], [2, 0]]


def test_probability_rejects_invalid_probabilities():
    # Probabilities outside the valid interval must be rejected.
    with pytest.raises(ValueError, match="between 0 and 1"):
        probability_metrics(
            [0, 0, 1, 1],
            [0.1, 0.2, 1.2, 0.9],
        )


def test_probability_rejects_single_class_targets():
    # Ranking metrics cannot be calculated when only one class is present.
    with pytest.raises(ValueError, match="both target classes"):
        probability_metrics(
            [0, 0, 0],
            [0.1, 0.2, 0.3],
        )


def test_circular_direction_handles_north_boundary():
    # 359 and 1 degrees are only 2 degrees apart.
    result = circular_direction_metrics(
        [359.0, 1.0],
        [1.0, 359.0],
    )

    assert result["circular_mae_deg"] == pytest.approx(2.0)
    assert result["circular_rmse_deg"] == pytest.approx(2.0)


def test_circular_direction_normalizes_360_degrees():
    # 360 degrees and 0 degrees represent the same direction.
    result = circular_direction_metrics(
        [0.0, 90.0],
        [360.0, 450.0],
    )

    assert result["circular_mae_deg"] == pytest.approx(0.0)
    assert result["circular_rmse_deg"] == pytest.approx(0.0)


def test_circular_direction_rejects_missing_values():
    # Missing direction values must not be silently ignored.
    with pytest.raises(ValueError, match="finite"):
        circular_direction_metrics(
            [10.0, np.nan],
            [11.0, 12.0],
        )
