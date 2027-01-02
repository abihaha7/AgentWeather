import argparse
import hashlib
import json
from dataclasses import asdict, dataclass, replace
from functools import partial
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import joblib
import numpy as np
import pandas as pd
import pytest

from src.features.forecast_feature_policy import FEATURE_POLICIES, GuardedForecastModel
from src.features.multihorizon_contract import (
    HORIZONS,
    HORIZON_TARGET_SPECS,
    METRIC_SPECS,
)
from src.features.training_adapter import (
    HorizonMetricTrainingData,
    HorizonTrainingBatch,
    SplitCounts,
    TrainingSources,
)
from src.models.horizon_training import (
    HorizonCandidateResult,
    HorizonLeadFailure,
    train_horizon_candidates,
    train_metric_horizon_bundle,
)
from src.models.classical.trainer import BoundedRegressionModel, CircularDirectionModel
from src.models.forecast_bundle import (
    build_bundle_metadata,
    load_bundle_artifact,
    save_bundle_artifact,
)
import src.models.horizon_training as horizon_training
from src.models.inspection_provenance import mark_inspection_models
import src.features.training_adapter as training_adapter
import scripts.train_horizon_bundles as cli
import scripts.train_from_hopsworks as artifact_runner


class DummyModel:
    def __init__(self, value=1.0):
        self.value = value

    def predict(self, frame):
        return np.asarray([self.value])


class Unserializable:
    def __reduce__(self):
        raise TypeError("synthetic serialization failure")


class ReloadChangesBoundsModel(BoundedRegressionModel):
    def __setstate__(self, state):
        self.__dict__.update(state)
        self.maximum = 99.0


def _synthetic_data(spec):
    times = pd.date_range("2024-01-01", periods=60, freq="h", tz="UTC")
    origins = times[-8:-4]
    baseline_times = origins + pd.Timedelta(hours=spec.lead - 24)
    positions = pd.DatetimeIndex(times).get_indexer(baseline_times)
    source_values = np.arange(len(times), dtype=float)

    if spec.task == "classification":
        actual = pd.Series([0.0, 1.0, 0.0, 1.0])
    else:
        actual = pd.Series(
            source_values[positions] + (2.0 + spec.lead / 100.0)
        )
        if spec.circular:
            actual = pd.Series((actual * 7.0) % 360.0)

    train_y = (
        pd.Series([0.0, 0.0, 1.0, 1.0])
        if spec.task == "classification"
        else pd.Series([1.0, 2.0, 3.0, 4.0])
    )
    train_times = pd.Series(times[:4])
    feature_names = tuple(FEATURE_POLICIES[spec.feature_policy])

    train = HorizonTrainingBatch(
        timestamp_utc=train_times,
        target_timestamp_utc=train_times + pd.Timedelta(hours=spec.lead),
        X=pd.DataFrame(np.zeros((4, 11)), columns=feature_names),
        y=train_y,
    )
    validation = HorizonTrainingBatch(
        timestamp_utc=pd.Series(origins),
        target_timestamp_utc=pd.Series(origins) + pd.Timedelta(
            hours=spec.lead
        ),
        X=pd.DataFrame(np.ones((4, 11)), columns=feature_names),
        y=actual.reset_index(drop=True),
    )

    return HorizonMetricTrainingData(
        name=spec.target_column,
        spec=spec,
        train=train,
        validation=validation,
        counts=SplitCounts(60, 4, 4, 4, 0, 0, 0, 0),
    )


def _synthetic_sources():
    times = pd.date_range("2024-01-01", periods=60, freq="h", tz="UTC")
    values = np.arange(len(times), dtype=float)
    columns = {
        spec.source_column
        for spec in HORIZON_TARGET_SPECS.values()
    }
    frame = {"timestamp_utc": times}

    for column in columns:
        frame[column] = values

    source = pd.DataFrame(frame)
    return TrainingSources(source, source.copy(), source.copy())


def _fake_candidates(data, sources, **kwargs):
    predictions = data.validation.y.to_numpy(dtype=float)
    ridge_model = DummyModel(float(predictions[0]))

    if data.spec.circular:
        ridge_model = CircularDirectionModel(
            GuardedForecastModel(
                ridge_model,
                data.spec.feature_policy,
                FEATURE_POLICIES[data.spec.feature_policy],
            ),
            GuardedForecastModel(
                DummyModel(1.0),
                data.spec.feature_policy,
                FEATURE_POLICIES[data.spec.feature_policy],
            ),
        )
    elif data.spec.task == "regression":
        ridge_model = BoundedRegressionModel(
            ridge_model,
            data.spec.feature_policy,
            FEATURE_POLICIES[data.spec.feature_policy],
            data.spec.minimum,
            data.spec.maximum,
        )
    else:
        ridge_model = GuardedForecastModel(
            ridge_model,
            data.spec.feature_policy,
            FEATURE_POLICIES[data.spec.feature_policy],
        )

    candidates = {
        "ridge": HorizonCandidateResult(
            "ridge",
            ridge_model,
            predictions,
            True,
        ),
        "lstm": HorizonCandidateResult(
            "lstm",
            DummyModel(float(predictions[0])),
            predictions,
            True,
            training_boundaries={
                "fit_start_utc": "2023-01-01T00:00:00+00:00",
                "fit_end_utc": "2023-10-31T23:00:00+00:00",
                "early_stopping_start_utc": (
                    "2023-11-01T00:00:00+00:00"
                ),
                "early_stopping_end_utc": "2023-12-30T23:00:00+00:00",
            },
        ),
    }

    if data.spec.task != "classification":
        candidates["sarimax"] = HorizonCandidateResult(
            "sarimax",
            DummyModel(float(predictions[0])),
            predictions,
            False,
            ("requires approved historical source state",),
        )

    return candidates, {}


@pytest.fixture
def mocked_orchestration(monkeypatch):
    monkeypatch.setattr(
        horizon_training,
        "prepare_horizon_sources",
        lambda sources: sources,
    )
    monkeypatch.setattr(
        horizon_training,
        "assemble_horizon_training_data",
        lambda sources, target: _synthetic_data(
            HORIZON_TARGET_SPECS[target]
        ),
    )
    return _synthetic_sources()


@pytest.mark.parametrize("metric", tuple(METRIC_SPECS))
def test_orchestration_builds_complete_24_member_bundle(
    mocked_orchestration,
    metric,
):
    report = train_metric_horizon_bundle(
        metric,
        mocked_orchestration,
        candidate_trainer=_fake_candidates,
    )

    assert report.complete is True
    assert len(report.leads) == 24
    assert report.bundle is not None
    assert set(report.bundle.members) == set(HORIZONS)
    assert report.bundle_status == "validated"
    assert all(not lead.promoted for lead in report.leads)
    assert all(lead.operationally_eligible for lead in report.leads)

    for lead in report.leads:
        assert "sarimax" not in (
            lead.selected_family,
        ) if lead.candidate_families else True


def test_invalid_selected_member_cannot_be_promoted_to_bundle_or_written(
    mocked_orchestration, tmp_path,
):
    def incompatible_candidates(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)
        candidates["ridge"].model._features = ("hour",)
        return candidates, failures

    destination = tmp_path / "not-created"
    callbacks = []
    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=incompatible_candidates,
        artifact_root=destination,
        progress=lambda _: None,
        lead_report_callback=callbacks.append,
    )

    assert not report.complete
    assert all(
        lead.lead_failure.stage == "bundle_validation"
        for lead in report.leads
    )
    assert all(
        not lead.promoted and not lead.operationally_eligible
        for lead in callbacks
    )
    assert not destination.exists()


def test_partial_hidden_guard_cannot_be_promoted_or_persisted(
    mocked_orchestration, tmp_path,
):
    def incompatible_candidates(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)
        invalid = GuardedForecastModel(DummyModel(), "weather", ("hour",))
        candidates["ridge"].model._estimator = SimpleNamespace(
            predict=partial(invalid.predict)
        )
        return candidates, failures

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=incompatible_candidates,
        artifact_root=tmp_path,
        progress=lambda _: None,
    )

    assert not report.complete and report.saved_artifact is None
    assert all(
        lead.lead_failure.stage == "bundle_validation"
        for lead in report.leads
    )
    assert all(not lead.promoted for lead in report.leads)
    assert not list(tmp_path.iterdir())


def test_partial_run_never_promotes_selected_or_invalid_candidate(
    mocked_orchestration,
):
    def incompatible_candidates(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)
        candidates["ridge"].model._features = ("hour",)
        return candidates, failures

    for trainer in (_fake_candidates, incompatible_candidates):
        callbacks = []
        report = train_metric_horizon_bundle(
            "temperature",
            mocked_orchestration,
            horizons=(1,),
            candidate_trainer=trainer,
            progress=lambda _: None,
            lead_report_callback=callbacks.append,
        )
        lead = report.leads[0]

        assert not report.complete and report.bundle is None
        assert not lead.promoted
        assert lead.operationally_eligible is (trainer is _fake_candidates)
        assert (
            lead.candidate_operational_eligibility["ridge"]
            is (trainer is _fake_candidates)
        )
        assert lead.promotion_status == "not_promoted"
        assert lead.operational_selection.promoted
        assert callbacks == [lead]

        if trainer is incompatible_candidates:
            assert lead.lead_failure.stage == "bundle_validation"
        else:
            assert lead.lead_failure is None


def test_eligible_candidate_losing_to_baseline_keeps_lead_eligibility(
    mocked_orchestration,
):
    def candidates_that_lose(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)

        for family, candidate in tuple(candidates.items()):
            candidates[family] = replace(
                candidate,
                predictions=np.asarray(
                    candidate.predictions,
                    dtype=float,
                ) + 100.0,
            )

        return candidates, failures

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=candidates_that_lose,
        progress=lambda _: None,
    )

    lead = report.leads[0]

    assert lead.operational_selection is not None
    assert not lead.operational_selection.promoted
    assert lead.selected_family is None
    assert any(lead.candidate_operational_eligibility.values())
    assert lead.operationally_eligible is True
    assert lead.promoted is False
    assert lead.promotion_status == "not_promoted"


def test_nonselected_invalid_candidate_is_reported_ineligible(
    mocked_orchestration,
):
    def candidates_with_invalid_alternative(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)
        invalid = BoundedRegressionModel(
            DummyModel(),
            data.spec.feature_policy,
            ("hour",),
            data.spec.minimum,
            data.spec.maximum,
        )
        candidates["random_forest"] = replace(
            candidates["ridge"],
            model_family="random_forest",
            model=invalid,
            predictions=np.asarray(data.validation.y, dtype=float) + 10.0,
        )
        return candidates, failures

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=candidates_with_invalid_alternative,
        progress=lambda _: None,
    )
    lead = report.leads[0]

    assert lead.selected_family == "ridge"
    assert lead.candidate_operational_eligibility["ridge"] is True
    assert lead.candidate_operational_eligibility["random_forest"] is False
    assert not lead.promoted


def test_unguarded_legacy_candidate_cannot_be_promoted(mocked_orchestration):
    def legacy_candidates(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)
        candidates["ridge"] = replace(
            candidates["ridge"],
            model=DummyModel(),
        )
        return candidates, failures

    callbacks = []
    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=legacy_candidates,
        progress=lambda _: None,
        lead_report_callback=callbacks.append,
    )

    assert report.leads[0].lead_failure.stage == "bundle_validation"
    assert not callbacks[0].promoted and not callbacks[0].operationally_eligible
    assert callbacks[0].operational_selection.promoted


@pytest.mark.parametrize("wrapper", ["direct", "guard", "class", "partial"])
def test_inspection_model_is_excluded_from_operational_selection(
    mocked_orchestration, wrapper,
):
    def inspection_candidates(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)
        candidate = candidates["ridge"]
        mark_inspection_models(candidate.model)
        model = candidate.model

        if wrapper == "class":
            class Holder:
                nested = model

                def predict(self, frame):
                    return self.nested.predict(frame)

            model = Holder()
        elif wrapper == "partial":
            model = SimpleNamespace(predict=partial(model.predict))

        if wrapper != "direct":
            model = BoundedRegressionModel(
                model,
                data.spec.feature_policy,
                FEATURE_POLICIES[data.spec.feature_policy],
                data.spec.minimum,
                data.spec.maximum,
            )

        candidates["ridge"] = replace(candidate, model=model)
        candidates.pop("lstm")
        return candidates, failures

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=inspection_candidates,
        progress=lambda _: None,
    )
    lead = report.leads[0]

    assert "ridge" in lead.research_selection.candidate_metrics
    assert lead.operational_selection is None
    assert lead.candidate_operational_eligibility["ridge"] is False
    assert not lead.promoted


def test_changed_bounds_on_reload_is_persisted_pending_without_promotion(
    mocked_orchestration, tmp_path,
):
    def changed_candidates(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)
        candidates["ridge"] = replace(
            candidates["ridge"],
            model=ReloadChangesBoundsModel(
                DummyModel(),
                data.spec.feature_policy,
                FEATURE_POLICIES[data.spec.feature_policy],
                0.0,
                100.0,
            ),
        )
        return candidates, failures

    callbacks = []
    report = train_metric_horizon_bundle(
        "humidity",
        mocked_orchestration,
        candidate_trainer=changed_candidates,
        artifact_root=tmp_path,
        progress=lambda _: None,
        lead_report_callback=callbacks.append,
    )

    assert report.saved_artifact is not None
    assert report.bundle_status == "validated"
    assert report.bundle_failure.stage == "reload_validation"
    assert all(not lead.promoted for lead in callbacks)
    assert all(lead.operationally_eligible for lead in callbacks)

    with pytest.raises(ValueError, match="Pending bundle"):
        load_bundle_artifact(report.saved_artifact)


def test_full_run_callbacks_are_pending_until_bundle_is_saved(
    mocked_orchestration, tmp_path,
):
    callbacks = []
    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=_fake_candidates,
        progress=lambda _: None,
        lead_report_callback=callbacks.append,
        artifact_root=tmp_path,
    )

    assert report.complete
    assert len(callbacks) == 48
    assert all(
        item.promotion_status == "pending"
        for item in callbacks[:24]
    )
    assert all(
        not item.promoted and item.operationally_eligible
        for item in callbacks[:24]
    )
    assert callbacks[24:] == list(report.leads)
    assert all(
        item.promotion_status == "promoted" and item.promoted
        for item in callbacks[24:]
    )


def test_full_run_without_destination_is_validated_but_not_promoted(
    mocked_orchestration,
):
    def unserializable_candidates(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)
        candidates["ridge"].model.broken = Unserializable()
        return candidates, failures

    callbacks = []
    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=unserializable_candidates,
        progress=lambda _: None,
        lead_report_callback=callbacks.append,
    )

    assert report.complete and report.bundle_status == "validated"
    assert report.saved_artifact is None
    assert report.serialization_status == "not_attempted"
    assert all(
        lead.promotion_status == "validated" and not lead.promoted
        for lead in report.leads
    )
    assert all(
        not member.promoted and member.baseline_won
        for member in report.bundle.members.values()
    )
    assert all(
        not member["promoted"]
        for member in build_bundle_metadata(report.bundle)["members"].values()
    )

    with pytest.raises(TypeError, match="synthetic serialization failure"):
        joblib.dump(report.bundle, BytesIO())

    assert callbacks[24:] == list(report.leads)


def test_serialization_failure_preserves_evidence_without_promotion(
    mocked_orchestration, tmp_path,
):
    def unserializable_candidates(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)
        candidates["ridge"].model.broken = Unserializable()
        return candidates, failures

    callbacks = []
    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=unserializable_candidates,
        artifact_root=tmp_path,
        progress=lambda _: None,
        lead_report_callback=callbacks.append,
    )

    assert report.complete and report.bundle_status == "validated"
    assert report.saved_artifact is None
    assert report.serialization_status == "failed"
    assert report.bundle_failure.stage == "serialization"
    assert report.bundle_failure.exception_type == "TypeError"
    assert all(not member.promoted for member in report.bundle.members.values())
    assert all(
        lead.selected_family and lead.validation_metrics
        for lead in report.leads
    )
    assert all(
        lead.bundle_failure == report.bundle_failure
        for lead in report.leads
    )
    assert all(not lead.promoted for lead in callbacks)
    assert not (tmp_path / "temperature" / "v1").exists()
    assert (
        not (tmp_path / "temperature").exists()
        or not list((tmp_path / "temperature").iterdir())
    )


def test_persistence_failure_preserves_unpromoted_final_reports(
    mocked_orchestration, monkeypatch, tmp_path,
):
    def fail_save(*args, **kwargs):
        raise OSError("synthetic write failure")

    monkeypatch.setattr(horizon_training, "save_bundle_artifact", fail_save)
    callbacks = []
    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=_fake_candidates,
        artifact_root=tmp_path,
        progress=lambda _: None,
        lead_report_callback=callbacks.append,
    )

    assert report.bundle_status == "validated"
    assert report.saved_artifact is None
    assert report.bundle_failure.stage == "persistence"
    assert report.serialization_status == "unknown"
    assert all(not lead.promoted for lead in callbacks)
    assert callbacks[24:] == list(report.leads)


def test_final_callback_failure_is_recorded_without_retry_or_artifact_loss(
    mocked_orchestration, tmp_path,
):
    deliveries = []

    def callback(lead):
        deliveries.append((lead.horizon, lead.promotion_status))
        if lead.horizon == 3 and lead.promotion_status == "promoted":
            raise OSError("synthetic callback failure")

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=_fake_candidates,
        artifact_root=tmp_path,
        progress=lambda _: None,
        lead_report_callback=callback,
    )

    assert report.bundle_status == "promoted"
    assert report.saved_artifact is not None
    load_bundle_artifact(report.saved_artifact)
    assert len(report.callback_failures) == 1

    failure = report.callback_failures[0]
    assert (
        failure.horizon,
        failure.promotion_status,
        failure.exception_type,
    ) == (3, "promoted", "OSError")
    assert deliveries.count((3, "promoted")) == 1
    assert len(deliveries) == 48


def test_baseline_context_survives_selection_promotion_and_bundle_serialization(
    mocked_orchestration, tmp_path,
):
    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=_fake_candidates,
        progress=lambda _: None,
        artifact_root=tmp_path / "root",
    )

    assert report.bundle is not None

    for lead in report.leads:
        assert lead.operational_selection.baseline_context == "retrospective"
        assert lead.baseline_context == "retrospective"
        assert lead.baseline_version == "legacy_v1"
        assert lead.operationally_eligible
        assert asdict(lead)["baseline_context"] == "retrospective"

    metadata = build_bundle_metadata(report.bundle)
    path = save_bundle_artifact(
        report.bundle,
        tmp_path / "synthetic-bundle",
    )
    loaded, manifest = load_bundle_artifact(path)

    for horizon in HORIZONS:
        for member in (
            metadata["members"][str(horizon)],
            manifest["members"][str(horizon)],
        ):
            assert member["baseline_context"] == "retrospective"
            assert member["baseline_version"] == "legacy_v1"
            assert member["operationally_eligible"] is True

        assert loaded.members[horizon].baseline_context == "retrospective"
        assert loaded.members[horizon].baseline_version == "legacy_v1"

    lead = report.leads[0]
    selection = lead.operational_selection
    data = _synthetic_data(HORIZON_TARGET_SPECS[lead.target_column])
    model_metadata = artifact_runner.build_artifact_metadata(
        lead.target_column,
        lead.selected_family,
        data,
        selection,
        lead.validation_metrics,
    )
    assert model_metadata["baseline_context"] == "retrospective"
    assert model_metadata["baseline_version"] == "legacy_v1"


def test_one_unpromoted_lead_makes_bundle_incomplete(mocked_orchestration):
    def failing_candidate(data, sources, **kwargs):
        actual = data.validation.y.to_numpy(dtype=float)

        if data.spec.lead == 7:
            prediction = np.asarray([actual[0], 999, 999, 999])
        else:
            prediction = actual

        return {
            "ridge": HorizonCandidateResult(
                "ridge",
                DummyModel(),
                prediction,
                True,
            )
        }, {}

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=failing_candidate,
    )

    assert report.complete is False
    assert report.bundle is None

    failed = next(lead for lead in report.leads if lead.horizon == 7)
    assert failed.promoted is False
    assert failed.selected_family is None


def test_candidate_failures_and_research_only_winner_are_reported(
    mocked_orchestration,
):
    def sarimax_only(data, sources, **kwargs):
        predictions = data.validation.y.to_numpy(dtype=float)
        return {
            "sarimax": HorizonCandidateResult(
                "sarimax",
                DummyModel(),
                predictions,
                False,
                ("historical state",),
            )
        }, {"ridge": "RuntimeError: deliberate"}

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=sarimax_only,
    )
    lead = report.leads[0]

    assert lead.research_selection is not None
    assert lead.research_selection.promoted is True
    assert lead.operational_selection is None
    assert lead.selected_family is None
    assert lead.candidate_failures["ridge"].startswith("RuntimeError")
    assert report.complete is False


def test_cli_is_dry_plan_by_default_and_never_loads_training(
    capsys, monkeypatch,
):
    monkeypatch.setattr(
        cli,
        "load_training_sources",
        lambda: (_ for _ in ()).throw(
            AssertionError("dry plan must not load sources")
        ),
    )
    args = argparse.Namespace(
        metric=["temperature"],
        lead=None,
        execute=False,
        save_bundles=False,
        bundle_version=1,
        artifact_root=Path("unused"),
        lstm_epochs=1,
        lstm_batch_size=1,
        sarimax_maxiter=1,
        skip_lstm=False,
        skip_sarimax=False,
    )

    assert cli.run(args) == 0
    output = capsys.readouterr().out
    assert "DRY PLAN ONLY" in output
    assert '"random_forest_n_jobs": 1' in output

    for name in cli._CONTROLLED_THREAD_LIMITS:
        assert f'"{name}": "1"' in output


def test_thread_limits_are_configured_before_numpy_import():
    script = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "train_horizon_bundles.py"
    )
    source = script.read_text(encoding="utf-8")
    configure_call = source.index("configure_native_thread_limits()")
    numpy_import = source.index("import numpy as np")

    assert configure_call < numpy_import
    assert all(
        cli._CONTROLLED_THREAD_LIMITS[name] == "1"
        for name in (
            "OPENBLAS_NUM_THREADS",
            "OMP_NUM_THREADS",
            "MKL_NUM_THREADS",
            "NUMEXPR_NUM_THREADS",
            "TF_NUM_INTRAOP_THREADS",
            "TF_NUM_INTEROP_THREADS",
        )
    )


def test_invalid_horizons_are_rejected_before_training(mocked_orchestration):
    with pytest.raises(ValueError, match="Horizons"):
        train_metric_horizon_bundle(
            "temperature",
            mocked_orchestration,
            horizons=(1, 1),
            candidate_trainer=_fake_candidates,
        )


def test_controlled_candidate_logging_and_random_forest_jobs():
    spec = HORIZON_TARGET_SPECS["target_temperature_t01_c"]
    data = _synthetic_data(spec)
    sources = _synthetic_sources()
    events = []
    calls = []

    def classical(data, family, **kwargs):
        calls.append((family, kwargs.get("random_forest_n_jobs")))
        return SimpleNamespace(
            model=DummyModel(),
            validation_predictions=data.validation.y.to_numpy(),
        )

    def lstm(data, **kwargs):
        kwargs["progress"]("tensorflow_import_complete")
        kwargs["progress"]("lstm_model_construction_complete")
        kwargs["progress"]("lstm_fitting_start")
        kwargs["progress"]("lstm_fitting_complete")
        kwargs["progress"]("lstm_prediction_start")
        kwargs["progress"]("lstm_prediction_complete")
        return SimpleNamespace(
            model=DummyModel(),
            validation_predictions=data.validation.y.to_numpy(),
        )

    candidates, failures = train_horizon_candidates(
        data,
        sources,
        include_sarimax=False,
        random_forest_n_jobs=1,
        progress=events.append,
        classical_trainer=classical,
        lstm_trainer=lstm,
    )

    assert failures == {}
    assert set(candidates) == {"ridge", "random_forest", "lstm"}
    assert calls == [("ridge", 1), ("random_forest", 1)]
    assert any("metric" not in event for event in events)

    required = (
        "tensorflow_import_complete",
        "lstm_model_construction_complete",
        "lstm_fitting_start",
        "lstm_fitting_complete",
        "lstm_prediction_start",
        "lstm_prediction_complete",
        "candidate_evaluation_complete",
        "candidate_cleanup_complete",
    )
    joined = "\n".join(events)

    for marker in required:
        assert marker in joined


def test_candidate_execution_order_is_unchanged_by_serialization(
    mocked_orchestration,
):
    calls = []

    def result(data, family):
        calls.append(family)
        return SimpleNamespace(
            model=DummyModel(),
            validation_predictions=data.validation.y.to_numpy(),
        )

    def classical(data, family, **kwargs):
        return result(data, family)

    def lstm(data, **kwargs):
        return result(data, "lstm")

    def sarimax(data, **kwargs):
        return result(data, "sarimax")

    def trainer(data, sources, **kwargs):
        return train_horizon_candidates(
            data,
            sources,
            **kwargs,
            classical_trainer=classical,
            lstm_trainer=lstm,
            sarimax_trainer=sarimax,
        )

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=trainer,
        progress=lambda message: None,
    ).leads[0]

    original_order = ("ridge", "random_forest", "lstm", "sarimax")
    assert tuple(calls) == original_order
    assert report.candidate_families == original_order

    serialized = json.loads(
        json.dumps(cli._json_safe(cli._lead_summary(report)))
    )
    assert serialized["candidate_families"] == sorted(original_order)
    assert report.candidate_families == original_order
    assert tuple(calls) == original_order


def test_metric_and_lead_progress_markers_are_flushed(mocked_orchestration):
    events = []

    train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=_fake_candidates,
        progress=events.append,
    )

    assert events[0] == "metric_start metric=temperature lead=1"
    assert (
        "metric_lead_evaluation_complete metric=temperature lead=1"
        in events
    )
    assert events[-1] == "metric_lead_complete metric=temperature lead=1"


@pytest.mark.parametrize(
    "stage,exception_type,message",
    [
        ("adapter", "ValueError", "adapter failed"),
        ("candidate_orchestration", "RuntimeError", "trainer failed"),
        ("selection", "RuntimeError", "selection failed"),
        ("reporting", "KeyError", "'missing'"),
    ],
)
def test_lead_exception_is_reported_and_next_lead_continues(
    mocked_orchestration, monkeypatch, stage, exception_type, message,
):
    original_adapter = horizon_training.assemble_horizon_training_data
    original_selection = horizon_training.evaluate_horizon_candidates
    events = []

    def adapter(sources, target):
        if stage == "adapter" and target == "target_temperature_t01_c":
            raise ValueError("adapter failed")
        return original_adapter(sources, target)

    def trainer(data, sources, **kwargs):
        if stage == "candidate_orchestration" and data.spec.lead == 1:
            raise RuntimeError("trainer failed")

        candidates, _ = _fake_candidates(data, sources, **kwargs)
        return candidates, {"random_forest": "ValueError: candidate failed"}

    def selection(data, sources, candidates):
        if data.spec.lead == 1:
            if stage == "selection":
                raise RuntimeError("selection failed")
            if stage == "reporting":
                return None, None, "missing"

        return original_selection(data, sources, candidates)

    monkeypatch.setattr(
        horizon_training,
        "assemble_horizon_training_data",
        adapter,
    )
    monkeypatch.setattr(
        horizon_training,
        "evaluate_horizon_candidates",
        selection,
    )

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1, 2),
        candidate_trainer=trainer,
        progress=events.append,
    )

    failed, successful = report.leads

    assert failed.lead_failure == HorizonLeadFailure(
        stage,
        exception_type,
        message,
    )
    assert failed.promoted is False
    assert failed.operationally_eligible is False
    assert failed.selected_family is None
    assert failed.model is None
    assert failed.validation_predictions is None
    assert failed.operational_selection is None
    assert failed.validation_metrics == {}

    if stage in ("selection", "reporting"):
        assert failed.candidate_families
        assert failed.candidate_failures == {
            "random_forest": "ValueError: candidate failed"
        }

    assert successful.horizon == 2
    assert successful.lead_failure is None
    assert successful.promoted is False
    assert report.complete is False
    assert report.bundle is None
    assert (
        f"metric_lead_failed metric=temperature lead=1 "
        f"stage={stage} exception_type={exception_type}"
    ) in events


def test_source_preparation_and_base_exceptions_are_not_swallowed(
    mocked_orchestration, monkeypatch,
):
    def fail_preparation(sources):
        raise ValueError("source preparation failed")

    monkeypatch.setattr(
        horizon_training,
        "prepare_horizon_sources",
        fail_preparation,
    )

    with pytest.raises(ValueError, match="source preparation failed"):
        train_metric_horizon_bundle(
            "temperature",
            mocked_orchestration,
            horizons=(1,),
        )

    monkeypatch.setattr(
        horizon_training,
        "prepare_horizon_sources",
        lambda s: s,
    )

    def interrupted(data, sources, **kwargs):
        raise KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        train_metric_horizon_bundle(
            "temperature",
            mocked_orchestration,
            horizons=(1,),
            candidate_trainer=interrupted,
        )


def test_report_construction_failure_is_recorded_and_next_lead_continues(
    mocked_orchestration, monkeypatch,
):
    report_class = horizon_training.HorizonLeadReport
    calls = 0

    def build_report(**kwargs):
        nonlocal calls
        calls += 1

        if calls == 1:
            raise RuntimeError("report construction failed")

        return report_class(**kwargs)

    monkeypatch.setattr(
        horizon_training,
        "HorizonLeadReport",
        build_report,
    )

    result = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1, 2),
        candidate_trainer=_fake_candidates,
    )

    assert result.leads[0].lead_failure == HorizonLeadFailure(
        "reporting",
        "RuntimeError",
        "report construction failed",
    )
    assert result.leads[0].operational_selection is None
    assert result.leads[0].model is None
    assert not result.leads[1].promoted


def test_failed_lead_and_inconsistent_failed_report_cannot_enter_bundle(
    mocked_orchestration,
):
    def trainer(data, sources, **kwargs):
        if data.spec.lead == 1:
            raise RuntimeError("failed")

        return _fake_candidates(data, sources, **kwargs)

    result = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=trainer,
    )

    assert len(result.leads) == 24
    assert sum(lead.promoted for lead in result.leads) == 0
    assert result.bundle is None
    assert horizon_training._bundle_from_reports(
        "temperature",
        result.leads,
        bundle_version=1,
    ) is None

    valid = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        candidate_trainer=_fake_candidates,
    )
    inconsistent = replace(
        valid.leads[0],
        promoted=True,
        operationally_eligible=True,
        lead_failure=HorizonLeadFailure(
            "selection",
            "RuntimeError",
            "failed",
        ),
    )

    assert inconsistent.promoted and inconsistent.model is not None
    assert horizon_training._bundle_from_reports(
        "temperature",
        (inconsistent, *valid.leads[1:]),
        bundle_version=1,
    ) is None


def test_cli_serializes_lead_failure_and_returns_incomplete_exit_code(
    mocked_orchestration, monkeypatch, capsys,
):
    def trainer(data, sources, **kwargs):
        raise RuntimeError("deliberate failure")

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=trainer,
        progress=lambda message: None,
    )

    monkeypatch.setattr(
        cli,
        "load_training_sources",
        lambda: mocked_orchestration,
    )
    monkeypatch.setattr(
        cli,
        "train_metric_horizon_bundle",
        lambda *a, **k: report,
    )

    args = argparse.Namespace(
        metric=["temperature"],
        lead=[1],
        execute=True,
        save_bundles=False,
        bundle_version=1,
        artifact_root=Path("unused"),
        lstm_epochs=1,
        lstm_batch_size=1,
        sarimax_maxiter=1,
        skip_lstm=True,
        skip_sarimax=True,
    )

    assert cli.run(args) == 1
    output = capsys.readouterr().out
    decoder = json.JSONDecoder()
    _, end = decoder.raw_decode(output)
    reports = json.loads(output[end:].strip())

    assert reports[0]["leads"][0]["lead_failure"] == {
        "stage": "candidate_orchestration",
        "exception_type": "RuntimeError",
        "message": "[redacted]",
    }


@pytest.mark.parametrize("persist", [False, True])
def test_cli_redacts_candidate_and_lead_failures_from_stdout(
    mocked_orchestration, monkeypatch, tmp_path, capsys, persist,
):
    secrets = ["key-alpha", "token-beta", "password-gamma", "Bearer delta"]

    def trainer(data, sources, **kwargs):
        if data.spec.lead == 2:
            raise RuntimeError(" ".join(secrets))

        candidates, _ = _fake_candidates(data, sources, **kwargs)
        return candidates, {
            "random_forest": "ValueError: " + " ".join(secrets),
            "unknown": secrets[1],
        }

    def fake_train(*args, **kwargs):
        return train_metric_horizon_bundle(
            *args,
            **kwargs,
            candidate_trainer=trainer,
            progress=lambda message: None,
        )

    monkeypatch.setattr(
        cli,
        "load_training_sources",
        lambda: mocked_orchestration,
    )
    monkeypatch.setattr(
        cli,
        "load_training_sources_with_hashes",
        lambda: (mocked_orchestration, {"weather": "test-hash"}),
    )
    monkeypatch.setattr(
        cli,
        "train_metric_horizon_bundle",
        fake_train,
    )

    args = argparse.Namespace(
        metric=["temperature"],
        lead=[1, 2],
        execute=True,
        save_bundles=False,
        bundle_version=1,
        artifact_root=Path("unused"),
        lstm_epochs=1,
        lstm_batch_size=1,
        sarimax_maxiter=1,
        skip_lstm=True,
        skip_sarimax=True,
        report_dir=tmp_path if persist else None,
    )

    assert cli.run(args) == 1
    output = capsys.readouterr().out
    assert all(secret not in output for secret in secrets)

    _, end = json.JSONDecoder().raw_decode(output)
    leads = json.loads(output[end:].strip())[0]["leads"]

    assert leads[0]["candidate_failures"] == {
        "random_forest": "ValueError: [redacted]",
        "unknown": "Exception: [redacted]",
    }
    assert leads[1]["lead_failure"] == {
        "stage": "candidate_orchestration",
        "exception_type": "RuntimeError",
        "message": "[redacted]",
    }


@pytest.fixture
def persistent_cli(monkeypatch, mocked_orchestration, tmp_path):
    monkeypatch.setattr(
        cli,
        "load_training_sources",
        lambda: mocked_orchestration,
    )
    monkeypatch.setattr(
        cli,
        "load_training_sources_with_hashes",
        lambda: (mocked_orchestration, {"weather": "test-hash"}),
    )
    real_train = train_metric_horizon_bundle

    def run_with_candidates(trainer, leads=(1,)):
        def fake_train(*args, **kwargs):
            return real_train(
                *args,
                **kwargs,
                candidate_trainer=trainer,
                progress=lambda message: None,
            )

        monkeypatch.setattr(
            cli,
            "train_metric_horizon_bundle",
            fake_train,
        )

        args = argparse.Namespace(
            metric=["temperature"],
            lead=list(leads),
            execute=True,
            save_bundles=False,
            bundle_version=1,
            artifact_root=Path("unused"),
            lstm_epochs=1,
            lstm_batch_size=1,
            sarimax_maxiter=1,
            skip_lstm=False,
            skip_sarimax=False,
            report_dir=tmp_path,
        )
        return cli.run(args)

    return run_with_candidates


def test_persists_successful_report_without_model_or_predictions(
    persistent_cli, tmp_path, capsys,
):
    def all_candidates(data, sources, **kwargs):
        candidates, failures = _fake_candidates(data, sources, **kwargs)
        candidates["random_forest"] = replace(
            candidates["ridge"],
            model_family="random_forest",
        )
        return candidates, failures

    assert persistent_cli(all_candidates) == 1
    files = list(tmp_path.glob("*\\*.json"))
    assert len(files) == 1

    report = json.loads(files[0].read_text(encoding="utf-8"))
    assert report["run_id"] == files[0].parent.name
    assert report["metric"] == "temperature"
    assert report["horizon"] == 1
    assert report["target"] == "target_temperature_t01_c"
    assert report["configuration"]["leads"] == [1]
    assert report["dataset_sha256"] == {"weather": "test-hash"}
    assert report["evaluation_complete"]
    assert report["candidate_operational_eligibility"]["ridge"] is True
    assert report["candidate_operational_eligibility"]["sarimax"] is False
    assert report["baseline_metrics"]
    assert report["baseline_context"] == "retrospective"
    assert report["baseline_version"] == "legacy_v1"
    assert report["research_selection"]["candidate_metrics"]["sarimax"]
    assert report["operational_selection"]["candidate_metrics"]["ridge"]
    assert "sarimax" not in report["operational_selection"]["candidate_metrics"]
    assert not report["promoted"] and report["operationally_eligible"]
    assert report["promotion_status"] == "not_promoted"
    assert report["candidate_selected"]
    assert report["operational_selection"]["promoted"]
    assert report["candidate_failures"] == {}
    assert report["lead_failure"] is None
    assert "model" not in report and "validation_predictions" not in report
    assert '"saved_artifact": null' in capsys.readouterr().out


def test_full_run_persists_pending_and_consistent_final_reports(
    persistent_cli, tmp_path,
):
    assert persistent_cli(_fake_candidates, leads=HORIZONS) == 0
    paths = list(tmp_path.glob("*\\*.json"))
    assert len(paths) == 48

    for path in paths:
        report = json.loads(path.read_text(encoding="utf-8"))

        if path.name.endswith(".pending.json"):
            assert report["promotion_status"] == "pending"
            assert not report["promoted"] and report["operationally_eligible"]
        else:
            assert report["promotion_status"] == "validated"
            assert not report["promoted"] and report["operationally_eligible"]


def test_cli_records_partial_final_callback_failure_and_preserves_artifact(
    mocked_orchestration, monkeypatch, tmp_path, capsys,
):
    monkeypatch.setattr(
        cli,
        "load_training_sources_with_hashes",
        lambda: (mocked_orchestration, {}),
    )
    real_write = cli._write_lead_report

    def failing_write(directory, run_id, configuration, hashes, lead):
        if lead.horizon == 3 and lead.promotion_status == "promoted":
            raise OSError("synthetic delivery error")

        real_write(directory, run_id, configuration, hashes, lead)

    monkeypatch.setattr(cli, "_write_lead_report", failing_write)

    def fake_train(*args, **kwargs):
        return train_metric_horizon_bundle(
            *args,
            **kwargs,
            candidate_trainer=_fake_candidates,
            progress=lambda _: None,
        )

    monkeypatch.setattr(
        cli,
        "train_metric_horizon_bundle",
        fake_train,
    )

    args = argparse.Namespace(
        metric=["temperature"],
        lead=list(HORIZONS),
        execute=True,
        save_bundles=True,
        bundle_version=1,
        artifact_root=tmp_path / "bundles",
        lstm_epochs=1,
        lstm_batch_size=1,
        sarimax_maxiter=1,
        skip_lstm=False,
        skip_sarimax=False,
        report_dir=tmp_path / "reports",
    )

    assert cli.run(args) == 1
    output = capsys.readouterr().out
    assert '"callback_failures"' in output
    assert '"exception_type": "OSError"' in output
    assert "synthetic delivery error" not in output

    artifact = tmp_path / "bundles" / "temperature" / "v1"
    load_bundle_artifact(artifact)

    run_dir = next((tmp_path / "reports").iterdir())
    paths = list(run_dir.iterdir())
    assert len(paths) == 47
    assert (run_dir / "temperature_t03.pending.json").is_file()
    assert not (run_dir / "temperature_t03.json").exists()
    assert json.loads(
        (run_dir / "temperature_t04.json").read_text()
    )["promoted"]


def test_nested_reports_and_stdout_exclude_models_and_predictions(
    mocked_orchestration, monkeypatch, tmp_path, capsys,
):
    @dataclass
    class SentinelModel:
        marker: str

    marker = "synthetic-model-marker-4d827"
    predictions = np.array([9812345.125, -8765432.375])
    original = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=_fake_candidates,
        progress=lambda message: None,
    )
    lead = replace(
        original.leads[0],
        model=SentinelModel(marker),
        validation_predictions=predictions,
    )
    campaign = replace(original, leads=(lead,))

    def fake_train(*args, **kwargs):
        kwargs["lead_report_callback"](lead)
        return campaign

    monkeypatch.setattr(
        cli,
        "load_training_sources_with_hashes",
        lambda: (mocked_orchestration, {"weather": "test-hash"}),
    )
    monkeypatch.setattr(
        cli,
        "train_metric_horizon_bundle",
        fake_train,
    )

    args = argparse.Namespace(
        metric=["temperature"],
        lead=[1],
        execute=True,
        save_bundles=False,
        bundle_version=1,
        artifact_root=Path("unused"),
        lstm_epochs=1,
        lstm_batch_size=1,
        sarimax_maxiter=1,
        skip_lstm=False,
        skip_sarimax=False,
        report_dir=tmp_path,
    )

    assert cli.run(args) == 1
    output = capsys.readouterr().out
    plan, end = json.JSONDecoder().raw_decode(output)
    stdout_reports = json.loads(output[end:].strip())
    persisted = json.loads(
        next(tmp_path.glob("*\\*.json")).read_text(encoding="utf-8")
    )

    assert persisted["research_selection"]["candidate_metrics"]
    assert stdout_reports[0]["leads"][0]["operational_selection"]["candidate_metrics"]

    def assert_excluded(value):
        if isinstance(value, dict):
            assert not {
                "model",
                "predictions",
                "validation_predictions",
            } & value.keys()

            for item in value.values():
                assert_excluded(item)

        elif isinstance(value, list):
            for item in value:
                assert_excluded(item)

        else:
            assert value != marker
            assert value not in predictions.tolist()

    for payload in (plan, stdout_reports, persisted):
        assert marker not in json.dumps(payload)
        assert_excluded(payload)


def test_persists_partial_candidate_failure(persistent_cli, tmp_path):
    def partial(data, sources, **kwargs):
        candidates, _ = _fake_candidates(data, sources, **kwargs)
        del candidates["lstm"]
        return candidates, {"lstm": "MemoryError: unavailable"}

    assert persistent_cli(partial) == 1
    report_path = next(tmp_path.glob("*\\*.json"))
    report = json.loads(report_path.read_text(encoding="utf-8"))

    assert report["candidate_failures"] == {
        "lstm": "MemoryError: [redacted]"
    }
    assert report["evaluation_complete"] is False
    assert "lstm" not in report["research_selection"]["candidate_metrics"]
    assert report["lead_failure"] is None


def test_persistence_uses_a_new_run_directory_each_time(
    persistent_cli, tmp_path,
):
    assert persistent_cli(_fake_candidates) == 1
    assert persistent_cli(_fake_candidates) == 1

    reports = list(tmp_path.glob("*\\*.json"))
    assert len(reports) == 2
    assert reports[0].parent != reports[1].parent


def test_dry_plan_does_not_create_report_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(
        cli,
        "load_training_sources_with_hashes",
        lambda: pytest.fail("dry plan must not load datasets"),
    )

    args = argparse.Namespace(
        metric=["temperature"],
        lead=[1],
        execute=False,
        save_bundles=False,
        bundle_version=1,
        artifact_root=Path("unused"),
        lstm_epochs=1,
        lstm_batch_size=1,
        sarimax_maxiter=1,
        skip_lstm=False,
        skip_sarimax=False,
        report_dir=tmp_path / "reports",
    )

    assert cli.run(args) == 0
    assert not args.report_dir.exists()


def test_persists_lead_failure(persistent_cli, tmp_path):
    def fail(data, sources, **kwargs):
        raise RuntimeError("orchestration failed")

    assert persistent_cli(fail) == 1
    report_path = next(tmp_path.glob("*\\*.json"))
    report = json.loads(report_path.read_text(encoding="utf-8"))

    assert report["lead_failure"] == {
        "stage": "candidate_orchestration",
        "exception_type": "RuntimeError",
        "message": "[redacted]",
    }
    assert not report["promoted"] and not report["operationally_eligible"]
    assert report["evaluation_complete"] is False
    assert report["research_selection"] is None


def test_persists_completed_lead_before_interruption(
    persistent_cli, tmp_path,
):
    def interrupt(data, sources, **kwargs):
        if data.spec.lead == 2:
            raise KeyboardInterrupt()

        return _fake_candidates(data, sources, **kwargs)

    with pytest.raises(KeyboardInterrupt):
        persistent_cli(interrupt, leads=(1, 2))

    files = list(tmp_path.glob("*\\*.json"))
    assert len(files) == 1
    assert json.loads(
        files[0].read_text(encoding="utf-8")
    )["horizon"] == 1


def test_report_write_rejects_overwrite_and_errors_propagate(
    persistent_cli, mocked_orchestration, tmp_path, monkeypatch, capsys,
):
    assert persistent_cli(_fake_candidates) == 1
    report_path = next(tmp_path.glob("*\\*.json"))
    original = report_path.read_bytes()

    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=_fake_candidates,
        progress=lambda message: None,
    ).leads[0]

    with pytest.raises(FileExistsError):
        cli._write_lead_report(
            report_path.parent,
            "same",
            {
                "lstm_enabled": True,
                "sarimax_research_enabled": True,
            },
            {},
            report,
        )

    assert report_path.read_bytes() == original
    assert list(report_path.parent.iterdir()) == [report_path]

    def fail_write(*args, **kwargs):
        raise OSError("report write failed")

    monkeypatch.setattr(cli, "_write_lead_report", fail_write)
    assert persistent_cli(_fake_candidates) == 1
    output = capsys.readouterr().out

    assert '"callback_failures"' in output
    assert '"exception_type": "OSError"' in output
    assert "report write failed" not in output


@pytest.mark.parametrize("lead_fails", [False, True])
def test_report_is_saved_before_completion_progress_fails(
    mocked_orchestration, tmp_path, lead_fails,
):
    def trainer(data, sources, **kwargs):
        if lead_fails:
            raise RuntimeError("failure")

        return _fake_candidates(data, sources, **kwargs)

    def progress(message):
        if message.startswith(
            ("metric_lead_failed ", "metric_lead_evaluation_complete ")
        ):
            raise BrokenPipeError("progress unavailable")

    def persist(lead):
        cli._write_lead_report(
            tmp_path,
            "test-run",
            {
                "lstm_enabled": True,
                "sarimax_research_enabled": True,
            },
            {},
            lead,
        )

    with pytest.raises(BrokenPipeError):
        train_metric_horizon_bundle(
            "temperature",
            mocked_orchestration,
            horizons=(1,),
            candidate_trainer=trainer,
            progress=progress,
            lead_report_callback=persist,
        )

    saved = json.loads(
        (tmp_path / "temperature_t01.json").read_text(encoding="utf-8")
    )
    assert (saved["lead_failure"] is not None) == lead_fails


def test_source_hashes_identify_exact_bytes_parsed(tmp_path, monkeypatch):
    paths = [
        tmp_path / name
        for name in ("weather.csv", "aqi.csv", "uv.csv")
    ]
    original = [
        b"timestamp_utc,value\n2024-01-01T00:00:00Z,1\n",
        b"timestamp_utc,value\n2024-01-01T00:00:00Z,2\n",
        b"timestamp_utc,value\n2024-01-01T00:00:00Z,3\n",
    ]

    for path, data in zip(paths, original):
        path.write_bytes(data)

    for name in (
        "inspect_era5_targets",
        "inspect_aqi_targets",
        "inspect_uv_targets",
    ):
        monkeypatch.setattr(
            training_adapter,
            name,
            lambda frame: None,
        )

    read_csv = training_adapter.pd.read_csv
    parsed_bytes = []

    def change_files_after_snapshot(source, **kwargs):
        parsed_bytes.append(source.getvalue())

        if len(parsed_bytes) == 1:
            for path in paths:
                path.write_bytes(
                    b"timestamp_utc,value\n2024-01-01T00:00:00Z,999\n"
                )

        return read_csv(source, **kwargs)

    monkeypatch.setattr(
        training_adapter.pd,
        "read_csv",
        change_files_after_snapshot,
    )

    sources, hashes = training_adapter.load_training_sources_with_hashes(
        *paths
    )

    assert parsed_bytes == original
    assert [
        sources.weather.value.iloc[0],
        sources.aqi.value.iloc[0],
        sources.uv.value.iloc[0],
    ] == [1, 2, 3]
    assert hashes == {
        name: hashlib.sha256(data).hexdigest()
        for name, data in zip(("weather", "aqi", "uv"), original)
    }


def test_persisted_exception_messages_cannot_leak_secrets(
    persistent_cli, tmp_path,
):
    secrets = [
        "key-alpha",
        "token-beta",
        "password-gamma",
        "Bearer delta",
    ]

    def candidate_failure(data, sources, **kwargs):
        candidates, _ = _fake_candidates(data, sources, **kwargs)
        return candidates, {
            "random_forest": "ValueError: " + " ".join(secrets)
        }

    def lead_failure(data, sources, **kwargs):
        raise RuntimeError(" ".join(secrets))

    assert persistent_cli(candidate_failure) == 1
    assert persistent_cli(lead_failure) == 1

    reports = [
        path.read_text(encoding="utf-8")
        for path in tmp_path.glob("*\\*.json")
    ]

    assert len(reports) == 2
    assert all(
        secret not in text
        for text in reports
        for secret in secrets
    )
    assert any("ValueError: [redacted]" in text for text in reports)
    assert any(
        '"exception_type": "RuntimeError"' in text
        for text in reports
    )


def test_persisted_json_canonicalizes_mapping_order(
    mocked_orchestration, tmp_path,
):
    report = train_metric_horizon_bundle(
        "temperature",
        mocked_orchestration,
        horizons=(1,),
        candidate_trainer=_fake_candidates,
        progress=lambda message: None,
    ).leads[0]

    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()

    config_a = {
        "lstm_enabled": True,
        "sarimax_research_enabled": True,
    }
    config_b = dict(reversed(list(config_a.items())))
    hashes_a = {"weather": "a", "aqi": "b"}
    hashes_b = dict(reversed(list(hashes_a.items())))

    report_a = replace(
        report,
        candidate_failures={
            "lstm": "ValueError: first",
            "ridge": "MemoryError: second",
        },
    )
    report_b = replace(
        report,
        candidate_failures={
            "ridge": "MemoryError: second",
            "lstm": "ValueError: first",
        },
    )

    cli._write_lead_report(
        first,
        "same",
        config_a,
        hashes_a,
        report_a,
    )
    cli._write_lead_report(
        second,
        "same",
        config_b,
        hashes_b,
        report_b,
    )

    first_bytes = (first / "temperature_t01.json").read_bytes()
    assert b"\r\n" not in first_bytes
    assert first_bytes == (
        second / "temperature_t01.json"
    ).read_bytes()


def test_candidate_mapping_order_is_canonical_only_when_serialized(
    mocked_orchestration, tmp_path,
):
    data = _synthetic_data(
        HORIZON_TARGET_SPECS["target_temperature_t01_c"]
    )
    candidates, _ = _fake_candidates(data, mocked_orchestration)

    for family, offset in (("lstm", 0.1), ("sarimax", 0.2)):
        candidates[family] = replace(
            candidates[family],
            predictions=candidates[family].predictions + offset,
        )

    reversed_candidates = dict(reversed(list(candidates.items())))
    reports = []

    for mapping in (candidates, reversed_candidates):
        def trainer(data, sources, *, mapping=mapping, **kwargs):
            return mapping, {}

        reports.append(
            train_metric_horizon_bundle(
                "temperature",
                mocked_orchestration,
                horizons=(1,),
                candidate_trainer=trainer,
                progress=lambda message: None,
            ).leads[0]
        )

    report_a, report_b = reports
    assert report_a.candidate_families != report_b.candidate_families

    expected = sorted(candidates)
    assert cli._lead_summary(report_a)["candidate_families"] == expected
    assert cli._lead_summary(report_b)["candidate_families"] == expected

    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()

    config = {
        "lstm_enabled": True,
        "sarimax_research_enabled": True,
    }

    cli._write_lead_report(first, "same", config, {}, report_a)
    cli._write_lead_report(second, "same", config, {}, report_b)

    assert (first / "temperature_t01.json").read_bytes() == (
        second / "temperature_t01.json"
    ).read_bytes()
    assert report_a.candidate_families == tuple(candidates)
    assert report_b.candidate_families == tuple(reversed_candidates)
@pytest.mark.parametrize(
    "metric,expected_baseline",
    [
        ("rain_probability", "rain_event_persistence_v1"),
        ("temperature", "legacy_v1"),
    ],
)
def test_horizon_selection_uses_metric_specific_baseline(
    monkeypatch, metric, expected_baseline,
):
    spec = next(
        item
        for item in HORIZON_TARGET_SPECS.values()
        if item.metric == metric and item.lead == 1
    )
    data = _synthetic_data(spec)

    candidate = HorizonCandidateResult(
        "ridge",
        DummyModel(),
        np.zeros(4),
        True,
    )
    candidates = {"ridge": candidate}

    monkeypatch.setattr(
        horizon_training,
        "_candidate_predictions",
        lambda data, candidates: {"ridge": np.zeros(4)},
    )

    observed_baselines = []

    def fake_evaluate(data, sources, predictions, **kwargs):
        observed_baselines.append(kwargs["baseline_version"])
        return SimpleNamespace(
            promoted=True,
            best_candidate="ridge",
        )

    monkeypatch.setattr(
        horizon_training,
        "evaluate_model_candidates",
        fake_evaluate,
    )

    research, operational, selected = (
        horizon_training.evaluate_horizon_candidates(
            data,
            TrainingSources(
                weather=pd.DataFrame(),
                aqi=pd.DataFrame(),
                uv=pd.DataFrame(),
            ),
            candidates,
        )
    )

    assert research is not None
    assert operational is not None
    assert selected == "ridge"
    assert observed_baselines == [
        expected_baseline,
        expected_baseline,
    ]
@pytest.mark.parametrize("lead", HORIZONS)
def test_temperature_sarimax_uses_winning_horizon_configuration(lead):
    spec = next(
        item
        for item in HORIZON_TARGET_SPECS.values()
        if item.metric == "temperature" and item.lead == lead
    )
    data = _synthetic_data(spec)
    sources = _synthetic_sources()
    captured = {}

    def fake_classical(data, family, **kwargs):
        return SimpleNamespace(
            model=DummyModel(),
            validation_predictions=np.zeros(len(data.validation.y)),
        )

    def fake_sarimax(data, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            model=DummyModel(),
            validation_predictions=np.zeros(len(data.validation.y)),
        )

    candidates, failures = train_horizon_candidates(
        data,
        sources,
        include_lstm=False,
        progress=lambda _: None,
        classical_trainer=fake_classical,
        sarimax_trainer=fake_sarimax,
    )

    assert "sarimax" in candidates
    assert "sarimax" not in failures

    assert captured["order"] == (1, 0, 1)
    assert captured["trend"] == "c"

    if 5 <= lead <= 10:
        expected_seasonal_order = (1, 0, 0, 24)
        expected_maxiter = 50
    elif 11 <= lead <= 23:
        expected_seasonal_order = (1, 0, 1, 24)
        expected_maxiter = 50
    else:
        expected_seasonal_order = (0, 0, 0, 0)
        expected_maxiter = 100

    assert captured["seasonal_order"] == expected_seasonal_order
    assert captured["maxiter"] == expected_maxiter
    assert captured["fit_start_utc"] == pd.Timestamp(
        "2023-01-01T00:00:00Z"
    )
    assert captured["fit_end_utc"] == pd.Timestamp(
        "2023-12-30T23:00:00Z"
    )

    assert candidates["sarimax"].operationally_eligible is False


def test_cli_plan_records_fixed_split_policy(capsys, monkeypatch):
    monkeypatch.setattr(
        cli,
        "load_training_sources",
        lambda: (_ for _ in ()).throw(
            AssertionError("dry plan must not load sources")
        ),
    )
    args = argparse.Namespace(
        metric=["temperature"],
        lead=None,
        source="hopsworks",
        hopsworks_export_path=None,
        execute=False,
        save_bundles=False,
        bundle_version=1,
        artifact_root=Path("unused"),
        lstm_epochs=1,
        lstm_batch_size=1,
        sarimax_maxiter=1,
        skip_lstm=False,
        skip_sarimax=False,
        report_dir=None,
    )

    assert cli.run(args) == 0
    output = capsys.readouterr().out
    plan, _ = json.JSONDecoder().raw_decode(output)

    assert plan["split_policy"]["name"] == "fixed_2023_2024_v1"
    assert plan["split_policy"]["training_end_utc"] == (
        "2023-12-30T23:00:00+00:00"
    )
