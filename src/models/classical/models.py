
"""Reusable classical model factories for AgentWeather."""

from __future__ import annotations

from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def create_ridge_regressor(alpha: float = 1.0) -> Pipeline:
    """Create a scaled Ridge regression pipeline."""

    # Validate the regularization strength.
    if alpha <= 0:
        raise ValueError("Ridge alpha must be greater than zero.")

    # Scale calendar features before fitting Ridge regression.
    return Pipeline([
        ("scaler", StandardScaler()),
        ("model", Ridge(alpha=alpha)),
    ])


def create_random_forest_regressor(
    n_estimators: int = 300,
    min_samples_leaf: int = 5,
    max_features: float | str = 1.0,
    random_state: int = 42,
    n_jobs: int = -1,
) -> RandomForestRegressor:
    """Create a reproducible Random Forest regression model."""

    # Validate the main forest configuration.
    if n_estimators < 1:
        raise ValueError("n_estimators must be at least 1.")

    if min_samples_leaf < 1:
        raise ValueError("min_samples_leaf must be at least 1.")

    # Build the regression estimator.
    return RandomForestRegressor(
        n_estimators=n_estimators,
        min_samples_leaf=min_samples_leaf,
        max_features=max_features,
        random_state=random_state,
        n_jobs=n_jobs,
    )


def create_logistic_classifier(
    max_iter: int = 2000,
    random_state: int = 42,
) -> Pipeline:
    """Create a scaled Logistic Regression probability classifier."""

    # Validate the optimization limit.
    if max_iter < 1:
        raise ValueError("max_iter must be at least 1.")

    # Keep class weighting unset to preserve the experimental setup.
    return Pipeline([
        ("scaler", StandardScaler()),
        (
            "model",
            LogisticRegression(
                max_iter=max_iter,
                random_state=random_state,
            ),
        ),
    ])


def create_random_forest_classifier(
    n_estimators: int = 300,
    min_samples_leaf: int = 5,
    max_features: float | str = 1.0,
    random_state: int = 42,
    n_jobs: int = -1,
) -> RandomForestClassifier:
    """Create a reproducible Random Forest classification model."""

    # Validate the main forest configuration.
    if n_estimators < 1:
        raise ValueError("n_estimators must be at least 1.")

    if min_samples_leaf < 1:
        raise ValueError("min_samples_leaf must be at least 1.")

    # Build the classifier without automatic class reweighting.
    return RandomForestClassifier(
        n_estimators=n_estimators,
        min_samples_leaf=min_samples_leaf,
        max_features=max_features,
        random_state=random_state,
        n_jobs=n_jobs,
    )
