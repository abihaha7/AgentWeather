
"""Validation-based model comparison and promotion decisions."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
import pandas as pd

from src.evaluation.metrics import (
    circular_direction_metrics,
    probability_metrics,
    regression_metrics,
)
from src.features.training_adapter import MetricTrainingData, TrainingSources
from src.features.multihorizon_contract import validate_forecast_origin
from src.ingestion.provenance import require_eligible_baseline_record


LEGACY_BASELINE = "legacy_v1"
RAIN_PERSISTENCE_BASELINE = "rain_event_persistence_v1"


@dataclass(frozen=True)
class CandidatePredictions:
    """Predictions and their exact validation timestamps."""

    timestamp_utc: Sequence[Any]
    values: Sequence[float]


@dataclass(frozen=True)
class SelectionResult:
    """Comparison results and the validation-based promotion decision."""

    primary_metric: str
    baseline_metrics: dict[str, Any]
    candidate_metrics: dict[str, dict[str, Any]]
    best_candidate: str
    best_score: float
    baseline_score: float
    promoted: bool
    validation_rows: int
    compared_rows: int
    excluded_baseline_rows: int
    baseline_version: str = LEGACY_BASELINE
    baseline_context: Literal["retrospective", "operational"] = "retrospective"
    secondary_baselines: dict[str, dict[str, Any]] | None = None
    excluded_baseline_reasons: dict[str, int] | None = None


def _validated_timestamps(
    values: Sequence[Any],
    name: str,
) -> pd.DatetimeIndex:
    """Require timezone-aware UTC hourly timestamps without coercion."""
    try:
        timestamps = pd.DatetimeIndex(
            [validate_forecast_origin(value) for value in values], tz="UTC",
        )
    except ValueError as exc:
        raise ValueError(f"{name} timestamps are invalid: {exc}") from exc

    if timestamps.has_duplicates:
        raise ValueError(f"{name} timestamps must be unique")

    if timestamps.isna().any():
        raise ValueError(f"{name} timestamps cannot contain missing values")

    return timestamps


def _validated_predictions(
    values: Sequence[float],
    expected_length: int,
    name: str,
    classification: bool = False,
) -> np.ndarray:
    """Require one finite numeric prediction for every validation row."""
    try:
        predictions = np.asarray(values, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"{name} predictions must be numeric"
        ) from exc

    if predictions.ndim != 1:
        raise ValueError(
            f"{name} predictions must be one-dimensional"
        )

    if len(predictions) != expected_length:
        raise ValueError(
            f"{name} predictions must have exactly "
            f"{expected_length} rows"
        )

    if not np.isfinite(predictions).all():
        raise ValueError(
            f"{name} predictions must contain only finite values"
        )

    if classification and (
        (predictions < 0.0).any()
        or (predictions > 1.0).any()
    ):
        raise ValueError(
            f"{name} probability predictions must be between 0 and 1"
        )

    return predictions


def _validate_binary_targets(
    values: Sequence[float],
    name: str,
) -> np.ndarray:
    """Require finite binary classification labels."""
    try:
        targets = np.asarray(values, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} targets must be numeric") from exc

    if targets.ndim != 1 or len(targets) == 0:
        raise ValueError(
            f"{name} targets must be a non-empty one-dimensional array"
        )

    if not np.isfinite(targets).all():
        raise ValueError(f"{name} targets must all be finite")

    if not np.isin(targets, [0.0, 1.0]).all():
        raise ValueError(
            f"{name} classification targets must contain only 0 and 1"
        )

    return targets


def _primary_metric(data: MetricTrainingData) -> str:
    """Choose the metric used for model selection."""
    if data.spec.task == "classification":
        return "brier_score"

    if data.spec.circular:
        return "circular_rmse_deg"

    return "rmse"


def _calculate_metrics(
    data: MetricTrainingData,
    actual: np.ndarray,
    predictions: np.ndarray,
    threshold: float,
) -> dict[str, Any]:
    """Calculate the appropriate validation metrics for a target."""
    if data.spec.task == "classification":
        return probability_metrics(
            actual,
            predictions,
            threshold=threshold,
        )

    if data.spec.circular:
        return circular_direction_metrics(actual, predictions)

    return regression_metrics(actual, predictions)


def _require_finite_primary_score(
    metrics: dict[str, Any],
    metric_name: str,
    context: str,
) -> float:
    """Reject undefined primary scores before making a decision."""
    score = float(metrics[metric_name])

    if not np.isfinite(score):
        raise ValueError(
            f"{context} has a non-finite primary metric: {metric_name}"
        )

    return score


def _baseline_times(data: MetricTrainingData) -> tuple[pd.DatetimeIndex, pd.DatetimeIndex]:
    validation_times = _validated_timestamps(
        data.validation.timestamp_utc,
        "Validation",
    )
    lead = int(getattr(data.spec, "lead", 24))
    if lead < 1 or lead > 24:
        raise ValueError("Forecast horizon must be between 1 and 24")
    target_times = getattr(
        data.validation,
        "target_timestamp_utc",
        None,
    )
    if target_times is not None:
        expected_targets = validation_times + pd.Timedelta(hours=lead)
        actual_targets = _validated_timestamps(
            target_times,
            "Target",
        )
        if not actual_targets.equals(expected_targets):
            raise ValueError(
                "Target timestamps do not equal origin plus forecast horizon"
            )
    return validation_times, validation_times + pd.Timedelta(hours=lead - 24)


def _build_baseline(
    data: MetricTrainingData,
    sources: TrainingSources,
    *,
    rain_persistence: bool = False,
) -> np.ndarray:
    """Build a retrospective persistence or training-frequency baseline."""
    validation_times, baseline_times = _baseline_times(data)

    if data.spec.task == "classification" and not rain_persistence:
        training_targets = _validate_binary_targets(
            data.train.y,
            "Training",
        )

        prevalence = float(np.mean(training_targets))

        return np.full(
            len(validation_times),
            prevalence,
            dtype=float,
        )

    source_frame = getattr(sources, data.spec.source_dataset)

    required = {"timestamp_utc", data.spec.source_column}
    missing = required.difference(source_frame.columns)

    if missing:
        raise ValueError(
            f"Baseline source is missing columns: {sorted(missing)}"
        )

    source_times = _validated_timestamps(
        source_frame["timestamp_utc"],
        "Baseline source",
    )

    source_values = pd.to_numeric(
        source_frame[data.spec.source_column],
        errors="raise",
    ).to_numpy(dtype=float)

    source_series = pd.Series(
        source_values,
        index=source_times,
    )

    if (baseline_times > validation_times).any():
        raise ValueError("Baseline observations must be available at the origin")

    aligned = source_series.reindex(baseline_times)

    values = aligned.to_numpy(dtype=float)
    if rain_persistence:
        if np.isinf(values).any() or (values[np.isfinite(values)] < 0).any():
            raise ValueError("Rain baseline precipitation must be finite and non-negative")
        return np.where(np.isnan(values), np.nan, (values >= 0.1).astype(float))
    return values


def _operational_baseline(
    data: MetricTrainingData,
    records: Sequence[Mapping[str, object] | None],
    *,
    rain_persistence: bool,
) -> tuple[np.ndarray, dict[str, int]]:
    origins, baseline_times = _baseline_times(data)
    if len(records) != len(origins):
        raise ValueError("Operational baseline records must match validation rows")
    values = np.full(len(origins), np.nan)
    reasons: dict[str, int] = {}
    for index, (origin, baseline_time, record) in enumerate(
        zip(origins, baseline_times, records, strict=True)
    ):
        if record is None:
            reason = "missing baseline record"
        elif not isinstance(record, Mapping):
            raise TypeError("Operational baseline records must be mappings or None")
        else:
            try:
                require_eligible_baseline_record(
                    record, origin, baseline_time,
                    source_dataset=data.spec.source_dataset,
                    source_column=data.spec.source_column,
                )
            except ValueError as exc:
                reason = str(exc)
            else:
                value = float(record["value"])
                values[index] = float(value >= 0.1) if rain_persistence else value
                continue
        reasons[reason] = reasons.get(reason, 0) + 1
    return values, reasons


def evaluate_model_candidates(
    data: MetricTrainingData,
    sources: TrainingSources,
    candidates: Mapping[str, CandidatePredictions],
    threshold: float = 0.5,
    *,
    baseline_version: Literal["legacy_v1", "rain_event_persistence_v1"] = LEGACY_BASELINE,
    baseline_context: Literal["retrospective", "operational"] = "retrospective",
    operational_records: Sequence[Mapping[str, object] | None] | None = None,
) -> SelectionResult:
    """Compare candidates against a baseline on identical validation rows.

    Lower RMSE, circular RMSE, or Brier score is better. A candidate is
    promoted only when its primary metric strictly beats the baseline.

    Rows without a finite persistence observation are excluded from both
    baseline and candidate evaluation.
    """
    # Validate candidate names before performing any evaluation.
    if not candidates:
        raise ValueError("At least one model candidate is required")

    for name in candidates:
        if not isinstance(name, str) or not name.strip():
            raise ValueError(
                "Candidate names must be non-empty strings"
            )

    # Validate the classification threshold, including NaN and infinity.
    if not np.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError(
            "Classification threshold must be finite and between 0 and 1"
        )

    if baseline_version not in (LEGACY_BASELINE, RAIN_PERSISTENCE_BASELINE):
        raise ValueError("Unknown baseline version")
    rain_persistence = baseline_version == RAIN_PERSISTENCE_BASELINE
    if rain_persistence and (
        data.spec.task != "classification"
        or data.spec.source_dataset != "weather"
        or data.spec.source_column != "era5_precipitation_mm"
    ):
        raise ValueError("Rain persistence requires the rain-event pathway")
    if baseline_context not in ("retrospective", "operational"):
        raise ValueError("Unknown baseline context")
    if baseline_context == "operational" and data.spec.task == "classification" and not rain_persistence:
        raise ValueError("Operational rain evaluation requires the rain persistence baseline")
    if baseline_context == "retrospective" and operational_records is not None:
        raise ValueError("Operational records require operational evaluation")

    validation_times = _validated_timestamps(
        data.validation.timestamp_utc,
        "Validation",
    )

    # Classification labels must be binary; regression targets must be finite.
    if data.spec.task == "classification":
        actual = _validate_binary_targets(
            data.validation.y,
            "Validation",
        )
    else:
        actual = np.asarray(
            data.validation.y,
            dtype=float,
        )

        if actual.ndim != 1 or len(actual) != len(validation_times):
            raise ValueError(
                "Validation targets must have exactly one value per row"
            )

        if not np.isfinite(actual).all():
            raise ValueError(
                "Validation targets must all be finite"
            )

    if len(actual) != len(validation_times):
        raise ValueError(
            "Validation targets and timestamps must have matching lengths"
        )

    primary_metric = _primary_metric(data)

    # Build and validate the baseline.
    excluded_reasons: dict[str, int] | None = None
    if baseline_context == "operational":
        if operational_records is None:
            raise ValueError("Operational evaluation requires baseline availability records")
        baseline_predictions, excluded_reasons = _operational_baseline(
            data, operational_records, rain_persistence=rain_persistence,
        )
    else:
        baseline_predictions = np.asarray(
            _build_baseline(data, sources, rain_persistence=rain_persistence),
            dtype=float,
        )

    if baseline_predictions.ndim != 1:
        raise ValueError(
            "Baseline predictions must be one-dimensional"
        )

    if len(baseline_predictions) != len(validation_times):
        raise ValueError(
            "Baseline predictions must have exactly "
            f"{len(validation_times)} rows"
        )

    # Missing persistence observations are excluded from both comparisons.
    valid_rows = np.isfinite(baseline_predictions)

    if not valid_rows.any():
        raise ValueError(
            f"No validation rows have finite baseline observations; reasons={excluded_reasons}"
        )

    evaluated_actual = actual[valid_rows]
    evaluated_baseline = baseline_predictions[valid_rows]

    baseline_metrics = _calculate_metrics(
        data,
        evaluated_actual,
        evaluated_baseline,
        threshold,
    )

    baseline_score = _require_finite_primary_score(
        baseline_metrics,
        primary_metric,
        "Baseline",
    )

    # Evaluate every candidate on the exact same rows as the baseline.
    candidate_metrics: dict[str, dict[str, Any]] = {}

    for name, candidate in candidates.items():
        candidate_times = _validated_timestamps(
            candidate.timestamp_utc,
            f"Candidate {name}",
        )

        if not candidate_times.equals(validation_times):
            raise ValueError(
                f"Candidate {name!r} timestamps do not exactly match "
                "the validation timestamps"
            )

        predictions = _validated_predictions(
            candidate.values,
            len(validation_times),
            f"Candidate {name}",
            classification=data.spec.task == "classification",
        )

        metrics = _calculate_metrics(
            data,
            evaluated_actual,
            predictions[valid_rows],
            threshold,
        )

        _require_finite_primary_score(
            metrics,
            primary_metric,
            f"Candidate {name!r}",
        )

        candidate_metrics[name] = metrics

    # Select the candidate with the lowest finite primary score.
    best_candidate = min(
        candidate_metrics,
        key=lambda name: candidate_metrics[name][primary_metric],
    )

    best_score = float(
        candidate_metrics[best_candidate][primary_metric]
    )

    secondary = None
    if rain_persistence:
        prevalence = float(np.mean(_validate_binary_targets(data.train.y, "Training")))
        secondary = {
            "training_prevalence_v1": _calculate_metrics(
                data, evaluated_actual, np.full(len(evaluated_actual), prevalence), threshold,
            )
        }

    return SelectionResult(
        primary_metric=primary_metric,
        baseline_metrics=baseline_metrics,
        candidate_metrics=candidate_metrics,
        best_candidate=best_candidate,
        best_score=best_score,
        baseline_score=baseline_score,
        promoted=best_score < baseline_score,
        validation_rows=len(validation_times),
        compared_rows=int(valid_rows.sum()),
        excluded_baseline_rows=int((~valid_rows).sum()),
        baseline_version=baseline_version,
        baseline_context=baseline_context,
        secondary_baselines=secondary,
        excluded_baseline_reasons=excluded_reasons,
    )
