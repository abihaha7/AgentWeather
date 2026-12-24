
"""Register validated AgentWeather artifacts in the Hopsworks Model Registry."""

from __future__ import annotations

import argparse
import math
import tomllib
from pathlib import Path
from typing import Any

from src.features.multihorizon_contract import HORIZON_TARGET_SPECS
from src.features.training_adapter import TARGET_SPECS
from src.models.artifacts import load_model_artifact
from src.models.forecast_bundle import validate_bounded_regression_model


def load_hopsworks_credentials() -> tuple[str, str, str]:
    """Read Hopsworks credentials from the existing CLI configuration."""

    config_path = Path.home() / ".hops.toml"

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Hopsworks configuration not found: {config_path}"
        )

    config = tomllib.loads(
        config_path.read_text(encoding="utf-8")
    )

    credentials = config["default"]

    host = credentials["host"].replace(
        "https://", ""
    ).replace(
        "http://", ""
    ).rstrip("/")

    project = credentials["project"]
    api_key = credentials["api_key"]

    if not host or not project or not api_key:
        raise ValueError("Hopsworks configuration is incomplete")

    return host, project, api_key


def extract_scalar_metrics(
    metrics: dict[str, Any],
) -> dict[str, float]:
    """Extract finite numeric scalar metrics for the Hopsworks registry."""

    scalar_metrics: dict[str, float] = {}

    for name, value in metrics.items():
        # Structured metrics, such as confusion matrices, remain in
        # the local artifact manifest and are not sent as registry scalars.
        if isinstance(value, (list, dict, tuple)):
            continue

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            raise ValueError(
                f"Validation metric {name!r} must be a finite number "
                "or a supported structured metric."
            )

        scalar_metrics[name] = float(value)

    if not scalar_metrics:
        raise ValueError(
            "No finite numeric scalar validation metrics were found."
        )

    return scalar_metrics


def validate_artifact(
    artifact_dir: str | Path,
    *,
    require_bounded_inference: bool = False,
) -> tuple[Any, dict[str, Any]]:
    """Validate registration metadata, optionally checking bounded inference.

    This does not certify complete bundle eligibility or operational promotion.
    """

    model, metadata = load_model_artifact(artifact_dir)

    if metadata.get("promoted") is not True:
        raise ValueError(
            "Refusing registration: artifact is not marked as promoted."
        )

    required_fields = (
        "target_name",
        "model_name",
        "task",
        "primary_metric",
        "best_score",
        "baseline_score",
        "candidate_validation_metrics",
        "input_features",
    )

    missing = [
        field for field in required_fields
        if field not in metadata
    ]

    if missing:
        raise ValueError(
            f"Artifact metadata is missing required fields: {missing}"
        )

    metrics = metadata["candidate_validation_metrics"]

    if not isinstance(metrics, dict) or not metrics:
        raise ValueError(
            "Candidate validation metrics must be a non-empty dictionary"
        )

    # Validate that at least one usable scalar metric exists.
    extract_scalar_metrics(metrics)

    if require_bounded_inference:
        target = metadata["target_name"]
        if metadata.get("target_column", target) != target:
            raise ValueError("Artifact target name and column do not match")
        if not isinstance(target, str):
            raise ValueError("Artifact target name must be a string")
        spec = HORIZON_TARGET_SPECS.get(target) or TARGET_SPECS.get(target)
        if spec is None:
            raise ValueError("Cannot verify bounded inference for unknown target")
        if metadata["task"] != spec.task:
            raise ValueError("Artifact task does not match its target")
        validate_bounded_regression_model(
            model,
            task=spec.task,
            circular=spec.circular,
            minimum=spec.minimum,
            maximum=spec.maximum,
        )

    return model, metadata


def build_description(metadata: dict[str, Any]) -> str:
    """Build a concise registry description from artifact metadata."""

    return (
        f"AgentWeather {metadata['target_name']} model. "
        f"Family: {metadata['model_name']}. "
        f"Source: {metadata.get('source_dataset', 'unknown')}. "
        f"Target: {metadata.get('target_column', 'unknown')}. "
        f"Primary validation metric: {metadata['primary_metric']}="
        f"{metadata['best_score']}. "
        f"Persistence/frequency baseline: {metadata['baseline_score']}. "
        "Promoted by the AgentWeather strict validation selector."
    )


def register_model(
    artifact_dir: str | Path,
    registry_name: str,
    version: int,
    dry_run: bool = True,
) -> None:
    """Validate and optionally register one promoted AgentWeather model."""

    if not registry_name.strip():
        raise ValueError("Registry model name cannot be empty")

    if version < 1:
        raise ValueError("Model version must be at least 1")

    artifact_path = Path(artifact_dir).resolve()

    model, metadata = validate_artifact(
        artifact_path, require_bounded_inference=True,
    )

    # Hopsworks receives numeric scalar metrics only.
    # The complete metrics dictionary remains in the local manifest.
    all_metrics = metadata["candidate_validation_metrics"]
    metrics = extract_scalar_metrics(all_metrics)

    structured_metrics = {
        name: value
        for name, value in all_metrics.items()
        if isinstance(value, (list, dict, tuple))
    }

    description = build_description(metadata)

    print("=" * 72)
    print("AGENTWEATHER HOPSWORKS MODEL REGISTRY")
    print("=" * 72)
    print(f"Artifact: {artifact_path}")
    print(f"Registry name: {registry_name}")
    print(f"Requested version: {version}")
    print(
        f"Model class: "
        f"{type(model).__module__}.{type(model).__qualname__}"
    )
    print(f"Target: {metadata['target_name']}")
    print(f"Model family: {metadata['model_name']}")
    print(f"Promoted: {metadata['promoted']}")
    print(f"Registry scalar metrics: {metrics}")

    if structured_metrics:
        print(
            "Structured metrics retained in local manifest: "
            f"{list(structured_metrics)}"
        )

    print(f"Description: {description}")
    print(f"Dry run: {dry_run}")

    if dry_run:
        print(
            "\nDRY RUN PASSED. "
            "No Hopsworks connection or upload performed."
        )
        return

    # Import Hopsworks only when actual cloud registration is requested.
    import hopsworks

    host, project_name, api_key = load_hopsworks_credentials()

    project = hopsworks.login(
        host=host,
        project=project_name,
        api_key_value=api_key,
        engine="python",
    )

    # Check the requested version before creating any registry entry.
    registry = project.get_model_registry()

    existing = registry.get_model(
        registry_name,
        version=version,
    )

    if existing is not None:
        raise FileExistsError(
            f"Registry model already exists: "
            f"{registry_name}, version {version}. "
            "No overwrite was attempted."
        )

    # Create the Hopsworks Python model metadata object.
    registry_model = registry.python.create_model(
        name=registry_name,
        version=version,
        metrics=metrics,
        description=description,
    )

    # Upload the validated local artifact directory.
    print("\nUploading validated artifact to Hopsworks...")

    saved_model = registry_model.save(
        str(artifact_path),
        await_registration=480,
        keep_original_files=False,
    )

    print("\nREGISTRATION COMPLETED")
    print(f"Registered name: {saved_model.name}")
    print(f"Registered version: {saved_model.version}")
    print(f"Registry ID: {saved_model.id}")


def main() -> None:
    """Parse command-line arguments and run registration."""

    parser = argparse.ArgumentParser(
        description=(
            "Register a promoted AgentWeather artifact in Hopsworks."
        )
    )

    parser.add_argument(
        "--artifact-dir",
        required=True,
    )

    parser.add_argument(
        "--registry-name",
        required=True,
    )

    parser.add_argument(
        "--version",
        type=int,
        default=1,
    )

    parser.add_argument(
        "--register",
        action="store_true",
        help=(
            "Perform the actual Hopsworks upload. "
            "Omit for dry-run."
        ),
    )

    args = parser.parse_args()

    register_model(
        artifact_dir=args.artifact_dir,
        registry_name=args.registry_name,
        version=args.version,
        dry_run=not args.register,
    )


if __name__ == "__main__":
    main()
