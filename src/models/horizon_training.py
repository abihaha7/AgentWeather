"""Local direct-horizon training and bundle-selection orchestration."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Literal, Mapping, Sequence

import numpy as np
import pandas as pd
from src.features.training_split_policy import FIXED_2023_2024_V1

from src.evaluation.selection import (
    CandidatePredictions,
    LEGACY_BASELINE,
    RAIN_PERSISTENCE_BASELINE,
    SelectionResult,
    evaluate_model_candidates,
)
from src.features.forecast_feature_policy import FEATURE_POLICIES
from src.features.multihorizon_contract import (
    HORIZONS,
    METRIC_SPECS,
    metric_target_specs,
)
from src.features.multihorizon_targets import build_weather_horizon_targets
from src.features.training_adapter import (
    AQI_DATASET,
    CANONICAL_DATASET,
    UV_DATASET,
    HorizonMetricTrainingData,
    TrainingSources,
    assemble_horizon_training_data,
    load_training_sources,
)
from src.models.classical.trainer import train_classical_model
from src.models.artifacts import ArtifactSerializationError
from src.models.deep_learning.lstm import (
    LSTMTrainingResult,
    train_lstm_model,
)
from src.models.forecast_bundle import (
    BUNDLE_ARTIFACT_KIND,
    BUNDLE_FORMAT_VERSION,
    BundleMember,
    BundleVerificationError,
    ForecastBundle,
    save_bundle_artifact,
    validate_bundle_member,
)
from src.models.statistical.trainer import (
    StatisticalTrainingResult,
    train_sarimax_model,
)
from src.models.inspection_provenance import contains_inspection_model
from src.utils.solar import clamp_uv_predictions_for_dark_intervals


@dataclass(frozen=True)
class HorizonCandidateResult:
    """One fitted candidate and its exact validation predictions."""

    model_family: str
    model: Any
    predictions: np.ndarray
    operationally_eligible: bool
    serving_requirements: tuple[str, ...] = ()
    training_boundaries: Mapping[str, str] | None = None


@dataclass(frozen=True)
class HorizonLeadFailure:
    """Exception evidence for an unsuccessful lead."""

    stage: Literal[
        "adapter",
        "candidate_orchestration",
        "selection",
        "reporting",
        "bundle_validation",
    ]
    exception_type: str
    message: str


@dataclass(frozen=True)
class HorizonLifecycleFailure:
    """Failure while assembling or persisting a bundle."""

    stage: Literal[
        "bundle_validation",
        "serialization",
        "persistence",
        "reload_validation",
    ]
    exception_type: str
    message: str
    cleanup_exception_type: str | None = None
    cleanup_message: str | None = None


@dataclass(frozen=True)
class HorizonCallbackFailure:
    """One failed callback delivery; callbacks are not retried."""

    horizon: int
    promotion_status: str
    exception_type: str
    message: str


@dataclass(frozen=True)
class HorizonLeadReport:
    """Selection and failure evidence for one metric/lead."""

    metric: str
    horizon: int
    target_column: str
    candidate_families: tuple[str, ...]
    candidate_failures: Mapping[str, str]
    research_selection: SelectionResult | None
    operational_selection: SelectionResult | None
    selected_family: str | None
    promoted: bool
    operationally_eligible: bool
    model: Any | None = field(default=None, repr=False)
    validation_predictions: np.ndarray | None = field(default=None, repr=False)
    validation_metrics: Mapping[str, Any] = field(default_factory=dict)
    baseline_metrics: Mapping[str, Any] = field(default_factory=dict)
    training_boundaries: Mapping[str, str] | None = None
    serving_requirements: tuple[str, ...] = ()
    lead_failure: HorizonLeadFailure | None = None
    candidate_operational_eligibility: Mapping[str, bool] = field(
        default_factory=dict
    )
    promotion_status: Literal[
        "pending",
        "validated",
        "promoted",
        "not_promoted",
    ] = "not_promoted"
    serialization_status: Literal[
        "not_attempted",
        "succeeded",
        "failed",
        "unknown",
    ] = "not_attempted"
    bundle_failure: HorizonLifecycleFailure | None = None
    baseline_context: Literal[
        "retrospective",
        "operational",
    ] | None = field(init=False, default=None)
    baseline_version: str | None = field(init=False, default=None)

    def __post_init__(self) -> None:
        if self.operational_selection is not None:
            object.__setattr__(
                self,
                "baseline_context",
                self.operational_selection.baseline_context,
            )
            object.__setattr__(
                self,
                "baseline_version",
                self.operational_selection.baseline_version,
            )


@dataclass(frozen=True)
class MetricTrainingReport:
    """All-lead evidence and optional complete bundle for one metric."""

    metric: str
    leads: tuple[HorizonLeadReport, ...]
    bundle: ForecastBundle | None
    complete: bool
    saved_artifact: Path | None = None
    bundle_status: Literal[
        "incomplete",
        "validated",
        "promoted",
    ] = "incomplete"
    serialization_status: Literal[
        "not_attempted",
        "succeeded",
        "failed",
        "unknown",
    ] = "not_attempted"
    bundle_failure: HorizonLifecycleFailure | None = None
    callback_failures: tuple[HorizonCallbackFailure, ...] = ()


def _progress(message: str) -> None:
    """Emit a flushed stage marker for native-crash localization."""

    print(
        f"[AgentWeather stage] {message}",
        flush=True,
    )


def prepare_horizon_sources(
    sources: TrainingSources,
) -> TrainingSources:
    """Generate weather lead targets once and preserve AQI/UV sources."""

    return sources._replace(
        weather=build_weather_horizon_targets(sources.weather)
    )


def dataset_hashes() -> dict[str, str]:
    """Return immutable hashes for the three Phase 1/2 training sources."""

    paths = {
        "weather": CANONICAL_DATASET,
        "aqi": AQI_DATASET,
        "uv": UV_DATASET,
    }

    hashes = {}

    for name, path in paths.items():
        digest = hashlib.sha256()

        with path.open("rb") as source:
            for chunk in iter(
                lambda: source.read(1024 * 1024),
                b"",
            ):
                digest.update(chunk)

        hashes[name] = digest.hexdigest()

    return hashes


def _classical_families(task: str) -> tuple[str, ...]:
    return (
        (
            "logistic_regression",
            "random_forest",
            "hist_gradient_boosting",
        )
        if task == "classification"
        else ("ridge", "random_forest")
    )


def _candidate_predictions(
    data: HorizonMetricTrainingData,
    candidates: Mapping[str, HorizonCandidateResult],
) -> dict[str, CandidatePredictions]:
    return {
        name: CandidatePredictions(
            timestamp_utc=data.validation.timestamp_utc,
            values=np.asarray(
                candidate.predictions,
                dtype=float,
            ),
        )
        for name, candidate in candidates.items()
    }


def _lstm_boundaries(
    result: LSTMTrainingResult,
) -> dict[str, str]:
    names = (
        "fit_start_utc",
        "fit_end_utc",
        "early_stopping_start_utc",
        "early_stopping_end_utc",
        "validation_start_utc",
        "validation_end_utc",
    )

    return {
        name: value
        for name in names
        if (value := getattr(result, name, None)) is not None
    }


def train_horizon_candidates(
    data: HorizonMetricTrainingData,
    sources: TrainingSources,
    *,
    lstm_epochs: int = 40,
    lstm_batch_size: int = 64,
    sarimax_maxiter: int = 100,
    include_sarimax: bool = True,
    include_lstm: bool = True,
    random_forest_n_jobs: int | None = None,
    progress: Callable[[str], None] = _progress,
    classical_trainer: Callable[..., Any] = train_classical_model,
    lstm_trainer: Callable[..., Any] = train_lstm_model,
    sarimax_trainer: Callable[..., Any] = train_sarimax_model,
) -> tuple[
    dict[str, HorizonCandidateResult],
    dict[str, str],
]:
    """Train every configured family for one exact horizon."""

    candidates: dict[str, HorizonCandidateResult] = {}
    failures: dict[str, str] = {}

    for family in _classical_families(data.spec.task):
        progress(
            f"{data.name} candidate_start family={family}"
        )

        try:
            result = classical_trainer(
                data,
                family,
                random_forest_n_jobs=random_forest_n_jobs,
            )

            candidates[family] = HorizonCandidateResult(
                family,
                result.model,
                np.asarray(
                    result.validation_predictions,
                    dtype=float,
                ),
                True,
            )

            progress(
                f"{data.name} candidate_evaluation_complete family={family}"
            )

        except Exception as exc:
            failures[family] = (
                f"{type(exc).__name__}: {exc}"
            )

        finally:
            progress(
                f"{data.name} candidate_cleanup_complete family={family}"
            )

    if include_lstm:
        progress(
            f"{data.name} candidate_start family=lstm"
        )

        try:
            result = lstm_trainer(
                data,
                epochs=lstm_epochs,
                batch_size=lstm_batch_size,
                verbose=0,
                isolate_early_stopping=True,
                scale_target=(
                    data.spec.feature_policy == "uv"
                ),
                progress=lambda stage: progress(
                    f"{data.name} family=lstm stage={stage}"
                ),
            )

            candidates["lstm"] = HorizonCandidateResult(
                "lstm",
                result.model,
                np.asarray(
                    result.validation_predictions,
                    dtype=float,
                ),
                True,
                training_boundaries=_lstm_boundaries(result),
            )

            progress(
                f"{data.name} candidate_evaluation_complete family=lstm"
            )

        except Exception as exc:
            failures["lstm"] = (
                f"{type(exc).__name__}: {exc}"
            )

        finally:
            progress(
                f"{data.name} candidate_cleanup_complete family=lstm"
            )

    if include_sarimax and data.spec.task == "regression":
        progress(
            f"{data.name} candidate_start family=sarimax"
        )

        try:
            # Default configuration for non-temperature metrics.
            order = (1, 0, 1)
            seasonal_order = (0, 0, 0, 0)
            maxiter = sarimax_maxiter

            # Previously evaluated winning configurations for temperature.
            if data.spec.metric == "temperature":
                lead = int(data.spec.lead)

                if 5 <= lead <= 10:
                    seasonal_order = (1, 0, 0, 24)
                    maxiter = 50

                elif 11 <= lead <= 23:
                    seasonal_order = (1, 0, 1, 24)
                    maxiter = 50

            result = sarimax_trainer(
                data,
                sources=sources,
                order=order,
                seasonal_order=seasonal_order,
                trend="c",
                maxiter=maxiter,
                fit_start_utc=(
                    FIXED_2023_2024_V1.training_start_utc
                    if data.spec.metric == "temperature"
                    else None
                ),
                fit_end_utc=(
                    FIXED_2023_2024_V1.training_end_utc
                    if data.spec.metric == "temperature"
                    else None
                ),
            )

            candidates["sarimax"] = HorizonCandidateResult(
                "sarimax",
                result.model,
                np.asarray(
                    result.validation_predictions,
                    dtype=float,
                ),
                False,
                (
                    f"requires approved historical {data.spec.source_column} "
                    "state through each forecast origin",
                ),
            )

            progress(
                f"{data.name} candidate_evaluation_complete family=sarimax"
            )

        except Exception as exc:
            failures["sarimax"] = (
                f"{type(exc).__name__}: {exc}"
            )

        finally:
            progress(
                f"{data.name} candidate_cleanup_complete family=sarimax"
            )

    # UV post-processing must use the actual target timestamps.
    # Apply it before evaluation so research selection, operational
    # selection, reports, and saved bundle members use identical values.
    if data.spec.feature_policy == "uv":
        target_timestamps = data.validation.target_timestamp_utc

        for family, candidate in candidates.items():
            corrected_predictions = (
                clamp_uv_predictions_for_dark_intervals(
                    candidate.predictions,
                    target_timestamps,
                )
            )

            candidates[family] = replace(
                candidate,
                predictions=corrected_predictions,
            )

    return candidates, failures


def evaluate_horizon_candidates(
    data: HorizonMetricTrainingData,
    sources: TrainingSources,
    candidates: Mapping[str, HorizonCandidateResult],
) -> tuple[
    SelectionResult | None,
    SelectionResult | None,
    str | None,
]:
    """Select research and model-eligible winners on retrospective rows."""

    if not candidates:
        return None, None, None

    baseline_version = (
        RAIN_PERSISTENCE_BASELINE
        if data.spec.metric == "rain_probability"
        else LEGACY_BASELINE
    )

    predictions = _candidate_predictions(
        data,
        candidates,
    )

    research = evaluate_model_candidates(
        data,
        sources,
        predictions,
        baseline_version=baseline_version,
    )

    operational = {
        name: prediction
        for name, prediction in predictions.items()
        if candidates[name].operationally_eligible
        and not contains_inspection_model(
            candidates[name].model
        )
    }

    if not operational:
        return research, None, None

    operational_selection = evaluate_model_candidates(
        data,
        sources,
        operational,
        baseline_version=baseline_version,
    )

    selected = (
        operational_selection.best_candidate
        if operational_selection.promoted
        else None
    )

    return (
        research,
        operational_selection,
        selected,
    )


def _bundle_from_reports(
    metric: str,
    reports: Sequence[HorizonLeadReport],
    *,
    bundle_version: int,
) -> ForecastBundle | None:
    by_horizon = {
        report.horizon: report
        for report in reports
    }

    if set(by_horizon) != set(HORIZONS):
        return None

    if any(
        report.lead_failure is not None
        or report.model is None
        or report.operational_selection is None
        or not report.operational_selection.promoted
        or report.selected_family is None
        for report in reports
    ):
        return None

    members: dict[int, BundleMember] = {}

    for report in reports:
        members[report.horizon] = _member_from_report(
            report
        )

    metric_spec = METRIC_SPECS[metric]
    feature_names = tuple(
        FEATURE_POLICIES[metric_spec.feature_policy]
    )

    metadata = {
        "artifact_kind": BUNDLE_ARTIFACT_KIND,
        "bundle_format_version": BUNDLE_FORMAT_VERSION,
        "bundle_version": bundle_version,
        "metric": metric,
        "unit": metric_spec.unit,
        "horizons": list(HORIZONS),
        "feature_policy_version": "calendar_v1",
        "input_features": list(feature_names),
        "bundle_eligible": True,
        "members": {},
        "dataset_sha256": dataset_hashes(),
    }

    return ForecastBundle(
        metric=metric,
        members=members,
        bundle_version=bundle_version,
        metadata=metadata,
    )


def _member_from_report(
    report: HorizonLeadReport,
) -> BundleMember:
    spec = metric_target_specs(
        report.metric
    )[report.horizon - 1]

    return BundleMember(
        horizon=report.horizon,
        target_column=report.target_column,
        model_family=str(report.selected_family),
        model=report.model,
        task=spec.task,
        feature_policy=spec.feature_policy,
        circular=spec.circular,
        minimum=spec.minimum,
        maximum=spec.maximum,
        validation_metrics=report.validation_metrics,
        baseline_metrics=report.baseline_metrics,
        baseline_context=report.baseline_context,
        baseline_version=report.baseline_version,
        promoted=False,
        baseline_won=bool(
            report.operational_selection
            and report.operational_selection.promoted
        ),
        operationally_eligible=(
            report.selected_family is not None
        ),
        serving_requirements=report.serving_requirements,
        training_boundaries=report.training_boundaries,
    )


def train_metric_horizon_bundle(
    metric: str,
    sources: TrainingSources | None = None,
    *,
    horizons: Sequence[int] = HORIZONS,
    bundle_version: int = 1,
    lstm_epochs: int = 40,
    lstm_batch_size: int = 64,
    sarimax_maxiter: int = 100,
    include_sarimax: bool = True,
    include_lstm: bool = True,
    random_forest_n_jobs: int | None = None,
    progress: Callable[[str], None] = _progress,
    candidate_trainer: Callable[..., Any] = train_horizon_candidates,
    artifact_root: Path | None = None,
    lead_report_callback: Callable[
        [HorizonLeadReport],
        None,
    ] | None = None,
) -> MetricTrainingReport:
    """Train controlled leads and return selection/bundle evidence."""

    if metric not in METRIC_SPECS:
        raise ValueError(
            f"Unknown forecast metric: {metric!r}"
        )

    selected_horizons = tuple(horizons)

    if (
        not selected_horizons
        or len(set(selected_horizons)) != len(selected_horizons)
        or any(
            horizon not in HORIZONS
            for horizon in selected_horizons
        )
    ):
        raise ValueError(
            "Horizons must be unique values from 1 through 24"
        )

    loaded_sources = prepare_horizon_sources(
        load_training_sources()
        if sources is None
        else sources
    )

    specs = {
        spec.lead: spec
        for spec in metric_target_specs(metric)
    }

    reports: list[HorizonLeadReport] = []
    callback_failures: list[HorizonCallbackFailure] = []

    full_run = (
        set(selected_horizons) == set(HORIZONS)
    )

    def deliver(report: HorizonLeadReport) -> None:
        if lead_report_callback is None:
            return

        try:
            lead_report_callback(report)

        except Exception as exc:
            callback_failures.append(
                HorizonCallbackFailure(
                    report.horizon,
                    report.promotion_status,
                    type(exc).__name__,
                    str(exc),
                )
            )

    for horizon in selected_horizons:
        spec = specs[horizon]

        progress(
            f"metric_start metric={metric} lead={horizon}"
        )

        candidate_families: tuple[str, ...] = ()
        candidate_eligibility: dict[str, bool] = {}
        failures: Mapping[str, str] = {}

        stage: Literal[
            "adapter",
            "candidate_orchestration",
            "selection",
            "reporting",
        ] = "adapter"

        try:
            data = assemble_horizon_training_data(
                loaded_sources,
                spec.target_column,
            )

            stage = "candidate_orchestration"

            candidates, failures = candidate_trainer(
                data,
                loaded_sources,
                lstm_epochs=lstm_epochs,
                lstm_batch_size=lstm_batch_size,
                sarimax_maxiter=sarimax_maxiter,
                include_sarimax=include_sarimax,
                include_lstm=include_lstm,
                random_forest_n_jobs=random_forest_n_jobs,
                progress=progress,
            )

            candidate_families = tuple(candidates)

            for name, candidate in candidates.items():
                candidate_eligibility[name] = False

                if not candidate.operationally_eligible:
                    continue

                try:
                    validate_bundle_member(
                        metric,
                        BundleMember(
                            horizon=horizon,
                            target_column=spec.target_column,
                            model_family=name,
                            model=candidate.model,
                            task=spec.task,
                            feature_policy=spec.feature_policy,
                            circular=spec.circular,
                            minimum=spec.minimum,
                            maximum=spec.maximum,
                            validation_metrics={},
                            baseline_metrics={},
                            promoted=False,
                            baseline_won=True,
                            operationally_eligible=True,
                            serving_requirements=(
                                candidate.serving_requirements
                            ),
                        ),
                    )

                except (TypeError, ValueError):
                    continue

                candidate_eligibility[name] = True

            stage = "selection"

            research, operational, selected_family = (
                evaluate_horizon_candidates(
                    data,
                    loaded_sources,
                    candidates,
                )
            )

            stage = "reporting"

            selected = (
                candidates[selected_family]
                if selected_family is not None
                else None
            )

            selected_boundaries = {
                "training_start_utc": (
                    data.train.timestamp_utc.iloc[0].isoformat()
                ),
                "training_end_utc": (
                    data.train.timestamp_utc.iloc[-1].isoformat()
                ),
                "validation_start_utc": (
                    data.validation.timestamp_utc.iloc[0].isoformat()
                ),
                "validation_end_utc": (
                    data.validation.timestamp_utc.iloc[-1].isoformat()
                ),
            }

            if (
                selected is not None
                and selected.training_boundaries is not None
            ):
                selected_boundaries.update(
                    selected.training_boundaries
                )

            validation_metrics = (
                operational.candidate_metrics[selected_family]
                if (
                    operational is not None
                    and selected_family is not None
                )
                else {}
            )

            baseline_metrics = (
                operational.baseline_metrics
                if operational is not None
                else {}
            )

            lead_report = HorizonLeadReport(
                metric=metric,
                horizon=horizon,
                target_column=spec.target_column,
                candidate_families=candidate_families,
                candidate_failures=failures,
                research_selection=research,
                operational_selection=operational,
                selected_family=selected_family,
                promoted=False,
                operationally_eligible=any(
                    candidate_eligibility.values()
                ),
                model=(
                    selected.model
                    if selected is not None
                    else None
                ),
                validation_predictions=(
                    selected.predictions
                    if selected is not None
                    else None
                ),
                validation_metrics=validation_metrics,
                baseline_metrics=baseline_metrics,
                training_boundaries=selected_boundaries,
                serving_requirements=(
                    selected.serving_requirements
                    if selected is not None
                    else ()
                ),
                candidate_operational_eligibility=(
                    candidate_eligibility
                ),
                promotion_status=(
                    "pending"
                    if full_run
                    else "not_promoted"
                ),
            )

            if selected is not None:
                try:
                    validate_bundle_member(
                        metric,
                        _member_from_report(lead_report),
                    )

                except (TypeError, ValueError) as exc:
                    lead_report = replace(
                        lead_report,
                        operationally_eligible=False,
                        candidate_operational_eligibility={
                            **candidate_eligibility,
                            selected_family: False,
                        },
                        lead_failure=HorizonLeadFailure(
                            "bundle_validation",
                            type(exc).__name__,
                            str(exc),
                        ),
                    )

        except Exception as exc:
            lead_report = HorizonLeadReport(
                metric=metric,
                horizon=horizon,
                target_column=spec.target_column,
                candidate_families=candidate_families,
                candidate_failures=failures,
                research_selection=None,
                operational_selection=None,
                selected_family=None,
                promoted=False,
                operationally_eligible=False,
                candidate_operational_eligibility=(
                    candidate_eligibility
                ),
                lead_failure=HorizonLeadFailure(
                    stage=stage,
                    exception_type=type(exc).__name__,
                    message=str(exc),
                ),
                promotion_status=(
                    "pending"
                    if full_run
                    else "not_promoted"
                ),
            )

        deliver(lead_report)

        if lead_report.lead_failure is not None:
            progress(
                f"metric_lead_failed metric={metric} lead={horizon} "
                f"stage={lead_report.lead_failure.stage} "
                f"exception_type={lead_report.lead_failure.exception_type}"
            )

        else:
            progress(
                f"metric_lead_evaluation_complete metric={metric} "
                f"lead={horizon}"
            )

        reports.append(lead_report)

        progress(
            f"metric_lead_complete metric={metric} lead={horizon}"
        )

    bundle_failure = None

    try:
        bundle = _bundle_from_reports(
            metric,
            reports,
            bundle_version=bundle_version,
        )

    except Exception as exc:
        bundle = None

        bundle_failure = HorizonLifecycleFailure(
            "bundle_validation",
            type(exc).__name__,
            str(exc),
        )

    saved = None
    promoted = False

    serialization_status: Literal[
        "not_attempted",
        "succeeded",
        "failed",
        "unknown",
    ] = "not_attempted"

    if bundle is not None and artifact_root is not None:
        destination = (
            Path(artifact_root)
            / metric
            / f"v{bundle_version}"
        )

        try:
            promoted_bundle = replace(
                bundle,
                members={
                    horizon: replace(
                        member,
                        promoted=True,
                    )
                    for horizon, member in bundle.members.items()
                },
            )

            saved = save_bundle_artifact(
                promoted_bundle,
                destination,
            )

            bundle = promoted_bundle
            serialization_status = "succeeded"
            promoted = True

        except BundleVerificationError as exc:
            saved = exc.artifact_path
            serialization_status = "succeeded"

            cause = exc.__cause__ or exc
            cleanup = getattr(
                cause,
                "cleanup_error",
                None,
            )

            bundle_failure = HorizonLifecycleFailure(
                "reload_validation",
                type(cause).__name__,
                str(cause),
                (
                    type(cleanup).__name__
                    if cleanup is not None
                    else None
                ),
                (
                    str(cleanup)
                    if cleanup is not None
                    else None
                ),
            )

        except ArtifactSerializationError as exc:
            serialization_status = "failed"

            cause = exc.__cause__ or exc
            cleanup = getattr(
                exc,
                "cleanup_error",
                None,
            )

            bundle_failure = HorizonLifecycleFailure(
                "serialization",
                type(cause).__name__,
                str(cause),
                (
                    type(cleanup).__name__
                    if cleanup is not None
                    else None
                ),
                (
                    str(cleanup)
                    if cleanup is not None
                    else None
                ),
            )

        except Exception as exc:
            serialization_status = "unknown"

            cleanup = getattr(
                exc,
                "cleanup_error",
                None,
            )

            bundle_failure = HorizonLifecycleFailure(
                "persistence",
                type(exc).__name__,
                str(exc),
                (
                    type(cleanup).__name__
                    if cleanup is not None
                    else None
                ),
                (
                    str(cleanup)
                    if cleanup is not None
                    else None
                ),
            )

    bundle_status = (
        "promoted"
        if promoted
        else "validated"
        if bundle is not None
        else "incomplete"
    )

    if full_run:
        reports = [
            replace(
                report,
                promoted=promoted,
                promotion_status=(
                    "promoted"
                    if promoted
                    else "validated"
                    if bundle is not None
                    else "not_promoted"
                ),
                serialization_status=serialization_status,
                bundle_failure=bundle_failure,
            )
            for report in reports
        ]

        for report in reports:
            deliver(report)

    return MetricTrainingReport(
        metric=metric,
        leads=tuple(reports),
        bundle=bundle,
        complete=bundle is not None,
        saved_artifact=saved,
        bundle_status=bundle_status,
        serialization_status=serialization_status,
        bundle_failure=bundle_failure,
        callback_failures=tuple(callback_failures),
    )
