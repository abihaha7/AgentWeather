
"""Train AgentWeather models using verified Hopsworks Feature Views."""

from __future__ import annotations

import sys
import traceback
from pathlib import Path
from typing import Any

# Make project modules importable when this script is launched from scripts.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import train_from_hopsworks as runner

from src.features.hopsworks_training_sources import (
    connect_hopsworks,
    load_hopsworks_training_sources,
)
from src.features.hopsworks_feature_view_training import (
    assemble_feature_view_training_data,
)


def main() -> int:
    """Verify Feature View data and optionally train models."""

    verify_only = "--verify-only" in sys.argv
    if verify_only:
        sys.argv.remove("--verify-only")

    args = runner.parse_arguments()

    if args.sarimax_maxiter < 1:
        print("--sarimax-maxiter must be at least 1.")
        return 2
    if args.lstm_epochs < 1:
        print("--lstm-epochs must be at least 1.")
        return 2
    if args.lstm_batch_size < 1:
        print("--lstm-batch-size must be at least 1.")
        return 2

    selected_targets = args.target or list(runner.TARGET_NAMES)

    print("=" * 72)
    print("AGENTWEATHER HOPSWORKS FEATURE VIEW TRAINING")
    print("=" * 72)
    print(f"Selected targets: {selected_targets}")
    print(f"Verification-only: {verify_only}")
    print("Model Registry: DISABLED")
    print("Feature Group modifications: NONE")
    print("Feature View modifications: NONE")

    if verify_only:
        print("Model training and artifact saving: DISABLED")

    # Connect once and reuse the same Feature Store connection.
    try:
        print("\nConnecting to Hopsworks...")
        project, feature_store = connect_hopsworks()
        print(f"Connected project: {project.name}")

        print("\nLoading validated Feature Group sources...")
        sources = load_hopsworks_training_sources(
            feature_store=feature_store
        )
        runner._CURRENT_SOURCES = sources

    except Exception as exc:
        print(
            f"\nHopsworks setup failed: "
            f"{type(exc).__name__}: {exc}"
        )
        traceback.print_exc()
        return 1

    overall_failures = 0

    for target_name in selected_targets:
        print("\n" + "#" * 72)
        print(f"TARGET: {target_name}")
        print("#" * 72)

        try:
            # Build the established local split before Feature View retrieval.
            adapter_data = runner.assemble_training_data(
                sources,
                target_name,
            )

            print(
                f"Adapter training rows: {len(adapter_data.train.y):,}"
            )
            print(
                f"Adapter validation rows: {len(adapter_data.validation.y):,}"
            )

            # This helper verifies timestamps, features, and labels.
            data, provenance = assemble_feature_view_training_data(
                feature_store,
                adapter_data,
            )

            print("\nFeature View provenance:")
            print(f"  Name: {provenance['feature_view_name']}")
            print(f"  Version: {provenance['feature_view_version']}")
            print(
                "  Training dataset version: "
                f"{provenance['training_dataset_version']}"
            )
            print(f"  Label: {provenance['label_name']}")
            print(f"  Verification: {provenance['verification']}")

            print(f"\nTraining rows: {len(data.train.y):,}")
            print(f"Validation rows: {len(data.validation.y):,}")
            print(f"Features: {list(data.train.X.columns)}")

            if verify_only:
                print("\nFeature View verification passed.")
                print("No model was trained or saved.")
                continue

            candidates: dict[
                str, runner.CandidatePredictions
            ] = {}
            fitted_models: dict[str, Any] = {}

            failures = runner.train_classical_candidates(
                data,
                candidates,
                fitted_models,
            )

            if not args.skip_lstm:
                failures.extend(
                    runner.train_lstm_candidate(
                        data,
                        candidates,
                        fitted_models,
                        epochs=args.lstm_epochs,
                        batch_size=args.lstm_batch_size,
                    )
                )

            if not args.skip_sarimax:
                failures.extend(
                    runner.train_statistical_candidate(
                        data,
                        candidates,
                        fitted_models,
                        maxiter=args.sarimax_maxiter,
                    )
                )

            if not candidates:
                print("No candidate models completed.")
                for failure in failures:
                    print(f"  FAILED: {failure}")
                overall_failures += max(1, len(failures))
                continue

            selection = runner.evaluate_model_candidates(
                data,
                sources,
                candidates,
            )

            print("\nMODEL SELECTION")
            print(f"Task: {data.spec.task}")
            print(f"Primary metric: {selection.primary_metric}")
            print(f"Baseline score: {selection.baseline_score:.6f}")

            for candidate_name, metrics in (
                selection.candidate_metrics.items()
            ):
                print(
                    f"  {candidate_name}: "
                    f"{metrics[selection.primary_metric]:.6f}"
                )

            print(f"Best candidate: {selection.best_candidate}")
            print(f"Best score: {selection.best_score:.6f}")

            if not selection.promoted:
                print("Candidate did not beat the baseline.")
                print("No artifact saved.")

            elif not args.save_artifacts:
                print("Candidate beat baseline; artifact saving disabled.")

            else:
                winner = selection.best_candidate
                model = fitted_models.get(winner)

                if model is None:
                    raise RuntimeError(
                        f"No fitted model retained for {winner!r}."
                    )

                metadata = runner.build_artifact_metadata(
                    target_name,
                    winner,
                    data,
                    selection,
                    selection.candidate_metrics[winner],
                )
                metadata["feature_view_provenance"] = provenance

                runner.save_promoted_artifact(
                    target_name,
                    winner,
                    model,
                    metadata,
                    args.artifact_dir,
                    data,
                    candidates[winner].values,
                    sources,
                )

            for failure in failures:
                print(f"  FAILED: {failure}")

            overall_failures += len(failures)

        except Exception as exc:
            overall_failures += 1
            print(
                f"\nTARGET FAILED: {target_name}: "
                f"{type(exc).__name__}: {exc}"
            )
            traceback.print_exc()

    print("\n" + "=" * 72)
    print("FEATURE VIEW RUN FINISHED")
    print("=" * 72)
    print(f"Targets requested: {len(selected_targets)}")
    print(f"Failures: {overall_failures}")
    print("Hopsworks Model Registry: untouched.")
    print("Feature Groups and Feature Views: untouched.")

    if verify_only:
        print("Verification-only: no model training or artifacts.")

    return 0 if overall_failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
