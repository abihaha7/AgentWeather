
"""Train, evaluate, and optionally package AgentWeather models from Hopsworks."""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from io import BytesIO
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.evaluation.selection import (
    CandidatePredictions,
    evaluate_model_candidates,
)
from src.features.forecast_feature_policy import FEATURE_POLICIES
from src.features.hopsworks_training_sources import (
    load_hopsworks_training_sources,
)
from src.features.training_adapter import (
    TARGET_SPECS,
    assemble_training_data,
)
from src.models.artifacts import (
    load_model_artifact,
    save_model_artifact,
)
from src.models.classical.trainer import (
    CircularDirectionModel,
    train_classical_model,
)
from src.models.deep_learning.lstm import (
    LSTMForecastModel,
    train_lstm_model,
)
from src.models.forecast_bundle import validate_bounded_regression_model
from src.models.statistical.trainer import (
    StatisticalForecastModel,
    _load_observed_series,
    _rolling_origin_predictions,
    train_sarimax_model,
)


TARGET_NAMES = tuple(TARGET_SPECS.keys())

_CURRENT_SOURCES: Any | None = None


def parse_arguments() -> argparse.Namespace:
    """Read target, training, and local artifact settings."""

    parser = argparse.ArgumentParser(
        description=(
            "Train and evaluate AgentWeather models using Hopsworks data. "
            "Local artifact packaging is optional; cloud registration "
            "is not performed by this script."
        )
    )

    parser.add_argument(
        "--target",
        action="append",
        choices=TARGET_NAMES,
        help="Target to evaluate. Repeat to select multiple targets.",
    )

    parser.add_argument(
        "--skip-sarimax",
        action="store_true",
        help="Skip SARIMAX training.",
    )

    parser.add_argument(
        "--sarimax-maxiter",
        type=int,
        default=100,
        help="Maximum SARIMAX fitting iterations. Default: 100.",
    )

    parser.add_argument(
        "--skip-lstm",
        action="store_true",
        help="Skip LSTM training.",
    )

    parser.add_argument(
        "--lstm-epochs",
        type=int,
        default=40,
        help="Maximum LSTM training epochs. Default: 40.",
    )

    parser.add_argument(
        "--lstm-batch-size",
        type=int,
        default=64,
        help="LSTM training batch size. Default: 64.",
    )

    parser.add_argument(
        "--save-artifacts",
        action="store_true",
        help="Save locally verified artifacts for promoted models only.",
    )

    parser.add_argument(
        "--artifact-dir",
        type=Path,
        default=Path("artifacts") / "models",
        help="Local artifact root. Default: artifacts/models.",
    )

    return parser.parse_args()


def add_candidate(
    candidates: dict[str, CandidatePredictions],
    name: str,
    data: Any,
    predictions: Any,
) -> None:
    """Add predictions with their exact validation timestamps."""

    values = np.asarray(predictions, dtype=float)

    if values.ndim != 1:
        raise ValueError(
            f"{name} returned predictions with shape {values.shape}; "
            "expected a one-dimensional array."
        )

    if len(values) != len(data.validation.timestamp_utc):
        raise ValueError(
            f"{name} returned {len(values)} predictions for "
            f"{len(data.validation.timestamp_utc)} validation rows."
        )

    candidates[name] = CandidatePredictions(
        timestamp_utc=data.validation.timestamp_utc,
        values=values,
    )


def train_classical_candidates(
    data: Any,
    candidates: dict[str, CandidatePredictions],
    fitted_models: dict[str, Any],
) -> list[str]:
    """Train classical candidates and retain their fitted model objects."""

    failures: list[str] = []

    if data.spec.task == "classification":
        model_names = ("logistic_regression", "random_forest")
    else:
        model_names = ("ridge", "random_forest")

    for model_name in model_names:
        print(f"\nTraining classical model: {model_name}")

        try:
            result = train_classical_model(data, model_name)

            add_candidate(
                candidates,
                model_name,
                data,
                result.validation_predictions,
            )

            fitted_models[model_name] = result.model

            print("Training completed.")
            print(f"Trainer metrics: {result.metrics}")

        except Exception as exc:
            message = f"{model_name}: {type(exc).__name__}: {exc}"
            failures.append(message)

            print(f"MODEL FAILED: {message}")
            traceback.print_exc()

    return failures


def train_lstm_candidate(
    data: Any,
    candidates: dict[str, CandidatePredictions],
    fitted_models: dict[str, Any],
    *,
    epochs: int,
    batch_size: int,
) -> list[str]:
    """Train the LSTM and retain its model and validation predictions."""

    print("\nTraining deep-learning model: LSTM")
    print(f"Maximum epochs: {epochs}")
    print(f"Batch size: {batch_size}")

    try:
        result = train_lstm_model(
            data,
            epochs=epochs,
            batch_size=batch_size,
            verbose=0,
        )

        add_candidate(
            candidates,
            "lstm",
            data,
            result.validation_predictions,
        )

        fitted_models["lstm"] = result.model

        print("LSTM training completed.")
        print(f"Epochs trained: {result.epochs_trained}")
        print(f"Training sequences: {result.training_sequence_count:,}")
        print(f"Validation sequences: {result.validation_sequence_count:,}")
        print(f"Trainer metrics: {result.metrics}")

        return []

    except Exception as exc:
        message = f"lstm: {type(exc).__name__}: {exc}"

        print(f"LSTM FAILED: {message}")
        traceback.print_exc()

        return [message]


def train_statistical_candidate(
    data: Any,
    candidates: dict[str, CandidatePredictions],
    fitted_models: dict[str, Any],
    *,
    maxiter: int,
) -> list[str]:
    """Train SARIMAX using the validated Hopsworks source observations."""

    if data.spec.task != "regression":
        print("\nSARIMAX skipped: classification targets are unsupported.")
        return []

    print("\nTraining statistical model: SARIMAX")

    try:
        result = train_sarimax_model(
            data,
            sources=_CURRENT_SOURCES,
            maxiter=maxiter,
        )

        add_candidate(
            candidates,
            "sarimax",
            data,
            result.validation_predictions,
        )

        fitted_models["sarimax"] = result.model

        print("SARIMAX training completed.")
        print(f"Trainer metrics: {result.metrics}")

        return []

    except Exception as exc:
        message = f"sarimax: {type(exc).__name__}: {exc}"

        print(f"SARIMAX FAILED: {message}")
        traceback.print_exc()

        return [message]


def _json_safe(value: Any) -> Any:
    """Convert common NumPy and tuple values into JSON-compatible values."""

    if isinstance(value, dict):
        return {
            str(key): _json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]

    if isinstance(value, np.ndarray):
        return _json_safe(value.tolist())

    if isinstance(value, np.generic):
        return _json_safe(value.item())

    return value


def build_artifact_metadata(
    target_name: str,
    candidate_name: str,
    data: Any,
    selection: Any,
    candidate_metrics: dict[str, Any],
) -> dict[str, Any]:
    """Build a manifest from the actual target and selection contracts."""

    spec = data.spec

    return _json_safe(
        {
            "project": "AgentWeather",
            "target_name": target_name,
            "target_column": spec.target_column,
            "source_dataset": spec.source_dataset,
            "source_column": spec.source_column,
            "task": spec.task,
            "unit": spec.unit,
            "circular": spec.circular,
            "minimum": spec.minimum,
            "maximum": spec.maximum,
            "model_name": candidate_name,
            "input_features": list(data.train.X.columns),
            "approved_operational_inputs": list(
                FEATURE_POLICIES.get(spec.feature_policy, ())
            ),
            "primary_metric": selection.primary_metric,
            "candidate_validation_metrics": candidate_metrics,
            "baseline_metrics": selection.baseline_metrics,
            "baseline_context": selection.baseline_context,
            "baseline_version": selection.baseline_version,
            "best_score": selection.best_score,
            "baseline_score": selection.baseline_score,
            "promoted": selection.promoted,
            "validation_rows": selection.validation_rows,
            "compared_rows": selection.compared_rows,
            "excluded_baseline_rows": selection.excluded_baseline_rows,
            "training_rows": len(data.train.y),
            "validation_target_rows": len(data.validation.y),
            "model_selection_rule": (
                "Existing selector; winner must strictly beat "
                "the persistence/frequency baseline on the same "
                "comparable validation observations."
            ),
            "validation_early_stopping_note": (
                "LSTM early stopping monitors validation loss. "
                "The validation period is therefore used both for "
                "early stopping and candidate selection; its score "
                "is not an independent final test."
                if candidate_name == "lstm"
                else None
            ),
        }
    )


def _validation_input_frame(data: Any) -> pd.DataFrame:
    """Reconstruct the exact guarded-model validation input frame."""

    timestamps = pd.to_datetime(
        data.validation.timestamp_utc,
        utc=True,
        errors="raise",
    )

    frame = data.validation.X.copy().reset_index(drop=True)
    frame.insert(0, "timestamp_utc", timestamps.reset_index(drop=True))

    return frame


def _predict_classical_model(
    model: Any,
    data: Any,
) -> np.ndarray:
    """Reproduce the validation predictions of a classical model."""

    frame = _validation_input_frame(data)

    if data.spec.task == "classification":
        probabilities = np.asarray(
            model.predict_proba(frame),
            dtype=float,
        )

        if probabilities.ndim != 2 or probabilities.shape[1] < 2:
            raise ValueError(
                "Classification model did not return class probabilities."
            )

        return probabilities[:, 1]

    predictions = np.asarray(model.predict(frame), dtype=float)

    if predictions.ndim != 1:
        raise ValueError(
            "Regression model returned non-one-dimensional predictions."
        )

    return predictions


def _predict_lstm_model(
    model: LSTMForecastModel,
    data: Any,
) -> np.ndarray:
    """Reproduce LSTM validation predictions with explicit prior context."""

    if model.spec.target_column != data.spec.target_column:
        raise ValueError("LSTM artifact target contract does not match.")

    if model.metric != data.spec.feature_policy:
        raise ValueError("LSTM artifact feature policy does not match.")

    if tuple(model.feature_names) != tuple(data.validation.X.columns):
        raise ValueError("LSTM artifact input features do not match.")

    validation_frame = _validation_input_frame(data)

    validation_times = pd.DatetimeIndex(
        pd.to_datetime(
            data.validation.timestamp_utc,
            utc=True,
            errors="raise",
        )
    )

    context_times = pd.date_range(
        end=validation_times[0] - pd.Timedelta(hours=1),
        periods=model.sequence_length - 1,
        freq="h",
        tz="UTC",
    )

    context_frame = pd.DataFrame(
        {"timestamp_utc": context_times}
    )

    return np.asarray(
        model.predict_with_context(
            validation_frame,
            context_frame,
        ),
        dtype=float,
    )


def _predict_sarimax_model(
    model: StatisticalForecastModel,
    data: Any,
    sources: Any,
) -> np.ndarray:
    """Reproduce the trainer's exact rolling-origin SARIMAX predictions."""

    if model.target_name != data.name:
        raise ValueError("SARIMAX artifact target does not match training data.")

    if (
        model.source_dataset != data.spec.source_dataset
        or model.source_column != data.spec.source_column
    ):
        raise ValueError("SARIMAX artifact source contract does not match.")

    observed = _load_observed_series(sources, data)

    validation_origins = pd.DatetimeIndex(
        pd.to_datetime(data.validation.timestamp_utc, utc=True)
    )

    origin_positions = observed.index.get_indexer(validation_origins)

    if (origin_positions < 0).any():
        raise ValueError(
            "Some validation origins are missing from the source timeline."
        )

    if data.spec.circular:
        if model.sine_model is None or model.cosine_model is None:
            raise ValueError(
                "Circular SARIMAX artifact is missing a fitted component."
            )

        if model.fitted_model is not model.sine_model:
            raise ValueError(
                "Circular SARIMAX fitted-model reference is inconsistent."
            )

        radians = np.deg2rad(
            np.mod(observed.to_numpy(dtype=float), 360.0)
        )

        sine_values = np.sin(radians)
        cosine_values = np.cos(radians)

        missing = observed.isna().to_numpy()
        sine_values[missing] = np.nan
        cosine_values[missing] = np.nan

        sine_predictions = _rolling_origin_predictions(
            model.sine_model,
            sine_values,
            origin_positions,
            order=model.order,
            seasonal_order=model.seasonal_order,
            trend=model.trend,
        )

        cosine_predictions = _rolling_origin_predictions(
            model.cosine_model,
            cosine_values,
            origin_positions,
            order=model.order,
            seasonal_order=model.seasonal_order,
            trend=model.trend,
        )

        predictions = np.mod(
            np.rad2deg(
                np.arctan2(sine_predictions, cosine_predictions)
            ),
            360.0,
        )

    else:
        if model.sine_model is not None or model.cosine_model is not None:
            raise ValueError(
                "Ordinary SARIMAX artifact unexpectedly contains "
                "circular components."
            )

        predictions = _rolling_origin_predictions(
            model.fitted_model,
            observed.to_numpy(dtype=float),
            origin_positions,
            order=model.order,
            seasonal_order=model.seasonal_order,
            trend=model.trend,
        )

        if data.spec.minimum is not None:
            predictions = np.maximum(
                predictions,
                data.spec.minimum,
            )

        if data.spec.maximum is not None:
            predictions = np.minimum(
                predictions,
                data.spec.maximum,
            )

    return np.asarray(predictions, dtype=float)


def verify_prediction_equivalence(
    original_model: Any,
    reloaded_model: Any,
    data: Any,
    expected_predictions: Any,
    sources: Any,
) -> None:
    """Require the reloaded artifact to reproduce training predictions."""

    expected = np.asarray(expected_predictions, dtype=float)

    if expected.ndim != 1:
        raise ValueError(
            "Expected validation predictions must be one-dimensional."
        )

    if isinstance(reloaded_model, LSTMForecastModel):
        actual = _predict_lstm_model(
            reloaded_model,
            data,
        )

    elif isinstance(reloaded_model, StatisticalForecastModel):
        actual = _predict_sarimax_model(
            reloaded_model,
            data,
            sources,
        )

    elif isinstance(reloaded_model, CircularDirectionModel):
        actual = np.asarray(
            reloaded_model.predict(_validation_input_frame(data)),
            dtype=float,
        )

    else:
        actual = _predict_classical_model(
            reloaded_model,
            data,
        )

    if actual.shape != expected.shape:
        raise ValueError(
            f"Reloaded prediction shape {actual.shape} differs from "
            f"training prediction shape {expected.shape}."
        )

    if not np.isfinite(actual).all() or not np.isfinite(expected).all():
        raise ValueError(
            "Prediction-equivalence check received non-finite values."
        )

    if data.spec.circular:
        angular_difference = np.abs(
            (actual - expected + 180.0) % 360.0 - 180.0
        )

        maximum_difference = float(angular_difference.max(initial=0.0))

        if maximum_difference > 1e-8:
            raise ValueError(
                "Circular prediction-equivalence check failed. "
                f"Maximum angular difference: {maximum_difference:.12g} degrees."
            )

    else:
        if not np.allclose(
            actual,
            expected,
            rtol=1e-10,
            atol=1e-10,
        ):
            maximum_difference = float(
                np.max(np.abs(actual - expected))
            )

            raise ValueError(
                "Prediction-equivalence check failed. "
                f"Maximum absolute difference: {maximum_difference:.12g}."
            )

    print("Prediction-equivalence verification: PASSED")
    print(f"Verified validation predictions: {len(actual):,}")


def save_promoted_artifact(
    target_name: str,
    candidate_name: str,
    model: Any,
    metadata: dict[str, Any],
    artifact_root: Path,
    data: Any,
    expected_predictions: Any,
    sources: Any,
) -> Path:
    """Save, reload, and verify the selected local model artifact."""

    spec = TARGET_SPECS.get(target_name)
    if spec is None:
        raise ValueError(f"Unknown artifact target: {target_name!r}")
    if data.name != target_name or data.spec.target_column != target_name:
        raise ValueError("Artifact target does not match the training data")
    for field in ("task", "circular", "minimum", "maximum"):
        if getattr(data.spec, field) != getattr(spec, field):
            raise ValueError(f"Training target {field} does not match the target contract")
    if not isinstance(metadata, dict):
        raise TypeError("metadata must be a dictionary")
    for field in ("target_name", "target_column"):
        if metadata.get(field) != target_name:
            raise ValueError(f"Artifact metadata {field} does not match the target")
    for field in ("task", "circular", "minimum", "maximum"):
        if field not in metadata or metadata[field] != getattr(spec, field):
            raise ValueError(f"Artifact metadata {field} does not match the target contract")
    validate_bounded_regression_model(
        model,
        task=spec.task,
        circular=spec.circular,
        minimum=spec.minimum,
        maximum=spec.maximum,
    )
    metadata_text = json.dumps(metadata, indent=2, sort_keys=True, allow_nan=False)
    if json.loads(metadata_text) != metadata:
        raise ValueError("Artifact metadata does not survive a JSON round trip")
    buffer = BytesIO()
    joblib.dump(model, buffer)
    buffer.seek(0)
    preflight_model = joblib.load(buffer)
    if type(preflight_model) is not type(model):
        raise TypeError("Preflight model class differs from the fitted model.")
    validate_bounded_regression_model(
        preflight_model,
        task=spec.task,
        circular=spec.circular,
        minimum=spec.minimum,
        maximum=spec.maximum,
    )
    verify_prediction_equivalence(
        model, preflight_model, data, expected_predictions, sources,
    )

    destination = artifact_root / target_name / candidate_name

    save_model_artifact(
        model,
        destination,
        metadata,
    )

    loaded_model, loaded_metadata = load_model_artifact(destination)

    if loaded_metadata != metadata:
        raise ValueError(
            "Reloaded artifact metadata differs from saved metadata."
        )

    if type(loaded_model) is not type(model):
        raise TypeError(
            "Reloaded artifact model class differs from the fitted model."
        )

    verify_prediction_equivalence(
        model,
        loaded_model,
        data,
        expected_predictions,
        sources,
    )

    manifest_path = destination / "manifest.json"

    with manifest_path.open("r", encoding="utf-8") as file:
        json.load(file)

    print(f"Local artifact saved and reloaded: {destination}")
    print(f"Artifact model class: {type(loaded_model).__name__}")

    return destination


def print_selection_report(
    target_name: str,
    data: Any,
    candidates: dict[str, CandidatePredictions],
    fitted_models: dict[str, Any],
    failures: list[str],
    *,
    save_artifacts: bool,
    artifact_root: Path,
) -> None:
    """Evaluate candidates and optionally package a promoted winner."""

    print("\n" + "=" * 72)
    print(f"MODEL SELECTION: {target_name}")
    print("=" * 72)

    if not candidates:
        print("No candidate models completed successfully.")

        for failure in failures:
            print(f"  FAILED: {failure}")

        return

    selection = evaluate_model_candidates(
        data,
        _CURRENT_SOURCES,
        candidates,
    )

    print(f"Target: {target_name}")
    print(f"Task: {data.spec.task}")
    print(f"Validation rows: {selection.validation_rows}")
    print(f"Rows compared: {selection.compared_rows}")
    print(f"Baseline rows excluded: {selection.excluded_baseline_rows}")
    print(f"Primary metric: {selection.primary_metric}")
    print(f"Baseline score: {selection.baseline_score:.6f}")

    print("\nCandidate scores:")

    for candidate_name, metrics in selection.candidate_metrics.items():
        score = metrics[selection.primary_metric]
        print(f"  {candidate_name}: {score:.6f}")

    print(f"\nBest candidate: {selection.best_candidate}")
    print(f"Best score: {selection.best_score:.6f}")

    if not selection.promoted:
        print("Selection result: DOES NOT BEAT BASELINE")
        print("No artifact saved.")

    else:
        print("Selection result: BEATS BASELINE")

        if not save_artifacts:
            print("Local artifact packaging disabled; no artifact saved.")

        else:
            winner = selection.best_candidate
            model = fitted_models.get(winner)

            if model is None:
                raise RuntimeError(
                    f"Selected candidate {winner!r} has no retained fitted model."
                )

            metadata = build_artifact_metadata(
                target_name,
                winner,
                data,
                selection,
                selection.candidate_metrics[winner],
            )

            save_promoted_artifact(
                target_name,
                winner,
                model,
                metadata,
                artifact_root,
                data,
                candidates[winner].values,
                _CURRENT_SOURCES,
            )

    if failures:
        print("\nModel failures:")

        for failure in failures:
            print(f"  FAILED: {failure}")


def main() -> int:
    """Load Hopsworks data, train, evaluate, and optionally package models."""

    global _CURRENT_SOURCES

    args = parse_arguments()

    if args.sarimax_maxiter < 1:
        print("--sarimax-maxiter must be at least 1.")
        return 2

    if args.lstm_epochs < 1:
        print("--lstm-epochs must be at least 1.")
        return 2

    if args.lstm_batch_size < 1:
        print("--lstm-batch-size must be at least 1.")
        return 2

    selected_targets = args.target or list(TARGET_NAMES)

    print("=" * 72)
    print("AGENTWEATHER HOPSWORKS TRAINING INTEGRATION")
    print("=" * 72)
    print(f"Selected targets: {len(selected_targets)}")
    print(f"SARIMAX enabled: {not args.skip_sarimax}")
    print(f"LSTM enabled: {not args.skip_lstm}")

    if not args.skip_lstm:
        print(f"LSTM maximum epochs: {args.lstm_epochs}")
        print(f"LSTM batch size: {args.lstm_batch_size}")

    print(
        "Local artifact packaging: "
        f"{'ENABLED' if args.save_artifacts else 'DISABLED'}"
    )
    print("Hopsworks Model Registry: DISABLED")
    print("Feature Group modifications: NONE")

    if args.save_artifacts:
        print(f"Artifact root: {args.artifact_dir}")

    print("\nLoading validated Hopsworks training sources...")

    try:
        _CURRENT_SOURCES = load_hopsworks_training_sources()

    except Exception as exc:
        print(
            f"\nHopsworks source loading failed: "
            f"{type(exc).__name__}: {exc}"
        )
        traceback.print_exc()
        return 1

    overall_failures = 0

    for target_name in selected_targets:
        print("\n\n" + "#" * 72)
        print(f"ASSEMBLING TARGET: {target_name}")
        print("#" * 72)

        try:
            data = assemble_training_data(
                _CURRENT_SOURCES,
                target_name,
            )

            print(f"Training rows: {len(data.train.y)}")
            print(f"Validation rows: {len(data.validation.y)}")
            print(f"Input features: {list(data.train.X.columns)}")

            candidates: dict[str, CandidatePredictions] = {}
            fitted_models: dict[str, Any] = {}

            failures = train_classical_candidates(
                data,
                candidates,
                fitted_models,
            )

            if not args.skip_lstm:
                failures.extend(
                    train_lstm_candidate(
                        data,
                        candidates,
                        fitted_models,
                        epochs=args.lstm_epochs,
                        batch_size=args.lstm_batch_size,
                    )
                )

            if not args.skip_sarimax:
                failures.extend(
                    train_statistical_candidate(
                        data,
                        candidates,
                        fitted_models,
                        maxiter=args.sarimax_maxiter,
                    )
                )

            print_selection_report(
                target_name,
                data,
                candidates,
                fitted_models,
                failures,
                save_artifacts=args.save_artifacts,
                artifact_root=args.artifact_dir,
            )

            overall_failures += len(failures)

        except Exception as exc:
            overall_failures += 1

            print(
                f"\nTARGET FAILED: {target_name}: "
                f"{type(exc).__name__}: {exc}"
            )
            traceback.print_exc()

    print("\n" + "=" * 72)
    print("HOPSWORKS TRAINING EVALUATION FINISHED")
    print("=" * 72)
    print(f"Targets requested: {len(selected_targets)}")
    print(f"Model or target failures: {overall_failures}")
    print("Hopsworks Model Registry: untouched.")
    print("Feature Groups: untouched.")

    if args.save_artifacts:
        print("Local artifact packaging was enabled.")
    else:
        print("No local artifacts were requested.")

    return 0 if overall_failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
