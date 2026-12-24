
"""Tests for validation-based model comparison and promotion."""

import numpy as np
import pandas as pd
import pytest

from src.evaluation.selection import (
    CandidatePredictions,
    RAIN_PERSISTENCE_BASELINE,
    evaluate_model_candidates,
)
import src.ingestion.provenance as provenance
from src.features.training_adapter import (
    HorizonMetricTrainingData,
    HorizonTrainingBatch,
    MetricTrainingData,
    SplitCounts,
    TargetSpec,
    TrainingBatch,
    TrainingSources,
)
from src.features.multihorizon_contract import METRIC_SPECS, target_spec


def make_data(
    task="regression",
    circular=False,
    source_column="value",
    target_column="target",
):
    """Create synthetic training data and matching source datasets."""
    timestamps = pd.date_range(
        "2024-01-01",
        periods=8,
        freq="h",
        tz="UTC",
    )

    source = pd.DataFrame({
        "timestamp_utc": timestamps,
        source_column: np.arange(8, dtype=float),
        target_column: np.arange(8, dtype=float),
    })

    spec = TargetSpec(
        source_dataset="weather",
        source_column=source_column,
        target_column=target_column,
        unit="degrees" if circular else "units",
        task=task,
        feature_policy="weather",
        circular=circular,
    )

    if task == "classification":
        train_y = [0.0, 0.0, 1.0, 0.0]
        validation_y = [1.0, 1.0, 0.0, 0.0]
    else:
        train_y = [0.0, 1.0, 2.0, 3.0]
        validation_y = [5.0, 7.0, 9.0, 11.0]

    train = TrainingBatch(
        timestamp_utc=pd.Series(timestamps[:4]),
        X=pd.DataFrame({"hour": [0, 1, 2, 3]}),
        y=pd.Series(train_y),
    )

    validation = TrainingBatch(
        timestamp_utc=pd.Series(timestamps[4:]),
        X=pd.DataFrame({"hour": [4, 5, 6, 7]}),
        y=pd.Series(validation_y),
    )

    data = MetricTrainingData(
        name="test_metric",
        spec=spec,
        train=train,
        validation=validation,
        counts=None,
    )

    sources = TrainingSources(
        weather=source,
        aqi=source.copy(),
        uv=source.copy(),
    )

    return data, sources


def candidate(data, values, timestamps=None):
    """Create candidate predictions using validation timestamps."""
    if timestamps is None:
        timestamps = data.validation.timestamp_utc

    return CandidatePredictions(
        timestamp_utc=timestamps,
        values=np.asarray(values, dtype=float),
    )


def horizon_data(lead, *, task="regression", circular=False):
    """Create one lead-specific validation fixture with sufficient history."""
    timestamps = pd.date_range(
        "2024-01-01",
        periods=36,
        freq="h",
        tz="UTC",
    )
    source_values = np.arange(len(timestamps), dtype=float)
    spec = target_spec(
        (
            "rain_probability"
            if task == "classification"
            else "wind_direction"
            if circular
            else "temperature"
        ),
        lead,
    )
    source = pd.DataFrame({
        "timestamp_utc": timestamps,
        spec.source_column: source_values,
    })
    origins = pd.Series(timestamps[-4:])
    targets = pd.Series(
        source_values[-4:] + lead,
        dtype=float,
    )
    if task == "classification":
        targets = pd.Series([1.0, 1.0, 0.0, 0.0])
    train = HorizonTrainingBatch(
        timestamp_utc=pd.Series(timestamps[:4]),
        target_timestamp_utc=pd.Series(timestamps[:4])
        + pd.Timedelta(hours=lead),
        X=pd.DataFrame({"hour": [0, 1, 2, 3]}),
        y=pd.Series([0.0, 0.0, 1.0, 0.0]) if task == "classification"
        else pd.Series(source_values[:4]),
    )
    validation = HorizonTrainingBatch(
        timestamp_utc=origins.reset_index(drop=True),
        target_timestamp_utc=(
            origins.reset_index(drop=True) + pd.Timedelta(hours=lead)
        ),
        X=pd.DataFrame({"hour": [0, 1, 2, 3]}),
        y=targets.reset_index(drop=True),
    )
    counts = SplitCounts(36, 28, 4, 4, 24, 0, 0, 0)
    data = HorizonMetricTrainingData(
        name=spec.target_column,
        spec=spec,
        train=train,
        validation=validation,
        counts=counts,
    )
    sources = TrainingSources(source, source.copy(), source.copy())
    return data, sources


@pytest.mark.parametrize("context", ["retrospective", "operational"])
@pytest.mark.parametrize("invalid", ["naive", "off_hour"])
def test_evaluator_rejects_invalid_validation_origins(context, invalid):
    data, sources = horizon_data(1)
    origins = data.validation.timestamp_utc
    origins = (
        origins.dt.tz_localize(None)
        if invalid == "naive"
        else origins + pd.Timedelta(minutes=30)
    )
    targets = data.validation.target_timestamp_utc
    targets = (
        targets.dt.tz_localize(None)
        if invalid == "naive"
        else targets + pd.Timedelta(minutes=30)
    )
    data = data._replace(validation=data.validation._replace(
        timestamp_utc=origins, target_timestamp_utc=targets,
    ))
    frame = sources.weather.copy()
    frame["timestamp_utc"] = (
        frame["timestamp_utc"].dt.tz_localize(None)
        if invalid == "naive"
        else frame["timestamp_utc"] + pd.Timedelta(minutes=30)
    )
    sources = sources._replace(weather=frame)
    with pytest.raises(ValueError, match="UTC|hour"):
        evaluate_model_candidates(
            data, sources, {"model": candidate(data, data.validation.y)},
            baseline_context=context,
            operational_records=[None] * len(origins) if context == "operational" else None,
        )


@pytest.mark.parametrize("which", ["target", "candidate", "source"])
def test_evaluator_rejects_invalid_other_timestamps(which):
    data, sources = horizon_data(1)
    predictions = candidate(data, data.validation.y)
    if which == "target":
        data = data._replace(validation=data.validation._replace(
            target_timestamp_utc=data.validation.target_timestamp_utc.dt.tz_localize(None),
        ))
    elif which == "candidate":
        predictions = candidate(
            data, data.validation.y,
            data.validation.timestamp_utc + pd.Timedelta(minutes=30),
        )
    else:
        frame = sources.weather.copy()
        frame["timestamp_utc"] = frame["timestamp_utc"].dt.tz_localize(None)
        sources = sources._replace(weather=frame)
    with pytest.raises(ValueError, match="UTC|hour"):
        evaluate_model_candidates(data, sources, {"model": predictions})


# ---------------------------------------------------------------------
# Regression selection
# ---------------------------------------------------------------------

def test_regression_candidate_beats_persistence_baseline():
    data, sources = make_data()

    result = evaluate_model_candidates(
        data,
        sources,
        {
            "better_model": candidate(data, [5, 7, 9, 11]),
        },
    )

    assert result.promoted is True
    assert result.best_candidate == "better_model"
    assert result.best_score < result.baseline_score
    assert result.primary_metric == "rmse"


def test_regression_candidate_not_promoted_if_worse():
    data, sources = make_data()

    result = evaluate_model_candidates(
        data,
        sources,
        {
            "worse_model": candidate(data, [10, 10, 10, 10]),
        },
    )

    assert result.promoted is False
    assert result.best_candidate == "worse_model"
    assert result.best_score > result.baseline_score


def test_multiple_candidates_select_lowest_score():
    data, sources = make_data()

    result = evaluate_model_candidates(
        data,
        sources,
        {
            "poor_model": candidate(data, [10, 10, 10, 10]),
            "good_model": candidate(data, [5, 7, 9, 11]),
        },
    )

    assert result.best_candidate == "good_model"
    assert (
        result.best_score
        < result.candidate_metrics["poor_model"]["rmse"]
    )


# ---------------------------------------------------------------------
# Timestamp and prediction validation
# ---------------------------------------------------------------------

def test_candidate_must_match_validation_timestamps():
    data, sources = make_data()

    wrong_times = data.validation.timestamp_utc.copy()
    wrong_times.iloc[0] = (
        wrong_times.iloc[0] - pd.Timedelta(hours=1)
    )

    with pytest.raises(ValueError, match="timestamps"):
        evaluate_model_candidates(
            data,
            sources,
            {
                "model": candidate(
                    data,
                    [5, 7, 9, 11],
                    wrong_times,
                ),
            },
        )


def test_candidate_rejects_non_finite_predictions():
    data, sources = make_data()

    with pytest.raises(ValueError, match="finite"):
        evaluate_model_candidates(
            data,
            sources,
            {
                "model": candidate(data, [5, np.nan, 9, 11]),
            },
        )


def test_candidate_rejects_wrong_prediction_length():
    data, sources = make_data()

    with pytest.raises(ValueError, match="rows"):
        evaluate_model_candidates(
            data,
            sources,
            {
                "model": candidate(data, [5, 7, 9]),
            },
        )


def test_missing_persistence_values_are_excluded():
    data, sources = make_data()

    sources.weather.loc[
        sources.weather["timestamp_utc"]
        == data.validation.timestamp_utc.iloc[0],
        "value",
    ] = np.nan

    result = evaluate_model_candidates(
        data,
        sources,
        {
            "model": candidate(data, [5, 7, 9, 11]),
        },
    )

    assert result.compared_rows == 3
    assert result.excluded_baseline_rows == 1
    assert result.promoted is True


def test_no_candidates_raises_error():
    data, sources = make_data()

    with pytest.raises(ValueError):
        evaluate_model_candidates(data, sources, {})


def test_selection_rejects_empty_candidate_name():
    data, sources = make_data()

    with pytest.raises(ValueError, match="Candidate names"):
        evaluate_model_candidates(
            data,
            sources,
            {
                " ": candidate(data, [5, 7, 9, 11]),
            },
        )


# ---------------------------------------------------------------------
# Rain probability classification
# ---------------------------------------------------------------------

def test_rain_probability_uses_training_prevalence_baseline():
    data, sources = make_data(task="classification")

    result = evaluate_model_candidates(
        data,
        sources,
        {
            "model": candidate(data, [0.8, 0.8, 0.2, 0.2]),
        },
    )

    assert result.primary_metric == "brier_score"
    assert result.baseline_score == pytest.approx(0.3125)
    assert result.validation_rows == 4


def test_classification_rejects_non_binary_training_labels():
    data, sources = make_data(task="classification")

    data = data._replace(
        train=data.train._replace(
            y=pd.Series([0.0, 0.5, 1.0, 0.0])
        )
    )

    with pytest.raises(ValueError, match="only 0 and 1"):
        evaluate_model_candidates(
            data,
            sources,
            {
                "model": candidate(data, [0.8, 0.8, 0.2, 0.2]),
            },
        )


def test_classification_rejects_non_binary_validation_labels():
    data, sources = make_data(task="classification")

    data = data._replace(
        validation=data.validation._replace(
            y=pd.Series([1.0, 0.5, 0.0, 0.0])
        )
    )

    with pytest.raises(ValueError, match="only 0 and 1"):
        evaluate_model_candidates(
            data,
            sources,
            {
                "model": candidate(data, [0.8, 0.8, 0.2, 0.2]),
            },
        )


def test_classification_rejects_probability_outside_range():
    data, sources = make_data(task="classification")

    with pytest.raises(ValueError, match="between 0 and 1"):
        evaluate_model_candidates(
            data,
            sources,
            {
                "model": candidate(data, [0.8, 1.2, 0.2, 0.2]),
            },
        )


def test_selection_rejects_non_finite_threshold():
    data, sources = make_data(task="classification")

    with pytest.raises(ValueError, match="threshold"):
        evaluate_model_candidates(
            data,
            sources,
            {
                "model": candidate(data, [0.8, 0.8, 0.2, 0.2]),
            },
            threshold=float("nan"),
        )


# ---------------------------------------------------------------------
# Circular wind-direction selection
# ---------------------------------------------------------------------

def test_wind_direction_uses_circular_rmse():
    data, sources = make_data(
        circular=True,
        source_column="direction",
    )

    directions = [350.0, 355.0, 0.0, 5.0]

    sources.weather["direction"] = [
        350, 355, 0, 5, 350, 355, 0, 5
    ]

    data = data._replace(
        validation=data.validation._replace(
            y=pd.Series(directions)
        )
    )

    result = evaluate_model_candidates(
        data,
        sources,
        {
            "model": candidate(data, directions),
        },
    )

    assert result.primary_metric == "circular_rmse_deg"
    assert result.best_score == pytest.approx(0.0)


@pytest.mark.parametrize("lead", [1, 2, 23, 24])
def test_horizon_regression_baseline_uses_origin_plus_lead_minus_24(lead):
    data, sources = horizon_data(lead)
    validation_origins = pd.to_datetime(data.validation.timestamp_utc, utc=True)
    expected_times = validation_origins + pd.Timedelta(hours=lead - 24)
    source = sources.weather.set_index("timestamp_utc")[data.spec.source_column]
    expected = source.reindex(expected_times).to_numpy()
    candidate_values = expected.copy()

    result = evaluate_model_candidates(
        data,
        sources,
        {"model": candidate(data, candidate_values)},
    )

    assert result.baseline_metrics["rmse"] == pytest.approx(
        np.sqrt(np.mean((data.validation.y.to_numpy() - expected) ** 2))
    )
    assert (expected_times <= validation_origins).all()


def test_horizon_baseline_drops_matching_rows_when_observation_missing():
    data, sources = horizon_data(1)
    baseline_time = (
        data.validation.timestamp_utc.iloc[0]
        - pd.Timedelta(hours=23)
    )
    sources.weather.loc[
        sources.weather["timestamp_utc"].eq(baseline_time),
        data.spec.source_column,
    ] = np.nan

    result = evaluate_model_candidates(
        data,
        sources,
        {"model": candidate(data, [0.0, 0.0, 0.0, 0.0])},
    )

    assert result.compared_rows == 3
    assert result.excluded_baseline_rows == 1


def test_horizon_rain_baseline_uses_training_prevalence_only():
    data, sources = horizon_data(7, task="classification")
    original_validation = data.validation.y.copy()
    data = data._replace(
        validation=data.validation._replace(
            y=pd.Series([0.0, 1.0, 0.0, 1.0])
        )
    )

    result = evaluate_model_candidates(
        data,
        sources,
        {"model": candidate(data, [0.25, 0.25, 0.25, 0.25])},
    )

    assert result.baseline_score == pytest.approx(0.3125)
    assert not original_validation.equals(data.validation.y)


def test_horizon_target_timestamps_must_equal_origin_plus_lead():
    data, sources = horizon_data(5)
    changed_targets = data.validation.target_timestamp_utc.copy()
    changed_targets.iloc[0] -= pd.Timedelta(hours=1)
    changed = data._replace(
        validation=data.validation._replace(
            target_timestamp_utc=changed_targets
        )
    )

    with pytest.raises(ValueError, match="origin plus forecast horizon"):
        evaluate_model_candidates(
            changed,
            sources,
            {"model": candidate(changed, [0.0, 0.0, 0.0, 0.0])},
        )


@pytest.mark.parametrize("lead", [1, 12, 24])
def test_versioned_rain_persistence_threshold_and_common_mask(lead):
    data, sources = horizon_data(lead, task="classification")
    times = pd.to_datetime(data.validation.timestamp_utc, utc=True) + pd.Timedelta(hours=lead - 24)
    for timestamp, value in zip(times, [0.099, 0.1, np.nan, 0.2], strict=True):
        sources.weather.loc[
            sources.weather["timestamp_utc"].eq(timestamp), data.spec.source_column,
        ] = value
    result = evaluate_model_candidates(
        data, sources,
        {
            "good": candidate(data, [0.8, 0.8, 0.9, 0.2]),
            "dry": candidate(data, [0.0, 0.0, 0.0, 0.0]),
        },
        baseline_version=RAIN_PERSISTENCE_BASELINE,
    )
    assert result.baseline_version == RAIN_PERSISTENCE_BASELINE
    assert result.baseline_context == "retrospective"
    assert result.compared_rows == 3
    assert result.excluded_baseline_rows == 1
    assert result.baseline_score == pytest.approx(2 / 3)
    assert result.candidate_metrics["good"]["brier_score"] == pytest.approx(0.04)
    assert result.candidate_metrics["dry"]["brier_score"] == pytest.approx(2 / 3)
    assert result.secondary_baselines["training_prevalence_v1"]["brier_score"] == pytest.approx(19 / 48)
    legacy = evaluate_model_candidates(
        data, sources, {"good": candidate(data, [0.8, 0.8, 0.9, 0.2])},
    )
    assert legacy.baseline_version == "legacy_v1"
    assert legacy.compared_rows == 4
    assert legacy.baseline_score == pytest.approx(0.3125)


def test_operational_rain_comparison_requires_evidence_and_common_mask(monkeypatch):
    data, sources = horizon_data(12, task="classification")
    inputs = {("test", "sensor", "precipitation"): ("mm", "preceding_hour", "observation")}
    baselines = {("weather", "era5_precipitation_mm", "test", "sensor", "precipitation"): "hourly_accumulation"}
    monkeypatch.setattr(provenance, "APPROVED_OPERATIONAL_INPUTS", inputs)
    monkeypatch.setattr(provenance, "APPROVED_OPERATIONAL_BASELINES", baselines)
    records = []
    for origin, value in zip(data.validation.timestamp_utc, [0.0, 0.1, 0.0, 0.2], strict=True):
        end = origin - pd.Timedelta(hours=12)
        records.append({
            "source": "test", "product": "sensor", "variable": "precipitation",
            "unit": "mm", "quality_status": "valid", "data_kind": "observation",
            "value": value, "statistic_type": "hourly_accumulation",
            "valid_time_utc": end, "interval_start_utc": end - pd.Timedelta(hours=1),
            "interval_end_utc": end, "publication_time_utc": end + pd.Timedelta(minutes=1),
            "request_started_at_utc": end + pd.Timedelta(minutes=2),
            "response_received_at_utc": end + pd.Timedelta(minutes=3),
            "validation_completed_at_utc": end + pd.Timedelta(minutes=4),
            "available_at_utc": end + pd.Timedelta(minutes=5),
            "source_vintage_utc": None,
        })
    records[0] = None
    records[3]["available_at_utc"] = data.validation.timestamp_utc.iloc[3] + pd.Timedelta(seconds=1)
    result = evaluate_model_candidates(
        data, sources,
        {
            "good": candidate(data, [0.5, 0.8, 0.2, 0.5]),
            "dry": candidate(data, [0.0, 0.0, 0.0, 0.0]),
        },
        baseline_version=RAIN_PERSISTENCE_BASELINE,
        baseline_context="operational",
        operational_records=records,
    )
    assert result.baseline_context == "operational"
    assert result.compared_rows == 2 and result.excluded_baseline_rows == 2
    assert result.baseline_score == 0.0
    assert result.candidate_metrics["good"]["brier_score"] == pytest.approx(0.04)
    assert result.candidate_metrics["dry"]["brier_score"] == pytest.approx(0.5)
    assert sum(result.excluded_baseline_reasons.values()) == 2
    with pytest.raises(ValueError, match="requires baseline availability records"):
        evaluate_model_candidates(
            data, sources, {"good": candidate(data, [0.5, 0.8, 0.2, 0.5])},
            baseline_version=RAIN_PERSISTENCE_BASELINE, baseline_context="operational",
        )


def test_horizon_wind_baseline_uses_circular_error_across_north():
    data, sources = horizon_data(24, circular=True)
    actual = [1.0, 359.0, 1.0, 359.0]
    data = data._replace(validation=data.validation._replace(y=pd.Series(actual)))
    for timestamp, value in zip(
        data.validation.timestamp_utc, [359.0, 1.0, 359.0, 1.0], strict=True,
    ):
        sources.weather.loc[
            sources.weather["timestamp_utc"].eq(timestamp), data.spec.source_column,
        ] = value
    result = evaluate_model_candidates(
        data, sources, {"perfect": candidate(data, actual)},
    )
    assert result.primary_metric == "circular_rmse_deg"
    assert result.baseline_score == pytest.approx(2.0)
    assert result.best_score == 0.0


@pytest.mark.parametrize("metric", tuple(METRIC_SPECS))
@pytest.mark.parametrize("lead", [1, 12, 24])
def test_all_pathways_use_same_valid_hour_previous_day(metric, lead):
    spec = target_spec(metric, lead)
    data, sources = horizon_data(
        lead, task=spec.task, circular=spec.circular,
    )
    source = sources.weather.rename(columns={data.spec.source_column: spec.source_column})
    sources = TrainingSources(source, source.copy(), source.copy())
    data = data._replace(name=spec.target_column, spec=spec)
    times = pd.to_datetime(data.validation.timestamp_utc, utc=True) + pd.Timedelta(hours=lead - 24)
    values = source.set_index("timestamp_utc")[spec.source_column].reindex(times).to_numpy()
    actual = data.validation.y.to_numpy()
    version = RAIN_PERSISTENCE_BASELINE if spec.task == "classification" else "legacy_v1"
    result = evaluate_model_candidates(
        data, sources, {"perfect": candidate(data, actual)}, baseline_version=version,
    )
    if spec.task == "classification":
        expected = np.mean(((values >= 0.1).astype(float) - actual) ** 2)
    elif spec.circular:
        expected = np.sqrt(np.mean((((values - actual + 180) % 360) - 180) ** 2))
    else:
        expected = np.sqrt(np.mean((values - actual) ** 2))
    assert result.baseline_score == pytest.approx(expected)


def test_operational_lead24_excludes_late_observation(monkeypatch):
    data, sources = horizon_data(24)
    inputs = {("test", "sensor", "temperature_2m"): ("°C", "instant", "observation")}
    baselines = {("weather", "era5_temperature_2m_c", "test", "sensor", "temperature_2m"): "instantaneous"}
    monkeypatch.setattr(provenance, "APPROVED_OPERATIONAL_INPUTS", inputs)
    monkeypatch.setattr(provenance, "APPROVED_OPERATIONAL_BASELINES", baselines)
    records = [{
        "source": "test", "product": "sensor", "variable": "temperature_2m",
        "unit": "°C", "quality_status": "valid", "data_kind": "observation",
        "value": 10.0, "statistic_type": "instantaneous",
        "valid_time_utc": origin, "interval_start_utc": origin, "interval_end_utc": origin,
        "publication_time_utc": origin, "request_started_at_utc": origin,
        "response_received_at_utc": origin, "validation_completed_at_utc": origin,
        "available_at_utc": origin, "source_vintage_utc": None,
    } for origin in data.validation.timestamp_utc]
    records[0]["available_at_utc"] += pd.Timedelta(seconds=1)
    result = evaluate_model_candidates(
        data, sources, {"perfect": candidate(data, data.validation.y)},
        baseline_context="operational", operational_records=records,
    )
    assert result.compared_rows == 3
    assert result.excluded_baseline_rows == 1
    assert sum(result.excluded_baseline_reasons.values()) == 1


def test_operational_baseline_cannot_use_unapproved_retrospective_values():
    data, sources = horizon_data(1)
    records = [{"source": "unapproved", "product": "archive", "variable": "temperature_2m"}] * 4
    with pytest.raises(ValueError, match="Baseline source is not approved"):
        evaluate_model_candidates(
            data, sources, {"perfect": candidate(data, data.validation.y)},
            baseline_context="operational", operational_records=records,
        )
