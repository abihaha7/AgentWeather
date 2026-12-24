
"""Local serialization and manifest handling for AgentWeather model artifacts."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

import joblib

from src.models.inspection_provenance import require_operational_model


ARTIFACT_FORMAT_VERSION = 1
MODEL_FILENAME = "model.joblib"
MANIFEST_FILENAME = "manifest.json"


class ArtifactSerializationError(RuntimeError):
    """Model serialization failed before artifact publication."""


def _record_cleanup_failure(primary: BaseException, cleanup: Exception) -> None:
    failures = getattr(primary, "cleanup_errors", ())
    setattr(primary, "cleanup_errors", (*failures, cleanup))
    if not hasattr(primary, "cleanup_error"):
        setattr(primary, "cleanup_error", cleanup)
    if hasattr(primary, "add_note"):
        primary.add_note(f"Artifact cleanup failed: {cleanup!r}")


def save_model_artifact(
    model: Any,
    artifact_dir: str | Path,
    metadata: dict[str, Any],
    *,
    include_model_sha256: bool = False,
) -> Path:
    """Save a fitted model and JSON manifest into a new artifact directory.

    Existing non-empty directories are never overwritten.
    """

    if not isinstance(metadata, dict):
        raise TypeError("metadata must be a dictionary")

    require_operational_model(model)
    destination = Path(artifact_dir)

    if destination.exists() and any(destination.iterdir()):
        raise FileExistsError(
            f"Artifact directory is not empty: {destination}"
        )

    model_type = (
        f"{model.__class__.__module__}."
        f"{model.__class__.__qualname__}"
    )

    manifest = {
        "artifact_format_version": ARTIFACT_FORMAT_VERSION,
        "model_file": MODEL_FILENAME,
        "model_type": model_type,
        "metadata": metadata,
    }

    json.dumps(manifest, allow_nan=False)
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(
        prefix=f".{destination.name}.", dir=destination.parent,
    ))
    published = False
    try:
        model_path = staging / MODEL_FILENAME
        try:
            joblib.dump(model, model_path)
        except OSError:
            raise
        except Exception as exc:
            raise ArtifactSerializationError(
                f"Model serialization failed for {destination}"
            ) from exc
        if include_model_sha256:
            manifest["metadata"] = {
                **metadata,
                "model_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
            }
        manifest_text = json.dumps(
            manifest, indent=2, sort_keys=True, allow_nan=False,
        )
        (staging / MANIFEST_FILENAME).write_text(
            manifest_text + "\n", encoding="utf-8",
        )
        destination_was_empty = False
        if destination.exists():
            if any(destination.iterdir()):
                raise FileExistsError(f"Artifact directory is not empty: {destination}")
            destination.rmdir()
            destination_was_empty = True
        try:
            os.rename(staging, destination)
            published = True
        except OSError as exc:
            # Preserve the prior empty-directory behavior when publication fails.
            if not destination.exists() and destination_was_empty:
                try:
                    destination.mkdir()
                except OSError as cleanup_exc:
                    _record_cleanup_failure(exc, cleanup_exc)
            raise
    except BaseException as exc:
        if not published:
            try:
                shutil.rmtree(staging)
            except Exception as cleanup_exc:
                _record_cleanup_failure(exc, cleanup_exc)
        raise

    return destination


def load_model_artifact(
    artifact_dir: str | Path,
) -> tuple[Any, dict[str, Any]]:
    """Load a model artifact and validate its manifest."""
    return _load_model_artifact(artifact_dir, allow_pending_bundle=False)


def _load_model_artifact(
    artifact_dir: str | Path,
    *,
    allow_pending_bundle: bool,
) -> tuple[Any, dict[str, Any]]:

    source = Path(artifact_dir)
    model_path = source / MODEL_FILENAME
    manifest_path = source / MANIFEST_FILENAME

    if not source.is_dir():
        raise FileNotFoundError(
            f"Artifact directory does not exist: {source}"
        )

    if not model_path.is_file():
        raise FileNotFoundError(
            f"Model file is missing: {model_path}"
        )

    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Manifest file is missing: {manifest_path}"
        )

    manifest = json.loads(
        manifest_path.read_text(encoding="utf-8")
    )

    if manifest.get("artifact_format_version") != ARTIFACT_FORMAT_VERSION:
        raise ValueError("Unsupported artifact format version")

    if manifest.get("model_file") != MODEL_FILENAME:
        raise ValueError("Unexpected model filename in manifest")

    if not isinstance(manifest.get("metadata"), dict):
        raise ValueError("Artifact metadata must be a dictionary")
    if (
        manifest["metadata"].get("bundle_publication_status") == "pending"
        and not allow_pending_bundle
    ):
        raise ValueError("Pending bundle artifacts are not operationally promoted")

    # Only load joblib artifacts from trusted sources.
    model = joblib.load(model_path)

    actual_model_type = (
        f"{model.__class__.__module__}."
        f"{model.__class__.__qualname__}"
    )

    if manifest.get("model_type") != actual_model_type:
        raise ValueError(
            "Loaded model type does not match the artifact manifest"
        )

    return model, manifest["metadata"]
