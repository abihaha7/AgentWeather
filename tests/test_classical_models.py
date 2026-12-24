
"""Tests for AgentWeather classical model factories."""

import numpy as np
import pytest

from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.pipeline import Pipeline

from src.models.classical.models import (
    create_logistic_classifier,
    create_random_forest_classifier,
    create_random_forest_regressor,
    create_ridge_regressor,
)


def sample_data():
    # Create a small deterministic calendar-like feature matrix.
    X = np.array([
        [0, 1, 0],
        [6, 2, 1],
        [12, 3, 2],
        [18, 4, 3],
        [0, 5, 4],
        [6, 6, 5],
        [12, 7, 6],
        [18, 8, 0],
    ], dtype=float)

    # Provide regression and binary classification targets.
    y_regression = np.array([5, 7, 12, 10, 6, 8, 13, 11], dtype=float)
    y_classification = np.array([0, 0, 1, 1, 0, 0, 1, 1])

    return X, y_regression, y_classification


def test_ridge_factory_returns_scaled_pipeline():
    # Ridge must scale features before fitting.
    model = create_ridge_regressor()

    assert isinstance(model, Pipeline)
    assert list(model.named_steps) == ["scaler", "model"]


def test_random_forest_regressor_factory():
    # Check the configured regression estimator.
    model = create_random_forest_regressor(n_estimators=10)

    assert isinstance(model, RandomForestRegressor)
    assert model.n_estimators == 10
    assert model.random_state == 42


def test_logistic_classifier_factory_returns_pipeline():
    # Logistic Regression must scale features before fitting.
    model = create_logistic_classifier()

    assert isinstance(model, Pipeline)
    assert list(model.named_steps) == ["scaler", "model"]


def test_random_forest_classifier_factory():
    # Check the configured classification estimator.
    model = create_random_forest_classifier(n_estimators=10)

    assert isinstance(model, RandomForestClassifier)
    assert model.n_estimators == 10
    assert model.random_state == 42


def test_regression_factories_fit_and_predict():
    # Verify both regression models can train and return finite predictions.
    X, y, _ = sample_data()

    models = [
        create_ridge_regressor(),
        create_random_forest_regressor(n_estimators=10),
    ]

    for model in models:
        model.fit(X, y)
        predictions = model.predict(X)

        assert predictions.shape == y.shape
        assert np.isfinite(predictions).all()


def test_classification_factories_fit_and_predict_probabilities():
    # Verify both classifiers return valid binary probabilities.
    X, _, y = sample_data()

    models = [
        create_logistic_classifier(),
        create_random_forest_classifier(n_estimators=10),
    ]

    for model in models:
        model.fit(X, y)
        probabilities = model.predict_proba(X)

        assert probabilities.shape == (len(y), 2)
        assert np.isfinite(probabilities).all()
        assert np.all(probabilities >= 0.0)
        assert np.all(probabilities <= 1.0)
        assert np.allclose(probabilities.sum(axis=1), 1.0)


def test_ridge_rejects_non_positive_alpha():
    # Invalid regularization strengths must be rejected.
    with pytest.raises(ValueError, match="greater than zero"):
        create_ridge_regressor(alpha=0)


def test_random_forest_regressor_rejects_invalid_tree_count():
    # A forest must contain at least one tree.
    with pytest.raises(ValueError, match="at least 1"):
        create_random_forest_regressor(n_estimators=0)


def test_random_forest_classifier_rejects_invalid_leaf_size():
    # A leaf size must be a positive integer.
    with pytest.raises(ValueError, match="at least 1"):
        create_random_forest_classifier(min_samples_leaf=0)
