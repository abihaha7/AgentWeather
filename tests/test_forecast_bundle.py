import hashlib
import json
import operator
from dataclasses import replace
from functools import partial
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest
from sklearn.pipeline import Pipeline

from src.features.forecast_feature_policy import (
    FEATURE_POLICIES,
    GuardedForecastModel,
)
from src.features.multihorizon_contract import ForecastTimeline, HORIZONS, METRIC_SPECS
from src.models.artifacts import (
    ArtifactSerializationError,
    MANIFEST_FILENAME,
    MODEL_FILENAME,
    load_model_artifact,
    save_model_artifact,
)
from src.models.classical.trainer import (
    BoundedRegressionModel,
    CircularDirectionModel,
)
from src.models.deep_learning.lstm import LSTMForecastModel
import src.models.forecast_bundle as forecast_bundle
from src.models.forecast_bundle import (
    BUNDLE_ARTIFACT_KIND,
    BUNDLE_FORMAT_VERSION,
    BundleMember,
    BundleVerificationError,
    ForecastBundle,
    build_bundle_metadata,
    load_bundle_artifact,
    save_bundle_artifact,
    verify_bundle_prediction_equivalence,
)


class ScalarModel:
    def __init__(self, value):
        self.value = value
        self.received = []

    def predict(self, frame):
        self.received.append(frame["hour"].iloc[0])
        return np.asarray([self.value + len(self.received) * 0.0])


GLOBAL_SUBSET_GUARD = GuardedForecastModel(ScalarModel(1), "weather", ("hour",))


def global_guard_prediction(frame):
    return GLOBAL_SUBSET_GUARD.predict(frame)


class ClassGuardWrapper:
    guard = GLOBAL_SUBSET_GUARD

    def predict(self, frame):
        return self.guard.predict(frame)


class GuardNamespace:
    nested = GLOBAL_SUBSET_GUARD


def global_class_guard_prediction(frame):
    return GuardNamespace.nested.predict(frame)


def dynamically_created_guard_prediction(frame):
    return GuardedForecastModel(ScalarModel(1), "weather", ("hour",)).predict(frame)


class ReloadChangesBoundsModel(BoundedRegressionModel):
    def __setstate__(self, state):
        self.__dict__.update(state)
        self.maximum = 99.0


class ReloadChangesHiddenStateModel(BoundedRegressionModel):
    def __init__(self, *args):
        super().__init__(*args)
        self.runtime_note = "original"

    def __getstate__(self):
        return {key: value for key, value in self.__dict__.items() if key != "runtime_note"}

    def __setstate__(self, state):
        self.__dict__.update(state)
        self.runtime_note = "changed"


class LstmCalendarModel:
    def __init__(self, value):
        self.value = value

    def predict(self, sequences, verbose=0):
        return np.full((len(sequences), 1), self.value)


class IdentityScaler:
    def transform(self, values):
        return values


class IntermediateModel:
    def __init__(self, wrapped):
        self.wrapped = wrapped

    def predict(self, frame):
        return self.wrapped.predict(frame)


class SlottedIntermediateModel:
    __slots__ = ("__wrapped",)

    def __init__(self, wrapped):
        self.__wrapped = wrapped

    def predict(self, frame):
        return self.__wrapped.predict(frame)


class PartialModel:
    def __init__(self, wrapped):
        self.predict = wrapped


class RainModel:
    def __init__(self, probability):
        self.probability = probability
        self._estimator = self
        self.classes_ = np.asarray([0, 1])

    def predict_proba(self, frame):
        return np.asarray([[1.0 - self.probability, self.probability]])


def make_metadata(metric):
    spec = forecast_bundle.METRIC_SPECS[metric]
    return {
        "artifact_kind": BUNDLE_ARTIFACT_KIND,
        "bundle_format_version": BUNDLE_FORMAT_VERSION,
        "metric": metric,
        "unit": spec.unit,
        "horizons": list(HORIZONS),
        "feature_policy_version": "calendar_v1",
        "input_features": [
            "hour",
            "day",
            "day_of_week",
            "month",
            "weekend",
            "hour_sin",
            "hour_cos",
            "day_of_week_sin",
            "day_of_week_cos",
            "month_sin",
            "month_cos",
        ],
        "bundle_eligible": True,
        "members": {},
    }


def make_bundle(metric="temperature"):
    spec = forecast_bundle.METRIC_SPECS[metric]
    features = FEATURE_POLICIES[spec.feature_policy]
    members = {}
    for horizon in HORIZONS:
        if metric == "rain_probability":
            model = GuardedForecastModel(
                RainModel(horizon / 25.0), spec.feature_policy, features,
            )
        elif metric == "wind_direction":
            angle = np.deg2rad((horizon * 15) % 360)
            model = CircularDirectionModel(
                GuardedForecastModel(
                    ScalarModel(np.sin(angle)), spec.feature_policy, features,
                ),
                GuardedForecastModel(
                    ScalarModel(np.cos(angle)), spec.feature_policy, features,
                ),
            )
        elif horizon == 1:
            model = LSTMForecastModel(
                LstmCalendarModel(float(horizon)),
                IdentityScaler(),
                spec.feature_policy,
                features,
                spec,
            )
        elif spec.minimum is None and spec.maximum is None:
            model = GuardedForecastModel(
                ScalarModel(float(horizon)), spec.feature_policy, features,
            )
        else:
            model = BoundedRegressionModel(
                ScalarModel(float(horizon)),
                spec.feature_policy,
                features,
                spec.minimum,
                spec.maximum,
            )
        members[horizon] = BundleMember(
            horizon=horizon,
            target_column=spec.target_name(horizon),
            model_family=(
                "lstm"
                if isinstance(model, LSTMForecastModel)
                else "logistic_regression"
                if metric == "rain_probability"
                else "ridge"
            ),
            model=model,
            task=spec.task,
            feature_policy=spec.feature_policy,
            circular=spec.circular,
            minimum=spec.minimum,
            maximum=spec.maximum,
            validation_metrics={"rmse": 0.1},
            baseline_metrics={"rmse": 0.2},
            promoted=True,
            operationally_eligible=True,
        )
    return ForecastBundle(
        metric=metric,
        members=members,
        bundle_version=1,
        metadata=make_metadata(metric),
    )


def test_legacy_bundle_without_baseline_evidence_remains_unknown(tmp_path):
    bundle = make_bundle()
    for member in bundle.members.values():
        object.__delattr__(member, "baseline_context")
        object.__delattr__(member, "baseline_version")
    saved = save_bundle_artifact(bundle, tmp_path / "legacy-context")
    loaded, metadata = load_bundle_artifact(saved)
    for horizon in HORIZONS:
        assert metadata["members"][str(horizon)]["baseline_context"] is None
        assert metadata["members"][str(horizon)]["baseline_version"] is None
        assert loaded.members[horizon].baseline_context is None


@pytest.mark.parametrize("metric", tuple(METRIC_SPECS))
def test_each_metric_bundle_produces_24_single_origin_values(metric):
    bundle = make_bundle(metric)
    origin = pd.Timestamp("2026-01-01T12:00:00Z")
    values = bundle.predict(origin)
    assert values.shape == (24,)
    assert np.isfinite(values).all()
    if metric == "rain_probability":
        assert ((values >= 0.0) & (values <= 1.0)).all()
    if metric == "wind_direction":
        assert ((values >= 0.0) & (values < 360.0)).all()
    for member in bundle.members.values():
        model = getattr(member.model, "_estimator", member.model)
        if hasattr(model, "received") and model.received:
            assert model.received == [origin.hour]


def test_forecast_timeline_and_local_issuance_use_actual_clock(monkeypatch):
    origin = pd.Timestamp("2026-07-01T10:00:00Z")
    issued = origin + pd.Timedelta(minutes=5)
    monkeypatch.setattr(forecast_bundle, "_utc_now", lambda: issued)
    bundle = make_bundle()
    result = bundle.issue(origin)
    assert result.timeline.issued_at_utc == issued
    assert result.timeline.status == "issued"
    assert len(result.values) == len(result.timeline.valid_times_utc) == 24
    assert result.timeline.valid_times_utc == tuple(
        origin + pd.Timedelta(hours=h) for h in HORIZONS
    )
    assert [result.timeline.baseline_times_utc[h - 1] for h in (1, 12, 24)] == [
        origin - pd.Timedelta(hours=23),
        origin - pd.Timedelta(hours=12),
        origin,
    ]
    historical = bundle.predict_retrospective(origin)
    assert historical.timeline.issued_at_utc is None
    assert historical.timeline.status == "retrospective"


@pytest.mark.parametrize("origin", [
    "2026-07-01T10:00:00", "2026-07-01T10:30:00Z", "2026-07-01T10:00:00+01:00",
])
def test_forecast_timeline_rejects_invalid_origins(origin):
    with pytest.raises(ValueError):
        ForecastTimeline(origin)


def test_forecast_issuance_rejects_naive_early_and_late_times(monkeypatch):
    origin = pd.Timestamp("2026-07-01T10:00:00Z")
    for issued in (
        pd.Timestamp("2026-07-01T10:05:00"),
        origin - pd.Timedelta(seconds=1),
        origin + pd.Timedelta(hours=1),
    ):
        monkeypatch.setattr(forecast_bundle, "_utc_now", lambda: issued)
        with pytest.raises(ValueError):
            make_bundle().issue(origin)


@pytest.mark.parametrize("origin", [
    "2026-03-29T00:00:00Z", "2026-10-25T00:00:00Z",
])
def test_forecast_timeline_preserves_utc_hours_across_london_dst(origin):
    timeline = ForecastTimeline(pd.Timestamp(origin))
    utc = pd.DatetimeIndex(timeline.valid_times_utc)
    assert all(utc[index] - utc[index - 1] == pd.Timedelta(hours=1) for index in range(1, 24))
    local = utc.tz_convert("Europe/London")
    if "10-25" in origin:
        repeated = local[local.hour == 1]
        assert len(repeated) == 1
        origin_local = timeline.forecast_origin_utc.tz_convert("Europe/London")
        assert origin_local.hour == repeated[0].hour == 1
        assert origin_local.utcoffset() != repeated[0].utcoffset()
    else:
        assert 1 not in local[local.date == timeline.forecast_origin_utc.date()].hour


def test_bundle_rejects_missing_duplicate_ineligible_and_unpromoted_members():
    bundle = make_bundle()
    with pytest.raises(ValueError, match="exactly horizons"):
        ForecastBundle(
            metric=bundle.metric,
            members={h: bundle.members[h] for h in HORIZONS[:-1]},
            bundle_version=1,
            metadata=bundle.metadata,
        )
    duplicate = dict(bundle.members)
    duplicate[2] = duplicate[1]
    with pytest.raises(ValueError, match="target mismatch|horizon"):
        ForecastBundle(
            metric=bundle.metric,
            members=duplicate,
            bundle_version=1,
            metadata=bundle.metadata,
        )
    not_promoted = dict(bundle.members)
    not_promoted[5] = replace(not_promoted[5], promoted=False)
    with pytest.raises(ValueError, match="beat its baseline"):
        ForecastBundle(
            metric=bundle.metric,
            members=not_promoted,
            bundle_version=1,
            metadata=bundle.metadata,
        )
    stateful = dict(bundle.members)
    stateful[6] = replace(
        stateful[6],
        serving_requirements=("historical-state",),
    )
    with pytest.raises(ValueError, match="unsupported state"):
        ForecastBundle(
            metric=bundle.metric,
            members=stateful,
            bundle_version=1,
            metadata=bundle.metadata,
        )


@pytest.mark.parametrize("component", ["sine_model", "cosine_model"])
@pytest.mark.parametrize("problem", ["subset", "missing", "extra", "order"])
def test_bundle_rejects_incompatible_nested_circular_feature_guards(component, problem):
    bundle = make_bundle("wind_direction")
    model = bundle.members[1].model
    guard = getattr(model, component)
    features = tuple(FEATURE_POLICIES["weather"])
    guard._features = {
        "subset": ("hour",),
        "missing": features[:-1],
        "extra": (*features, "unapproved"),
        "order": features[::-1],
    }[problem]
    with pytest.raises(ValueError, match="features do not match policy"):
        replace(bundle)


def test_bundle_rejects_unknown_model_without_feature_guard():
    bundle = make_bundle("wind_direction")
    members = dict(bundle.members)
    members[1] = replace(members[1], model=ScalarModel(1.0))
    with pytest.raises(ValueError, match="no supported feature guard"):
        replace(bundle, members=members)


def test_bundle_rejects_incorrect_feature_metadata():
    bundle = make_bundle()
    metadata = {**bundle.metadata, "input_features": ["hour"]}
    with pytest.raises(ValueError, match="metadata features do not match"):
        replace(bundle, metadata=metadata)


@pytest.mark.parametrize("wrapper", ["pipeline", "intermediate", "slotted", "nested"])
def test_hidden_invalid_guard_rejected_before_save_and_on_strict_load(tmp_path, wrapper):
    bundle = make_bundle()
    model = bundle.members[2].model
    invalid = GuardedForecastModel(ScalarModel(1.0), "weather", ("hour",))
    if wrapper == "pipeline":
        model._estimator = Pipeline([("guard", invalid)])
    elif wrapper == "intermediate":
        model._estimator = IntermediateModel(IntermediateModel(invalid))
    elif wrapper == "slotted":
        model._estimator = SlottedIntermediateModel(invalid)
    else:
        model._estimator = GuardedForecastModel(
            invalid, "weather", FEATURE_POLICIES["weather"],
        )
    with pytest.raises(ValueError, match="features do not match policy"):
        replace(bundle)
    with pytest.raises(ValueError, match="features do not match policy"):
        save_bundle_artifact(bundle, tmp_path / "rejected")
    assert not (tmp_path / "rejected").exists()

    path = save_model_artifact(bundle, tmp_path / "legacy", build_bundle_metadata(bundle))
    manifest_path = path / MANIFEST_FILENAME
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["metadata"]["model_sha256"] = hashlib.sha256(
        (path / MODEL_FILENAME).read_bytes()
    ).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="features do not match policy"):
        load_bundle_artifact(path)


def test_full_feature_guards_cannot_be_hidden_behind_intermediate_wrapper():
    bundle = make_bundle()
    bundle.members[2].model._estimator = IntermediateModel(
        GuardedForecastModel(ScalarModel(2), "weather", FEATURE_POLICIES["weather"])
    )
    with pytest.raises(ValueError, match="cannot receive the origin"):
        replace(bundle)


@pytest.mark.parametrize("kind", ["bound", "positional", "keyword", "nested", "cycle"])
def test_partial_hidden_invalid_guard_is_rejected_before_serialization(tmp_path, kind):
    bundle = make_bundle()
    invalid = GuardedForecastModel(ScalarModel(1), "weather", ("hour",))
    wrapped = {
        "bound": partial(invalid.predict),
        "positional": partial(operator.methodcaller("predict"), invalid),
        "keyword": partial(dict, guard=invalid),
        "nested": partial(dict, guard=partial(operator.methodcaller("predict"), invalid)),
        "cycle": partial(dict, guard=invalid),
    }[kind]
    if kind == "cycle":
        wrapped.keywords["cycle"] = wrapped
    bundle.members[2].model._estimator = PartialModel(wrapped)
    with patch("src.models.artifacts.joblib.dump") as dump:
        with pytest.raises(ValueError, match="features do not match policy"):
            replace(bundle)
        with pytest.raises(ValueError, match="features do not match policy"):
            save_bundle_artifact(bundle, tmp_path / "rejected")
        dump.assert_not_called()
    assert not (tmp_path / "rejected").exists()
    path = save_model_artifact(
        bundle, tmp_path / "legacy", build_bundle_metadata(bundle),
        include_model_sha256=True,
    )
    with pytest.raises(ValueError, match="features do not match policy"):
        load_bundle_artifact(path)


def test_partial_wrapped_callable_closure_is_inspected(tmp_path):
    bundle = make_bundle()
    invalid = GuardedForecastModel(ScalarModel(1), "weather", ("hour",))

    def inner(frame):
        return invalid.predict(frame)

    bundle.members[2].model._estimator = PartialModel(partial(inner))
    with patch("src.models.artifacts.joblib.dump") as dump:
        with pytest.raises(ValueError, match="features do not match policy"):
            save_bundle_artifact(bundle, tmp_path / "rejected")
        dump.assert_not_called()


def test_partial_full_feature_guard_is_recognized_but_cannot_receive_origin():
    bundle = make_bundle()
    guard = GuardedForecastModel(ScalarModel(1), "weather", FEATURE_POLICIES["weather"])
    bundle.members[2].model._estimator = PartialModel(partial(guard.predict))
    with pytest.raises(ValueError, match="cannot receive the origin"):
        replace(bundle)


@pytest.mark.parametrize("kind", [
    "global", "global_class", "dynamic", "class", "inherited", "helper", "property",
    "mapping_key", "opaque", "opaque_callable",
])
def test_hidden_callable_dependencies_are_rejected_before_writer(tmp_path, kind):
    bundle = make_bundle()
    if kind == "global":
        wrapper = PartialModel(partial(global_guard_prediction))
    elif kind == "global_class":
        wrapper = PartialModel(partial(global_class_guard_prediction))
    elif kind == "dynamic":
        wrapper = PartialModel(partial(dynamically_created_guard_prediction))
    elif kind == "class":
        wrapper = ClassGuardWrapper()
    elif kind == "inherited":
        class InheritedWrapper(ClassGuardWrapper):
            pass

        wrapper = InheritedWrapper()
    elif kind == "helper":
        class HelperWrapper:
            def guard(self):
                return GLOBAL_SUBSET_GUARD

            def predict(self, frame):
                return self.guard().predict(frame)

        wrapper = HelperWrapper()
    elif kind == "property":
        class PropertyWrapper:
            @property
            def guard(self):
                return GLOBAL_SUBSET_GUARD

            def predict(self, frame):
                return self.guard.predict(frame)

        wrapper = PropertyWrapper()
    elif kind == "mapping_key":
        class MappingWrapper:
            def __init__(self):
                self.guards = {GLOBAL_SUBSET_GUARD: None}

            def predict(self, frame):
                return next(iter(self.guards)).predict(frame)

        wrapper = MappingWrapper()
    elif kind == "opaque_callable":
        wrapper = PartialModel(partial(operator.methodcaller("predict")))
    else:
        class OpaqueWrapper:
            def predict(self, frame):
                return getattr(GLOBAL_SUBSET_GUARD, "predict")(frame)

        wrapper = OpaqueWrapper()
    bundle.members[2].model._estimator = wrapper
    with patch.object(forecast_bundle, "save_model_artifact") as writer:
        with pytest.raises(ValueError, match="features do not match|opaque|dynamically constructs"):
            save_bundle_artifact(bundle, tmp_path / "rejected")
        writer.assert_not_called()
    assert not (tmp_path / "rejected").exists()


def test_fully_inspectable_wrapper_handles_cycles_and_shared_objects():
    bundle = make_bundle()
    wrapper = ScalarModel(2.0)
    shared = {}
    shared["self"] = shared
    wrapper.first = shared
    wrapper.second = shared
    bundle.members[2].model._estimator = wrapper
    assert replace(bundle).predict("2026-01-01T12:00:00Z")[1] == 2.0


def test_reload_change_remains_pending_and_cannot_load_strictly(tmp_path):
    bundle = make_bundle("humidity")
    members = dict(bundle.members)
    members[2] = replace(
        members[2],
        model=ReloadChangesBoundsModel(
            ScalarModel(50), "weather", FEATURE_POLICIES["weather"], 0.0, 100.0,
        ),
    )
    bundle = replace(bundle, members=members)
    destination = tmp_path / "pending"
    with pytest.raises(BundleVerificationError) as failure:
        save_bundle_artifact(bundle, destination)
    assert failure.value.artifact_path == destination
    assert "bounds do not match" in str(failure.value.__cause__)
    pending = json.loads((destination / MANIFEST_FILENAME).read_text())["metadata"]
    assert pending["bundle_publication_status"] == "pending"
    assert all(not member["promoted"] for member in pending["members"].values())
    with pytest.raises(ValueError, match="Pending bundle"):
        load_bundle_artifact(destination)
    with pytest.raises(ValueError, match="Pending bundle"):
        load_model_artifact(destination)
    inspection, _ = load_bundle_artifact(destination, require_bounded_inference=False)
    assert all(not member.promoted for member in inspection.members.values())


def test_reload_change_to_state_omitted_from_pickle_is_rejected(tmp_path):
    bundle = make_bundle("humidity")
    members = dict(bundle.members)
    members[2] = replace(
        members[2],
        model=ReloadChangesHiddenStateModel(
            ScalarModel(50), "weather", FEATURE_POLICIES["weather"], 0.0, 100.0,
        ),
    )
    with pytest.raises(BundleVerificationError) as failure:
        save_bundle_artifact(replace(bundle, members=members), tmp_path / "pending")
    assert "state differs" in str(failure.value.__cause__)


def test_manually_initialized_sklearn_pipeline_bundle_round_trip(tmp_path):
    from sklearn.linear_model import Ridge
    from sklearn.preprocessing import StandardScaler

    scaler = StandardScaler()
    scaler.n_features_in_ = 11
    scaler.feature_names_in_ = np.asarray(FEATURE_POLICIES["weather"])
    scaler.mean_ = np.zeros(11)
    scaler.var_ = np.ones(11)
    scaler.scale_ = np.ones(11)
    scaler.n_samples_seen_ = 1
    model = Ridge()
    model.n_features_in_ = 11
    model.coef_ = np.zeros(11)
    model.intercept_ = 42.0
    estimator = Pipeline([("scaler", scaler), ("model", model)])
    bundle = make_bundle("humidity")
    members = dict(bundle.members)
    members[2] = replace(members[2], model=BoundedRegressionModel(
        estimator, "weather", FEATURE_POLICIES["weather"], 0.0, 100.0,
    ))
    bundle = replace(bundle, members=members)
    origin = "2026-01-01T12:00:00Z"
    path = save_bundle_artifact(bundle, tmp_path / "synthetic")
    reloaded, _ = load_bundle_artifact(path)
    assert bundle.predict(origin)[1] == 42.0
    np.testing.assert_array_equal(bundle.predict(origin), reloaded.predict(origin))


def test_cyclic_feature_guards_are_rejected():
    bundle = make_bundle()
    guard = bundle.members[2].model
    guard._estimator = guard
    with pytest.raises(ValueError, match="cyclic feature guards"):
        replace(bundle)


def test_nested_full_feature_guards_predict_and_round_trip(tmp_path):
    bundle = make_bundle()
    features = FEATURE_POLICIES["weather"]
    inner = GuardedForecastModel(ScalarModel(2.0), "weather", features)
    middle = GuardedForecastModel(inner, "weather", features)
    bundle.members[2].model._estimator = middle
    origin = "2026-01-01T12:00:00Z"
    with patch.object(inner, "_checked_features", wraps=inner._checked_features) as checked:
        expected = bundle.predict(origin)
        assert checked.call_count == 1
    assert expected[1] == 2.0
    path = save_bundle_artifact(bundle, tmp_path / "nested")
    loaded, _ = load_bundle_artifact(path)
    np.testing.assert_array_equal(loaded.predict(origin), expected)
    middle._features = ("hour",)
    with pytest.raises(ValueError, match="features do not match policy"):
        bundle.predict(origin)


def test_nested_classification_guards_preserve_probability_prediction():
    bundle = make_bundle("rain_probability")
    features = FEATURE_POLICIES["weather"]
    inner = GuardedForecastModel(RainModel(0.4), "weather", features)
    outer = GuardedForecastModel(inner, "weather", features)
    members = dict(bundle.members)
    members[1] = replace(members[1], model=outer)
    assert replace(bundle, members=members).predict("2026-01-01T12:00:00Z")[0] == 0.4


@pytest.mark.parametrize("sequence_length", [2, 24.0])
def test_bundle_rejects_incompatible_lstm_sequence_length(sequence_length):
    bundle = make_bundle()
    bundle.members[1].model.sequence_length = sequence_length
    with pytest.raises(ValueError, match="sequence length must be 24"):
        replace(bundle)


@pytest.mark.parametrize("kind", ["circular_features", "lstm_features", "lstm_length"])
def test_invalid_bundle_members_fail_prediction_save_and_strict_load(tmp_path, kind):
    bundle = make_bundle("wind_direction" if kind == "circular_features" else "temperature")
    model = bundle.members[1].model
    if kind == "circular_features":
        model.sine_model._features = ("hour",)
        error = "features do not match policy"
    elif kind == "lstm_features":
        model.feature_names = tuple(reversed(model.feature_names))
        error = "features do not match policy"
    else:
        model.sequence_length = 2
        error = "sequence length must be 24"

    with pytest.raises(ValueError, match=error):
        replace(bundle)
    with pytest.raises(ValueError, match=error):
        bundle.predict("2026-01-01T12:00:00Z")
    destination = tmp_path / "rejected"
    with pytest.raises(ValueError, match=error):
        save_bundle_artifact(bundle, destination)
    assert not destination.exists()

    legacy = save_model_artifact(
        bundle, tmp_path / "invalid-input", build_bundle_metadata(bundle),
    )
    manifest_path = legacy / MANIFEST_FILENAME
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["metadata"]["model_sha256"] = hashlib.sha256(
        (legacy / MODEL_FILENAME).read_bytes()
    ).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        load_bundle_artifact(legacy)


def test_bundle_lstm_length_24_predicts_and_round_trips(tmp_path):
    bundle = make_bundle("temperature")
    assert bundle.members[1].model.sequence_length == 24
    origin = "2026-01-01T12:00:00Z"
    expected = bundle.predict(origin)
    loaded, _ = load_bundle_artifact(save_bundle_artifact(bundle, tmp_path / "valid"))
    np.testing.assert_array_equal(loaded.predict(origin), expected)


def test_untrained_keras_structure_passes_bundle_validation():
    tensorflow = pytest.importorskip("tensorflow")
    bundle = make_bundle()
    bundle.members[1].model.keras_model = tensorflow.keras.Sequential([
        tensorflow.keras.layers.Input(shape=(24, 11)),
        tensorflow.keras.layers.LSTM(1),
        tensorflow.keras.layers.Dense(1),
    ])
    replace(bundle)


def test_untrained_keras_bundle_round_trip(tmp_path):
    pytest.importorskip("tensorflow")
    from src.models.deep_learning.lstm import _build_model

    bundle = make_bundle()
    model = _build_model("regression", 24, 11, 1)
    model.optimizer.build(model.trainable_variables)
    bundle.members[1].model.keras_model = model
    path = save_bundle_artifact(bundle, tmp_path / "synthetic-keras")
    loaded, _ = load_bundle_artifact(path)
    np.testing.assert_allclose(
        bundle.predict("2026-01-01T12:00:00Z"),
        loaded.predict("2026-01-01T12:00:00Z"),
    )


def test_bundle_rejects_invalid_origin_and_nonfinite_or_invalid_outputs():
    bundle = make_bundle()
    for origin in (
        "2026-01-01T12:00:00",
        "2026-01-01T12:00:00+01:00",
        "2026-01-01T12:30:00Z",
    ):
        with pytest.raises(ValueError):
            bundle.predict(origin)

    broken = dict(bundle.members)
    broken[4] = replace(
        broken[4],
        model=BoundedRegressionModel(
            ScalarModel(float("nan")),
            "weather",
            FEATURE_POLICIES["weather"],
            METRIC_SPECS["temperature"].minimum,
            METRIC_SPECS["temperature"].maximum,
        ),
    )
    with pytest.raises(ValueError, match="predictions must be finite"):
        ForecastBundle(
            metric="temperature",
            members=broken,
            bundle_version=1,
            metadata=bundle.metadata,
        ).predict(pd.Timestamp("2026-01-01T12:00:00Z"))

    rain = make_bundle("rain_probability")
    rain_members = dict(rain.members)
    rain_members[3] = replace(
        rain_members[3],
        model=GuardedForecastModel(
            RainModel(1.2), "weather", FEATURE_POLICIES["weather"],
        ),
    )
    with pytest.raises(ValueError, match="probabilities"):
        ForecastBundle(
            metric="rain_probability",
            members=rain_members,
            bundle_version=1,
            metadata=rain.metadata,
        ).predict(pd.Timestamp("2026-01-01T12:00:00Z"))


def test_bundle_serialization_hash_and_prediction_equivalence(tmp_path):
    bundle = make_bundle("humidity")
    destination = tmp_path / "humidity-v1"
    saved = save_bundle_artifact(bundle, destination)
    manifest = json.loads(
        (saved / MANIFEST_FILENAME).read_text(encoding="utf-8")
    )
    model_hash = hashlib.sha256(
        (saved / MODEL_FILENAME).read_bytes()
    ).hexdigest()
    assert manifest["metadata"]["model_sha256"] == model_hash

    loaded, metadata = load_bundle_artifact(saved)
    values = verify_bundle_prediction_equivalence(
        bundle,
        loaded,
        pd.Timestamp("2026-01-01T12:00:00Z"),
    )
    assert values.shape == (24,)
    assert metadata["artifact_kind"] == BUNDLE_ARTIFACT_KIND

    with pytest.raises(FileExistsError):
        save_bundle_artifact(bundle, destination)

    (saved / MODEL_FILENAME).write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="SHA-256"):
        load_bundle_artifact(saved)


def test_legacy_model_loads_but_new_bounded_bundle_rejects_it(tmp_path):
    features = FEATURE_POLICIES["weather"]
    legacy = GuardedForecastModel(ScalarModel(50.0), "weather", features)
    path = save_model_artifact(legacy, tmp_path / "legacy", {"legacy": True})
    loaded, metadata = load_model_artifact(path)
    assert type(loaded) is GuardedForecastModel
    assert metadata == {"legacy": True}

    bundle = make_bundle("humidity")
    members = dict(bundle.members)
    members[2] = replace(members[2], model=loaded)
    with pytest.raises(ValueError, match="supported prediction wrapper"):
        replace(bundle, members=members)


def test_bounded_bundle_rejects_wrong_wrapper_bounds():
    bundle = make_bundle("humidity")
    members = dict(bundle.members)
    members[2] = replace(
        members[2],
        model=BoundedRegressionModel(
            ScalarModel(50.0), "weather", FEATURE_POLICIES["weather"], 0.0, 99.0,
        ),
    )
    with pytest.raises(ValueError, match="bounds do not match"):
        replace(bundle, members=members)

    members = dict(bundle.members)
    lstm = members[1].model
    lstm.spec = replace(lstm.spec, maximum=99.0)
    with pytest.raises(ValueError, match="bounds do not match"):
        replace(bundle, members=members)


@pytest.mark.parametrize("after_reload", [False, True])
def test_bundle_member_mutations_are_prevented_and_round_trip(
    tmp_path, after_reload,
):
    bundle = make_bundle("humidity")
    if after_reload:
        path = save_bundle_artifact(bundle, tmp_path / "initial")
        bundle, _ = load_bundle_artifact(path)
    original = bundle.members[2]
    incompatible = replace(
        original,
        model=GuardedForecastModel(
            ScalarModel(50.0), "weather", FEATURE_POLICIES["weather"],
        ),
    )
    compatible = replace(
        original,
        model=BoundedRegressionModel(
            ScalarModel(99.0), "weather", FEATURE_POLICIES["weather"], 0.0, 100.0,
        ),
    )
    for replacement in (incompatible, compatible):
        with pytest.raises(TypeError):
            operator.setitem(bundle.members, 2, replacement)
    with pytest.raises(TypeError):
        operator.delitem(bundle.members, 2)
    with pytest.raises(TypeError):
        operator.setitem(bundle.members, 25, compatible)
    with pytest.raises(AttributeError):
        setattr(bundle, "members", dict(bundle.members))

    source = dict(bundle.members)
    copied = replace(bundle, members=source)
    source[2] = compatible
    del source[3]
    assert copied.members[2] is original
    assert 3 in copied.members

    origin = "2026-01-01T12:00:00Z"
    expected = bundle.predict(origin)
    saved = save_bundle_artifact(bundle, tmp_path / "after-attempts")
    loaded, _ = load_bundle_artifact(saved)
    np.testing.assert_array_equal(loaded.predict(origin), expected)
    inspection, _ = load_bundle_artifact(saved, require_bounded_inference=False)
    with pytest.raises(ValueError, match="Inspection-only"):
        inspection.predict(origin)


def test_bundle_prediction_and_save_revalidate_mutated_bounds(tmp_path):
    bundle = make_bundle("humidity")
    original = bundle.members[2]
    original.model.maximum = 99.0
    with pytest.raises(ValueError, match="bounds do not match"):
        bundle.predict("2026-01-01T12:00:00Z")
    with pytest.raises(ValueError, match="bounds do not match"):
        save_bundle_artifact(bundle, tmp_path / "invalid")
    assert not (tmp_path / "invalid").exists()


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_bounded_lstm_bundle_rejects_nonfinite_raw_predictions(value):
    bundle = make_bundle("humidity")
    bundle.members[1].model.keras_model.value = value
    with pytest.raises(ValueError, match="predictions must be finite"):
        bundle.predict("2026-01-01T12:00:00Z")


@pytest.mark.parametrize(
    ("raw", "expected"), [(-5.0, 0.0), (50.0, 50.0), (105.0, 100.0)],
)
def test_bounded_lstm_bundle_clips_finite_predictions(raw, expected):
    bundle = make_bundle("humidity")
    bundle.members[1].model.keras_model.value = raw
    assert bundle.predict("2026-01-01T12:00:00Z")[0] == expected


def test_legacy_bundle_load_is_compatible_but_strict_load_rejects_it(tmp_path):
    bundle = make_bundle("humidity")
    members = dict(bundle.members)
    members[2] = replace(
        members[2],
        model=GuardedForecastModel(
            ScalarModel(50.0), "weather", FEATURE_POLICIES["weather"],
        ),
    )
    object.__setattr__(bundle, "members", members)
    path = save_model_artifact(
        bundle, tmp_path / "legacy-bundle", build_bundle_metadata(bundle),
    )
    manifest_path = path / MANIFEST_FILENAME
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["metadata"]["model_sha256"] = hashlib.sha256(
        (path / MODEL_FILENAME).read_bytes()
    ).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(ValueError, match="supported prediction wrapper"):
        load_bundle_artifact(path)
    loaded, _ = load_bundle_artifact(path, require_bounded_inference=False)
    assert type(loaded.members[2].model) is GuardedForecastModel
    with pytest.raises(ValueError, match="Inspection-only"):
        loaded.predict("2026-01-01T12:00:00Z")
    with pytest.raises(ValueError, match="supported prediction wrapper"):
        load_bundle_artifact(path, require_bounded_inference=True)
    with pytest.raises(ValueError, match="Inspection-only"):
        save_bundle_artifact(loaded, tmp_path / "new-bundle")


def test_legacy_unguarded_bundle_is_inspectable_but_not_servable_or_writable(tmp_path):
    bundle = make_bundle("wind_direction")
    members = dict(bundle.members)
    members[1] = replace(members[1], model=ScalarModel(30))
    object.__setattr__(bundle, "members", members)
    path = save_model_artifact(bundle, tmp_path / "legacy-unguarded", build_bundle_metadata(bundle))
    manifest_path = path / MANIFEST_FILENAME
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["metadata"]["model_sha256"] = hashlib.sha256(
        (path / MODEL_FILENAME).read_bytes()
    ).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="no supported feature guard"):
        load_bundle_artifact(path)
    loaded, _ = load_bundle_artifact(path, require_bounded_inference=False)
    assert isinstance(loaded.members[1].model, ScalarModel)
    with pytest.raises(ValueError, match="Inspection-only"):
        loaded.predict("2026-01-01T12:00:00Z")
    with pytest.raises(ValueError, match="Inspection-only"):
        save_bundle_artifact(loaded, tmp_path / "rejected")
    assert not (tmp_path / "rejected").exists()
    with pytest.raises(ValueError, match="Inspection-only"):
        replace(loaded)


@pytest.mark.parametrize("unguarded", [False, True])
def test_legacy_nonstandard_metadata_is_inspection_only(tmp_path, unguarded):
    bundle = make_bundle("wind_direction")
    object.__setattr__(bundle, "metadata", {**bundle.metadata, "input_features": ["hour"]})
    if unguarded:
        members = dict(bundle.members)
        members[1] = replace(members[1], model=ScalarModel(30))
        object.__setattr__(bundle, "members", members)
    path = save_model_artifact(
        bundle, tmp_path / "legacy", build_bundle_metadata(bundle),
        include_model_sha256=True,
    )
    with pytest.raises(ValueError):
        load_bundle_artifact(path)
    inspection, metadata = load_bundle_artifact(path, require_bounded_inference=False)
    assert metadata["input_features"] == ["hour"]
    with pytest.raises(ValueError, match="Inspection-only"):
        inspection.predict("2026-01-01T12:00:00Z")
    with pytest.raises(ValueError, match="Inspection-only"):
        save_bundle_artifact(inspection, tmp_path / "rejected")
    with pytest.raises(ValueError, match="Inspection-only"):
        forecast_bundle.validate_bundle_member("wind_direction", inspection.members[1])
    with pytest.raises(ValueError, match="Inspection-only"):
        replace(inspection)
    with pytest.raises((ArtifactSerializationError, ValueError), match="serialization|Inspection-only"):
        save_model_artifact(inspection, tmp_path / "generic-rejected", {})
    with pytest.raises((ArtifactSerializationError, ValueError), match="serialization|Inspection-only"):
        save_model_artifact(inspection.members[1], tmp_path / "member-rejected", {})
    assert not (tmp_path / "rejected").exists()
    assert not (tmp_path / "generic-rejected").exists()
    assert not (tmp_path / "member-rejected").exists()


def test_extracted_inspection_model_and_wrapper_cannot_be_used_or_saved(tmp_path):
    bundle = make_bundle("temperature")
    metadata = {**bundle.metadata, "input_features": ["hour"]}
    object.__setattr__(bundle, "metadata", metadata)
    path = save_model_artifact(
        bundle, tmp_path / "legacy", build_bundle_metadata(bundle),
        include_model_sha256=True,
    )
    inspection, _ = load_bundle_artifact(path, require_bounded_inference=False)
    raw = inspection.members[2].model
    wrapped = GuardedForecastModel(raw, "weather", FEATURE_POLICIES["weather"])

    class ClassWrapped:
        nested = raw

        def predict(self, frame):
            return self.nested.predict(frame)

    partial_wrapped = PartialModel(partial(raw.predict))
    for model in (raw, raw._estimator, wrapped, ClassWrapped(), partial_wrapped):
        with pytest.raises(ValueError, match="Inspection-only"):
            save_model_artifact(model, tmp_path / "rejected", {})
        member = replace(inspection.members[2], model=model, _inspection_only=False)
        with pytest.raises(ValueError, match="Inspection-only"):
            forecast_bundle.validate_bundle_member("temperature", member)


def test_unbounded_regression_and_classification_accept_plain_guard(monkeypatch):
    specs = dict(forecast_bundle.METRIC_SPECS)
    specs["temperature"] = replace(
        specs["temperature"], minimum=None, maximum=None,
    )
    monkeypatch.setattr(forecast_bundle, "METRIC_SPECS", specs)
    unbounded = make_bundle("temperature")
    assert type(unbounded.members[2].model) is GuardedForecastModel
    assert unbounded.predict("2026-01-01T12:00:00Z").shape == (24,)

    rain = make_bundle("rain_probability")
    members = dict(rain.members)
    members[2] = replace(
        members[2],
        model=GuardedForecastModel(
            RainModel(0.25), "weather", FEATURE_POLICIES["weather"],
        ),
    )
    assert replace(rain, members=members).predict("2026-01-01T12:00:00Z")[1] == 0.25


def test_manifest_replace_and_temporary_cleanup_failures_preserve_original_error(
    tmp_path, monkeypatch,
):
    bundle = make_bundle()
    destination = tmp_path / "publication-failure"

    real_named_temporary_file = forecast_bundle.tempfile.NamedTemporaryFile
    real_replace = forecast_bundle.os.replace
    real_unlink = forecast_bundle.Path.unlink
    temporary_paths = []

    def tracked_temporary_file(*args, **kwargs):
        temporary = real_named_temporary_file(*args, **kwargs)
        temporary_paths.append(forecast_bundle.Path(temporary.name))
        return temporary

    def fail_manifest_replace(source, target):
        if forecast_bundle.Path(target).name == MANIFEST_FILENAME:
            raise OSError("manifest publication failed")
        return real_replace(source, target)

    def fail_temporary_cleanup(path, *args, **kwargs):
        if temporary_paths and path == temporary_paths[0]:
            raise PermissionError("temporary manifest cleanup failed")
        return real_unlink(path, *args, **kwargs)

    monkeypatch.setattr(
        forecast_bundle.tempfile,
        "NamedTemporaryFile",
        tracked_temporary_file,
    )
    monkeypatch.setattr(forecast_bundle.os, "replace", fail_manifest_replace)
    monkeypatch.setattr(forecast_bundle.Path, "unlink", fail_temporary_cleanup)

    with pytest.raises(BundleVerificationError) as failure:
        save_bundle_artifact(bundle, destination)

    original_error = failure.value.__cause__

    assert isinstance(original_error, OSError)
    assert str(original_error) == "manifest publication failed"
    assert isinstance(original_error.cleanup_error, PermissionError)
    assert str(original_error.cleanup_error) == (
        "temporary manifest cleanup failed"
    )

    assert len(temporary_paths) == 1
    assert temporary_paths[0].exists()

    manifest = json.loads(
        (destination / MANIFEST_FILENAME).read_text(encoding="utf-8")
    )
    assert manifest["metadata"]["bundle_publication_status"] == "pending"
    assert all(
        not member["promoted"]
        for member in manifest["metadata"]["members"].values()
    )

    with pytest.raises(ValueError, match="Pending bundle"):
        load_bundle_artifact(destination)
def test_uv_bundle_clamps_dark_intervals_but_preserves_daylight_predictions():
    bundle = make_bundle("uv")
    origin = pd.Timestamp("2024-06-20T23:00:00Z")

    values = bundle.predict(origin)

    # Horizon 1 targets 2024-06-21 00:00 UTC: fully dark interval.
    assert values[0] == 0.0

    # Horizon 12 targets 2024-06-21 11:00 UTC: daylight prediction.
    assert values[11] > 0.0

    # Horizon 24 targets 2024-06-21 23:00 UTC: fully dark interval.
    assert values[23] == 0.0