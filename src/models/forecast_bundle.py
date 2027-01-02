
"""Immutable multi-horizon metric bundles for AgentWeather forecasts."""

from __future__ import annotations

import hashlib
import copy
import dis
import inspect
import json
import os
import tempfile
import weakref
from dataclasses import dataclass, field, replace
from functools import partial
from numbers import Integral
from pathlib import Path
from types import FunctionType, MappingProxyType, MethodType, ModuleType
from typing import Any, Literal, Mapping

import numpy as np
import pandas as pd
import joblib

from src.features.forecast_feature_policy import (
    FEATURE_POLICIES,
    GuardedForecastModel,
    prepare_forecast_features,
)
from src.features.multihorizon_contract import (
    HORIZONS,
    METRIC_SPECS,
    ForecastTimeline,
    validate_forecast_origin,
)
from src.models.artifacts import (
    ArtifactSerializationError,
    MANIFEST_FILENAME,
    MODEL_FILENAME,
    _load_model_artifact,
    save_model_artifact,
)
from src.models.classical.trainer import (
    BoundedRegressionModel,
    CircularDirectionModel,
)
from src.models.deep_learning.lstm import LSTMForecastModel
from src.models.inspection_provenance import mark_inspection_models, require_operational_model
from src.utils.solar import clamp_uv_predictions_for_dark_intervals


BUNDLE_ARTIFACT_KIND = "forecast_bundle_v1"
BUNDLE_FORMAT_VERSION = 1
BUNDLE_LSTM_SEQUENCE_LENGTH = 24
_PUBLICATION_STATUS = "bundle_publication_status"


class BundleVerificationError(RuntimeError):
    """A persisted bundle failed verification and remains unpromoted."""

    def __init__(self, artifact_path: Path) -> None:
        super().__init__(f"Persisted bundle failed verification: {artifact_path}")
        self.artifact_path = artifact_path


def _state_fingerprint(root: Any) -> str:
    """Fingerprint visible Python state without invoking model serialization hooks."""
    digest = hashlib.sha256()
    seen: dict[int, tuple[int, Any]] = {}

    def update(value: Any) -> None:
        if value is None or isinstance(value, (str, bytes, int, float, bool)):
            digest.update(repr((type(value).__name__, value)).encode("utf-8"))
            return
        key = id(value)
        if key in seen:
            digest.update(f"ref:{seen[key][0]}".encode("ascii"))
            return
        seen[key] = (len(seen), value)
        digest.update(f"{type(value).__module__}.{type(value).__qualname__}".encode("utf-8"))
        if (
            type(value).__module__.startswith("keras.")
            and type(value).__name__ == "Sequential"
        ):
            for layer in value.layers:
                if not type(layer).__module__.startswith("keras."):
                    raise ValueError("Custom Keras layers cannot be verified")
            digest.update(json.dumps(
                value.get_config(), sort_keys=True, allow_nan=False,
            ).encode("utf-8"))
            for weight in value.get_weights():
                update(weight)
            optimizer = getattr(value, "optimizer", None)
            if optimizer is not None:
                digest.update(json.dumps(
                    optimizer.get_config(), sort_keys=True, allow_nan=False,
                ).encode("utf-8"))
                for variable in optimizer.variables:
                    update(np.asarray(variable.numpy()))
        elif isinstance(value, np.ndarray):
            digest.update(repr((value.shape, value.dtype.str)).encode("ascii"))
            if value.dtype.hasobject:
                for item in value.flat:
                    update(item)
            else:
                digest.update(value.tobytes())
        elif isinstance(value, Mapping):
            for name, item in value.items():
                update(name)
                update(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                update(item)
        elif isinstance(value, (set, frozenset)):
            digest.update(joblib.hash(value).encode("ascii"))
        elif isinstance(value, weakref.ReferenceType):
            update(value())
        elif isinstance(value, (FunctionType, MethodType, type, ModuleType)):
            digest.update(repr((getattr(value, "__module__", None), getattr(value, "__qualname__", None))).encode("utf-8"))
        else:
            has_state = hasattr(value, "__dict__")
            if has_state:
                update(vars(value))
            for cls in type(value).__mro__:
                if "__slots__" in cls.__dict__:
                    has_state = True
                slots = cls.__dict__.get("__slots__", ())
                if isinstance(slots, str):
                    slots = (slots,)
                for name in slots:
                    if name.startswith("__") and not name.endswith("__"):
                        name = f"_{cls.__name__.lstrip('_')}{name}"
                    if name not in ("__dict__", "__weakref__") and hasattr(value, name):
                        has_state = True
                        update(name)
                        update(getattr(value, name))
            if not has_state:
                if type(value).__module__.split(".")[0] not in {
                    "builtins", "collections", "datetime", "decimal",
                    "numpy", "pandas", "sklearn", "scipy",
                }:
                    raise ValueError(
                        f"Opaque model state cannot be verified: {type(value).__module__}.{type(value).__qualname__}"
                    )
                digest.update(joblib.hash(value).encode("ascii"))

    update(root)
    return digest.hexdigest()


@dataclass(frozen=True)
class TimedForecast:
    """Forecast values with their common origin and issuance evidence."""

    metric: str
    timeline: ForecastTimeline
    values: tuple[float, ...]

    def __post_init__(self) -> None:
        if len(self.values) != len(HORIZONS) or not np.isfinite(self.values).all():
            raise ValueError("A forecast must contain 24 finite ordered values")


def _utc_now() -> pd.Timestamp:
    return pd.Timestamp.now(tz="UTC")


def validate_bounded_regression_model(
    model: Any,
    *,
    task: str,
    circular: bool,
    minimum: float | None,
    maximum: float | None,
) -> None:
    """Validate the bounded-inference contract without assessing promotion."""
    if task != "regression" or circular or (
        minimum is None and maximum is None
    ):
        return

    if isinstance(model, BoundedRegressionModel):
        model_minimum, model_maximum = model.minimum, model.maximum
    elif isinstance(model, LSTMForecastModel):
        spec = model.spec
        if spec.task != task or spec.circular:
            raise ValueError("LSTM model task does not match bounded regression")
        model_minimum, model_maximum = spec.minimum, spec.maximum
    else:
        raise ValueError(
            "Bounded regression requires a supported prediction wrapper; "
            "legacy or unrecognized models cannot enter a new bundle"
        )

    if model_minimum != minimum or model_maximum != maximum:
        raise ValueError("Bounded regression model bounds do not match the target")


def _validate_model_features(
    model: Any,
    *,
    expected_features: tuple[str, ...],
    feature_policy: str,
    horizon: int,
) -> None:
    if not isinstance(model, (GuardedForecastModel, CircularDirectionModel, LSTMForecastModel)):
        raise ValueError(
            f"Horizon {horizon} model has no supported feature guard"
        )
    seen: set[tuple[int, bool]] = set()
    active_guards: set[int] = set()

    def visit_attribute(owner: Any, name: str) -> None:
        missing = object()
        dependency = inspect.getattr_static(owner, name, missing)
        if dependency is missing:
            raise ValueError(f"Horizon {horizon} callable has opaque attribute dependencies")
        if isinstance(dependency, (staticmethod, classmethod)):
            dependency = dependency.__func__
        if isinstance(dependency, property):
            if dependency.fget is None:
                raise ValueError(f"Horizon {horizon} wrapper has an opaque property")
            dependency = dependency.fget
        elif inspect.ismemberdescriptor(dependency):
            return
        elif inspect.isdatadescriptor(dependency):
            raise ValueError(f"Horizon {horizon} wrapper has an opaque descriptor")
        if isinstance(dependency, ModuleType):
            raise ValueError(f"Horizon {horizon} callable has opaque module dependencies")
        visit(dependency, False)

    def visit(value: Any, has_origin: bool) -> None:
        if value is None or isinstance(
            value,
            (
                str, bytes, int, float, bool, np.ndarray, pd.DataFrame, pd.Series,
                type, ModuleType,
            ),
        ):
            return
        if isinstance(value, GuardedForecastModel) and id(value) in active_guards:
            raise ValueError(f"Horizon {horizon} contains cyclic feature guards")
        key = (id(value), has_origin)
        if key in seen:
            return
        seen.add(key)
        if isinstance(value, partial):
            visit(value.args, False)
            visit(value.keywords, False)
            visit(vars(value), False)
            visit(value.func, False)
        elif isinstance(value, weakref.ReferenceType):
            visit(value(), False)
        elif isinstance(value, MethodType):
            visit(value.__self__, False)
            visit(value.__func__, False)
        elif isinstance(value, FunctionType):
            if (value.__module__ or "").split(".")[0] in {
                "sklearn", "numpy", "scipy", "tensorflow", "keras",
            }:
                return
            visit(vars(value), False)
            visit(value.__defaults__, False)
            visit(value.__kwdefaults__, False)
            instructions = tuple(dis.get_instructions(value))
            for index, instruction in enumerate(instructions):
                if instruction.opname not in ("LOAD_GLOBAL", "LOAD_NAME"):
                    continue
                name = instruction.argval
                if name in {"getattr", "globals", "locals", "vars", "eval", "exec", "__import__"}:
                    raise ValueError(
                        f"Horizon {horizon} callable has opaque dependencies: "
                        f"{type(value).__module__}.{type(value).__qualname__}"
                    )
                if name in value.__globals__:
                    dependency = value.__globals__[name]
                    if isinstance(dependency, ModuleType):
                        if dependency.__name__.split(".")[0] not in {"numpy", "pandas", "math"}:
                            raise ValueError(
                                f"Horizon {horizon} callable has opaque module dependencies: "
                                f"{value.__module__}.{value.__qualname__} references {dependency.__name__}"
                            )
                        if index + 1 < len(instructions) and instructions[index + 1].opname in ("LOAD_ATTR", "LOAD_METHOD"):
                            name = instructions[index + 1].argval
                            visit_attribute(dependency, name)
                    elif isinstance(dependency, type):
                        if issubclass(
                            dependency, (GuardedForecastModel, CircularDirectionModel, LSTMForecastModel),
                        ):
                            raise ValueError(
                                f"Horizon {horizon} callable dynamically constructs a feature guard"
                            )
                        if index + 1 < len(instructions) and instructions[index + 1].opname in ("LOAD_ATTR", "LOAD_METHOD"):
                            visit_attribute(dependency, instructions[index + 1].argval)
                    else:
                        visit(dependency, False)
            for cell in value.__closure__ or ():
                try:
                    contents = cell.cell_contents
                except ValueError:
                    continue
                visit(contents, False)
        elif isinstance(value, CircularDirectionModel):
            if not has_origin:
                raise ValueError(f"Horizon {horizon} nested model cannot receive the origin")
            visit(value.sine_model, True)
            visit(value.cosine_model, True)
            if not all(
                isinstance(component, GuardedForecastModel)
                for component in (value.sine_model, value.cosine_model)
            ):
                raise ValueError(f"Horizon {horizon} circular model requires guarded components")
        elif isinstance(value, (GuardedForecastModel, LSTMForecastModel)):
            if isinstance(value, GuardedForecastModel):
                names, policy = value._features, value._metric
            else:
                names, policy = value.feature_names, value.metric
                if (
                    not isinstance(value.sequence_length, Integral)
                    or value.sequence_length != BUNDLE_LSTM_SEQUENCE_LENGTH
                ):
                    raise ValueError(
                        f"Horizon {horizon} LSTM sequence length must be "
                        f"{BUNDLE_LSTM_SEQUENCE_LENGTH}"
                    )
            if tuple(names) != expected_features or policy != feature_policy:
                raise ValueError(f"Horizon {horizon} model features do not match policy")
            if not has_origin:
                raise ValueError(
                    f"Horizon {horizon} nested feature guard cannot receive the origin"
                )
            if isinstance(value, GuardedForecastModel):
                active_guards.add(id(value))
                try:
                    visit(value._estimator, isinstance(value._estimator, GuardedForecastModel))
                finally:
                    active_guards.remove(id(value))
            else:
                visit(value.keras_model, False)
                visit(value.scaler, False)
        elif isinstance(value, Mapping):
            for item in value.keys():
                visit(item, False)
            for item in value.values():
                visit(item, False)
        elif isinstance(value, (list, tuple, set, frozenset)):
            for item in value:
                visit(item, False)
        else:
            if hasattr(value, "__dict__"):
                for item in vars(value).values():
                    visit(item, False)
            module = type(value).__module__.split(".")[0]
            if module not in {"sklearn", "numpy", "scipy", "tensorflow", "keras", "builtins"}:
                for cls in type(value).__mro__:
                    if "__getattr__" in cls.__dict__ or (
                        "__getattribute__" in cls.__dict__ and cls is not object
                    ):
                        raise ValueError(f"Horizon {horizon} wrapper has opaque attribute lookup")
                for method_name in ("predict", "predict_proba", "predict_with_context", "transform", "__call__"):
                    method = inspect.getattr_static(type(value), method_name, None)
                    if isinstance(method, (staticmethod, classmethod)):
                        method = method.__func__
                    if isinstance(method, FunctionType):
                        visit(method, False)
                        for name in method.__code__.co_names:
                            dependency = inspect.getattr_static(type(value), name, None)
                            if dependency is not None:
                                visit_attribute(type(value), name)
                    elif method is not None and (
                        method_name != "__call__" or callable(value)
                    ):
                        raise ValueError(f"Horizon {horizon} wrapper has opaque dependencies")
                if callable(value) and not hasattr(value, "__dict__") and not hasattr(type(value), "__slots__"):
                    raise ValueError(
                        f"Horizon {horizon} callable has opaque dependencies: "
                        f"{type(value).__module__}.{type(value).__qualname__}"
                    )
            for cls in type(value).__mro__:
                slots = cls.__dict__.get("__slots__", ())
                if isinstance(slots, str):
                    slots = (slots,)
                for name in slots:
                    if name.startswith("__") and not name.endswith("__"):
                        name = f"_{cls.__name__.lstrip('_')}{name}"
                    if name not in ("__dict__", "__weakref__") and hasattr(value, name):
                        visit(getattr(value, name), False)

    visit(model, True)


@dataclass(frozen=True)
class BundleMember:
    """One selected, operationally eligible exact-horizon model."""

    horizon: int
    target_column: str
    model_family: str
    model: Any
    task: Literal["regression", "classification"]
    feature_policy: str
    circular: bool
    minimum: float | None
    maximum: float | None
    validation_metrics: Mapping[str, Any]
    baseline_metrics: Mapping[str, Any]
    promoted: bool
    operationally_eligible: bool
    serving_requirements: tuple[str, ...] = ()
    training_boundaries: Mapping[str, str] | None = None
    baseline_context: Literal["retrospective", "operational"] | None = None
    baseline_version: str | None = None
    baseline_won: bool = False
    _inspection_only: bool = field(default=False, repr=False, compare=False)

    def __getstate__(self) -> dict[str, Any]:
        if getattr(self, "_inspection_only", False):
            raise ValueError("Inspection-only bundle members cannot be serialized")
        return dict(self.__dict__)


def validate_bundle_member(
    metric: str,
    member: BundleMember,
    *,
    enforce_inference: bool = True,
) -> None:
    """Validate one member without asserting that a complete bundle exists."""
    metric_spec = METRIC_SPECS[metric]
    horizon = member.horizon
    if enforce_inference and getattr(member, "_inspection_only", False):
        raise ValueError("Inspection-only bundle members cannot be used operationally")
    if enforce_inference:
        require_operational_model(member.model)
    expected_target = metric_spec.target_name(horizon)
    if member.target_column != expected_target:
        raise ValueError(
            f"Horizon {horizon} target mismatch: "
            f"expected {expected_target!r}, got {member.target_column!r}"
        )
    if not member.promoted and not member.baseline_won:
        raise ValueError(f"Horizon {horizon} did not beat its baseline")
    if not member.operationally_eligible:
        raise ValueError(f"Horizon {horizon} is not operationally eligible")
    if member.feature_policy != metric_spec.feature_policy:
        raise ValueError(f"Horizon {horizon} uses the wrong feature policy")
    if member.serving_requirements:
        raise ValueError(
            f"Horizon {horizon} requires unsupported state: "
            f"{list(member.serving_requirements)}"
        )
    if member.task != metric_spec.task:
        raise ValueError(f"Horizon {horizon} task does not match the metric")
    if member.minimum != metric_spec.minimum:
        raise ValueError(f"Horizon {horizon} minimum does not match the metric")
    if member.maximum != metric_spec.maximum:
        raise ValueError(f"Horizon {horizon} maximum does not match the metric")
    if enforce_inference:
        _validate_model_features(
            member.model,
            expected_features=tuple(FEATURE_POLICIES[metric_spec.feature_policy]),
            feature_policy=metric_spec.feature_policy,
            horizon=horizon,
        )
        validate_bounded_regression_model(
            member.model,
            task=metric_spec.task,
            circular=metric_spec.circular,
            minimum=metric_spec.minimum,
            maximum=metric_spec.maximum,
        )


@dataclass(frozen=True)
class ForecastBundle:
    """One metric's 24 independently selected direct-horizon models."""

    metric: str
    members: Mapping[int, BundleMember]
    bundle_version: int
    metadata: Mapping[str, Any]
    _inspection_only: bool = field(default=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._inspection_only:
            raise ValueError("Inspection-only bundles cannot be reconstructed")
        object.__setattr__(self, "members", MappingProxyType(dict(self.members)))
        if self.metric not in METRIC_SPECS:
            raise ValueError(f"Unknown bundle metric: {self.metric!r}")
        if self.bundle_version < 1:
            raise ValueError("Bundle version must be at least one")
        self._validate_members()
        self._validate_metadata()

    def __getstate__(self) -> dict[str, Any]:
        if getattr(self, "_inspection_only", False):
            raise ValueError("Inspection-only bundles cannot be serialized")
        state = dict(self.__dict__)
        state["members"] = dict(self.members)
        return state

    def __setstate__(self, state: dict[str, Any]) -> None:
        for name, value in state.items():
            if name == "members":
                value = MappingProxyType(dict(value))
            object.__setattr__(self, name, value)

    def _validate_members(
        self, *, enforce_bounded_inference: bool = True
    ) -> None:
        if enforce_bounded_inference and getattr(self, "_inspection_only", False):
            raise ValueError("Inspection-only bundles cannot be used operationally")
        expected = set(HORIZONS)
        actual = set(self.members)
        if actual != expected:
            missing = sorted(expected - actual)
            unexpected = sorted(actual - expected)
            raise ValueError(
                "Bundle must contain exactly horizons 1 through 24; "
                f"missing={missing}, unexpected={unexpected}"
            )

        seen_targets: set[str] = set()
        for horizon in HORIZONS:
            member = self.members[horizon]
            if member.horizon != horizon:
                raise ValueError(
                    f"Bundle member key {horizon} has horizon "
                    f"{member.horizon}"
                )
            if member.target_column in seen_targets:
                raise ValueError(
                    f"Duplicate bundle target: {member.target_column}"
                )
            seen_targets.add(member.target_column)
            validate_bundle_member(
                self.metric, member, enforce_inference=enforce_bounded_inference,
            )

    def _validate_metadata(
        self, *, enforce_features: bool = True, metadata: Mapping[str, Any] | None = None,
    ) -> None:
        metadata = self.metadata if metadata is None else metadata
        required = {
            "artifact_kind",
            "bundle_format_version",
            "metric",
            "unit",
            "horizons",
            "feature_policy_version",
            "input_features",
            "bundle_eligible",
            "members",
        }
        missing = required.difference(metadata)
        if missing:
            raise ValueError(
                f"Bundle metadata is missing fields: {sorted(missing)}"
            )
        if metadata["artifact_kind"] != BUNDLE_ARTIFACT_KIND:
            raise ValueError("Unexpected bundle artifact kind")
        if metadata["bundle_format_version"] != BUNDLE_FORMAT_VERSION:
            raise ValueError("Unsupported bundle format version")
        if metadata["metric"] != self.metric:
            raise ValueError("Bundle metadata metric does not match")
        if enforce_features and tuple(metadata["input_features"]) != tuple(
            FEATURE_POLICIES[METRIC_SPECS[self.metric].feature_policy]
        ):
            raise ValueError("Bundle metadata features do not match policy")
        if tuple(metadata["horizons"]) != HORIZONS:
            raise ValueError("Bundle metadata horizons must be 1 through 24")
        if metadata["bundle_eligible"] is not True:
            raise ValueError("Only complete eligible bundles can be constructed")

    def predict(self, forecast_origin_utc: Any) -> np.ndarray:
        """Predict 24 values without asserting or inventing an issuance time."""
        self._validate_members()
        self._validate_metadata()
        origin = validate_forecast_origin(forecast_origin_utc)

        metric_spec = METRIC_SPECS[self.metric]
        features = tuple(FEATURE_POLICIES[metric_spec.feature_policy])
        base = pd.DataFrame({"timestamp_utc": [origin]})
        calendar = prepare_forecast_features(
            base,
            metric_spec.feature_policy,
            features,
        )
        model_frame = pd.concat([base, calendar], axis=1)
        context_times = pd.date_range(
            end=origin - pd.Timedelta(hours=1),
            periods=BUNDLE_LSTM_SEQUENCE_LENGTH - 1,
            freq="h",
            tz="UTC",
        )
        context_frame = pd.DataFrame({"timestamp_utc": context_times})

        predictions = []
        for horizon in HORIZONS:
            member = self.members[horizon]
            model = member.model
            if hasattr(model, "predict_with_context"):
                raw = model.predict_with_context(model_frame, context_frame)
            elif member.task == "classification":
                probabilities = np.asarray(
                    model.predict_proba(model_frame),
                    dtype=float,
                )
                if probabilities.ndim != 2 or probabilities.shape != (1, 2):
                    raise ValueError(
                        f"Horizon {horizon} classifier did not return "
                        "one two-class probability row"
                    )
                classes = self._model_classes(model)
                positive = np.flatnonzero(classes == 1)
                if len(positive) != 1:
                    raise ValueError(
                        f"Horizon {horizon} classifier must expose "
                        "one positive class"
                    )
                raw = np.asarray(
                    [probabilities[0, positive[0]]],
                    dtype=float,
                )
            else:
                raw = np.asarray(model.predict(model_frame), dtype=float)

            values = np.asarray(raw, dtype=float).reshape(-1)
            if len(values) != 1 or not np.isfinite(values).all():
                raise ValueError(
                    f"Horizon {horizon} returned invalid predictions"
                )
            predictions.append(float(values[0]))

        values = np.asarray(predictions, dtype=float)

        # Apply the same physically grounded UV dark-interval rule used
        # during candidate evaluation, using each horizon's target time.
        if metric_spec.feature_policy == "uv":
            target_timestamps = pd.DatetimeIndex(
                [
                    origin + pd.Timedelta(hours=horizon)
                    for horizon in HORIZONS
                ]
            )
            values = clamp_uv_predictions_for_dark_intervals(
                values,
                target_timestamps,
            )

        if metric_spec.task == "classification" and (
            (values < 0.0) | (values > 1.0)
        ).any():
            raise ValueError("Rain probabilities must be between 0 and 1")
        if (
            metric_spec.minimum is not None
            and (values < metric_spec.minimum).any()
        ):
            raise ValueError(
                f"{self.metric} predictions fall below the valid minimum"
            )
        if metric_spec.circular and (values >= 360.0).any():
            raise ValueError(
                "Wind directions must be normalized to [0, 360)"
            )
        if (
            metric_spec.maximum is not None
            and not metric_spec.circular
            and (values > metric_spec.maximum).any()
        ):
            raise ValueError(
                f"{self.metric} predictions exceed the valid maximum"
            )
        if not np.isfinite(values).all():
            raise ValueError("Bundle produced non-finite predictions")
        return values

    def predict_retrospective(self, forecast_origin_utc: Any) -> TimedForecast:
        """Return historical or unissued predictions without issuance evidence."""
        timeline = ForecastTimeline(validate_forecast_origin(forecast_origin_utc))
        return TimedForecast(
            self.metric, timeline, tuple(self.predict(timeline.forecast_origin_utc)),
        )

    def issue(self, forecast_origin_utc: Any) -> TimedForecast:
        """Issue locally after prediction; external publication needs its own timestamp."""
        origin = validate_forecast_origin(forecast_origin_utc)
        values = tuple(self.predict(origin))
        timeline = ForecastTimeline(origin, _utc_now())
        return TimedForecast(self.metric, timeline, values)

    @staticmethod
    def _model_classes(model: Any) -> np.ndarray:
        estimator = model
        while isinstance(estimator, GuardedForecastModel):
            estimator = estimator._estimator
        if hasattr(estimator, "named_steps"):
            estimator = estimator.named_steps.get("model", estimator)
        if not hasattr(estimator, "classes_"):
            raise ValueError("Classifier model does not expose fitted classes")
        return np.asarray(estimator.classes_)


def build_bundle_metadata(bundle: ForecastBundle) -> dict[str, Any]:
    """Build JSON-safe metadata for an eligible bundle."""
    members = {}
    for horizon in HORIZONS:
        member = bundle.members[horizon]
        members[str(horizon)] = {
            "target_column": member.target_column,
            "model_family": member.model_family,
            "task": member.task,
            "validation_metrics": dict(member.validation_metrics),
            "baseline_metrics": dict(member.baseline_metrics),
            "baseline_context": member.baseline_context,
            "baseline_version": member.baseline_version,
            "promoted": member.promoted,
            "baseline_won": member.baseline_won or member.promoted,
            "operationally_eligible": member.operationally_eligible,
            "serving_requirements": list(member.serving_requirements),
            "training_boundaries": (
                dict(member.training_boundaries)
                if member.training_boundaries is not None
                else None
            ),
        }
    return {
        **dict(bundle.metadata),
        "members": members,
    }


def save_bundle_artifact(
    bundle: ForecastBundle,
    artifact_dir: str | Path,
) -> Path:
    """Save an immutable bundle and add the model joblib SHA-256."""
    bundle._validate_members()
    bundle._validate_metadata()
    destination = Path(artifact_dir)
    promoted_bundle = replace(
        bundle,
        members={
            horizon: replace(member, promoted=True)
            for horizon, member in bundle.members.items()
        },
    )
    metadata = build_bundle_metadata(promoted_bundle)
    serialized_bundle = replace(promoted_bundle, metadata=metadata)
    try:
        expected_hash = _state_fingerprint(serialized_bundle)
    except Exception as exc:
        raise ArtifactSerializationError("Bundle state could not be serialized") from exc
    pending_metadata = {
        **metadata,
        "members": {
            horizon: {**member, "promoted": False}
            for horizon, member in metadata["members"].items()
        },
        _PUBLICATION_STATUS: "pending",
    }
    saved = save_model_artifact(
        serialized_bundle, destination, pending_metadata,
        include_model_sha256=True,
    )
    try:
        reloaded, manifest_metadata = _load_bundle_artifact(
            saved, require_bounded_inference=True, allow_pending=True,
        )
        if {
            key: value for key, value in manifest_metadata.items()
            if key != "model_sha256"
        } != pending_metadata:
            raise ValueError("Reloaded bundle manifest differs from the original metadata")
        if _state_fingerprint(reloaded) != expected_hash:
            raise ValueError("Reloaded bundle state differs from the original")
        reference = replace(
            serialized_bundle, members=copy.deepcopy(dict(serialized_bundle.members)),
        )
        verify_bundle_prediction_equivalence(
            reference, reloaded, "2024-01-01T00:00:00Z",
        )
        manifest_path = saved / MANIFEST_FILENAME
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["metadata"][_PUBLICATION_STATUS] = "promoted"
        manifest["metadata"]["members"] = metadata["members"]
        content = json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n"
        temporary = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=saved, delete=False,
        )
        temporary_path = Path(temporary.name)
        try:
            with temporary:
                temporary.write(content)
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temporary_path, manifest_path)
        except BaseException as exc:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
            except OSError as cleanup_exc:
                setattr(exc, "cleanup_error", cleanup_exc)
                if hasattr(exc, "add_note"):
                    exc.add_note(f"Manifest cleanup failed: {cleanup_exc!r}")
            raise
    except Exception as exc:
        raise BundleVerificationError(saved) from exc
    return saved


def load_bundle_artifact(
    artifact_dir: str | Path,
    *,
    require_bounded_inference: bool = True,
) -> tuple[ForecastBundle, dict[str, Any]]:
    """Load a bundle with strict bounded-inference validation by default.

    Disable bounded-inference validation only to inspect a legacy bundle.
    """
    return _load_bundle_artifact(
        artifact_dir, require_bounded_inference=require_bounded_inference,
        allow_pending=not require_bounded_inference,
    )


def _load_bundle_artifact(
    artifact_dir: str | Path,
    *,
    require_bounded_inference: bool,
    allow_pending: bool,
) -> tuple[ForecastBundle, dict[str, Any]]:
    source = Path(artifact_dir)
    manifest = json.loads(
        (source / MANIFEST_FILENAME).read_text(encoding="utf-8")
    )
    metadata = manifest.get("metadata")
    if not isinstance(metadata, dict):
        raise ValueError("Artifact metadata must be a dictionary")
    status = metadata.get(_PUBLICATION_STATUS)
    if status not in (None, "pending", "promoted"):
        raise ValueError("Unexpected bundle publication status")
    if status == "pending" and not allow_pending:
        raise ValueError("Pending bundle artifacts are not operationally promoted")
    expected = metadata.get("model_sha256")
    if not isinstance(expected, str) or len(expected) != 64:
        raise ValueError("Bundle manifest is missing a valid model SHA-256")
    actual = hashlib.sha256(
        (source / MODEL_FILENAME).read_bytes()
    ).hexdigest()
    if actual != expected:
        raise ValueError("Bundle model SHA-256 does not match the manifest")
    bundle, loaded_metadata = _load_model_artifact(
        source, allow_pending_bundle=allow_pending,
    )
    if loaded_metadata != metadata:
        raise ValueError("Bundle metadata changed during artifact loading")
    if not isinstance(bundle, ForecastBundle):
        raise TypeError("Loaded artifact is not a ForecastBundle")
    bundle._validate_members(enforce_bounded_inference=require_bounded_inference)
    bundle._validate_metadata(enforce_features=require_bounded_inference)
    bundle._validate_metadata(
        enforce_features=require_bounded_inference, metadata=metadata,
    )
    if require_bounded_inference and any(
        not member.promoted for member in bundle.members.values()
    ):
        raise ValueError("Strict loading requires promoted bundle members")
    if not require_bounded_inference:
        for member in bundle.members.values():
            mark_inspection_models(member.model)
        if status == "pending":
            object.__setattr__(bundle, "metadata", {
                **dict(bundle.metadata),
                "members": metadata["members"],
                _PUBLICATION_STATUS: "pending",
            })
        object.__setattr__(
            bundle, "members",
            MappingProxyType({
                horizon: replace(
                    member, _inspection_only=True,
                    promoted=False if status == "pending" else member.promoted,
                    baseline_won=member.baseline_won or member.promoted,
                )
                for horizon, member in bundle.members.items()
            }),
        )
        object.__setattr__(bundle, "_inspection_only", True)
    return bundle, metadata


def verify_bundle_prediction_equivalence(
    original: ForecastBundle,
    reloaded: ForecastBundle,
    forecast_origin_utc: Any,
) -> np.ndarray:
    """Require a reloaded bundle to reproduce every hourly prediction."""
    expected = np.asarray(
        original.predict(forecast_origin_utc),
        dtype=float,
    )
    actual = np.asarray(
        reloaded.predict(forecast_origin_utc),
        dtype=float,
    )
    if expected.shape != (24,) or actual.shape != expected.shape:
        raise ValueError(
            "Bundle prediction shapes must both be exactly 24 values"
        )
    if not np.isfinite(expected).all() or not np.isfinite(actual).all():
        raise ValueError(
            "Bundle prediction equivalence received non-finite values"
        )
    if expected.size and not np.allclose(
        expected,
        actual,
        rtol=1e-10,
        atol=1e-10,
    ):
        maximum_difference = float(np.max(np.abs(expected - actual)))
        raise ValueError(
            "Reloaded bundle predictions differ. "
            f"Maximum absolute difference: {maximum_difference:.12g}"
        )
    return actual
