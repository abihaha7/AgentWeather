
"""Tests for local AgentWeather model artifact packaging."""

import json

import joblib
import pytest

from src.models.artifacts import (
    ARTIFACT_FORMAT_VERSION,
    ArtifactSerializationError,
    MANIFEST_FILENAME,
    MODEL_FILENAME,
    load_model_artifact,
    save_model_artifact,
)
import src.models.artifacts as artifacts


class ExampleModel:
    """Small picklable model used to test artifact persistence."""

    def __init__(self, offset: float) -> None:
        self.offset = offset

    def predict(self, values):
        return [value + self.offset for value in values]


class UnserializableModel:
    def __reduce__(self):
        raise TypeError("synthetic serialization failure")


def test_serialization_failure_cleans_staging_and_keeps_empty_destination(tmp_path):
    destination = tmp_path / "existing-empty"
    destination.mkdir()
    with pytest.raises(ArtifactSerializationError) as failure:
        save_model_artifact(UnserializableModel(), destination, {})
    assert isinstance(failure.value.__cause__, TypeError)
    assert list(destination.iterdir()) == []
    assert list(tmp_path.iterdir()) == [destination]


@pytest.mark.parametrize("failure_point", ["model", "manifest", "rename"])
def test_write_and_publish_failures_leave_no_final_artifact(tmp_path, monkeypatch, failure_point):
    destination = tmp_path / "artifact"
    if failure_point == "model":
        def fail_dump(model, path):
            path.write_bytes(b"partial")
            raise OSError("synthetic write failure")
        monkeypatch.setattr(artifacts.joblib, "dump", fail_dump)
    elif failure_point == "manifest":
        def fail_write(*args, **kwargs):
            raise OSError("synthetic write failure")
        monkeypatch.setattr(artifacts.Path, "write_text", fail_write)
    else:
        def fail_rename(*args, **kwargs):
            raise OSError("synthetic rename failure")
        monkeypatch.setattr(artifacts.os, "rename", fail_rename)
    with pytest.raises(OSError, match="synthetic"):
        save_model_artifact(ExampleModel(1), destination, {}, include_model_sha256=True)
    assert not destination.exists()
    assert list(tmp_path.iterdir()) == []


def test_publish_failure_restores_preexisting_empty_directory(tmp_path, monkeypatch):
    destination = tmp_path / "empty"
    destination.mkdir()
    def fail_rename(*args, **kwargs):
        raise OSError("synthetic rename failure")
    monkeypatch.setattr(artifacts.os, "rename", fail_rename)
    with pytest.raises(OSError):
        save_model_artifact(ExampleModel(1), destination, {})
    assert destination.is_dir()
    assert list(destination.iterdir()) == []
    assert list(tmp_path.iterdir()) == [destination]


@pytest.mark.parametrize("failure_point", ["serialization", "persistence"])
def test_cleanup_failure_preserves_primary_error(tmp_path, monkeypatch, failure_point):
    destination = tmp_path / "artifact"
    original_rmtree = artifacts.shutil.rmtree
    def cleanup_then_fail(path):
        original_rmtree(path)
        raise PermissionError("synthetic cleanup failure")
    monkeypatch.setattr(artifacts.shutil, "rmtree", cleanup_then_fail)
    if failure_point == "serialization":
        model = UnserializableModel()
        expected = ArtifactSerializationError
    else:
        model = ExampleModel(1)
        expected = OSError
        def fail_write(*args, **kwargs):
            raise OSError("synthetic persistence failure")
        monkeypatch.setattr(artifacts.Path, "write_text", fail_write)
    with pytest.raises(expected) as failure:
        save_model_artifact(model, destination, {})
    assert isinstance(failure.value.cleanup_error, PermissionError)
    if failure_point == "serialization":
        assert isinstance(failure.value.__cause__, TypeError)
    else:
        assert str(failure.value) == "synthetic persistence failure"
    assert not destination.exists()
    assert list(tmp_path.iterdir()) == []


def test_empty_directory_restoration_failure_does_not_mask_publish_error(tmp_path, monkeypatch):
    destination = tmp_path / "empty"
    destination.mkdir()
    original_mkdir = artifacts.Path.mkdir
    def fail_restore(path, *args, **kwargs):
        if path == destination:
            raise PermissionError("synthetic restore failure")
        return original_mkdir(path, *args, **kwargs)
    def fail_rename(*args, **kwargs):
        raise OSError("synthetic publish failure")
    monkeypatch.setattr(artifacts.Path, "mkdir", fail_restore)
    monkeypatch.setattr(artifacts.os, "rename", fail_rename)
    with pytest.raises(OSError, match="synthetic publish failure") as failure:
        save_model_artifact(ExampleModel(1), destination, {})
    assert isinstance(failure.value.cleanup_error, PermissionError)
    assert list(tmp_path.iterdir()) == []


def test_save_and_load_model_artifact(tmp_path):
    model = ExampleModel(offset=2.5)
    metadata = {
        "target_name": "temperature",
        "model_name": "ridge",
        "validation_rmse": 1.25,
        "features": ["hour", "month"],
    }

    artifact_dir = tmp_path / "temperature_ridge"

    saved_path = save_model_artifact(
        model,
        artifact_dir,
        metadata,
    )

    loaded_model, loaded_metadata = load_model_artifact(saved_path)

    assert saved_path == artifact_dir
    assert loaded_model.predict([1.0, 2.0]) == [3.5, 4.5]
    assert loaded_metadata == metadata


def test_manifest_contains_model_identity_and_version(tmp_path):
    model = ExampleModel(offset=1.0)
    artifact_dir = tmp_path / "manifest_test"

    save_model_artifact(
        model,
        artifact_dir,
        {"target_name": "humidity"},
    )

    manifest = json.loads(
        (artifact_dir / MANIFEST_FILENAME).read_text(
            encoding="utf-8"
        )
    )

    assert manifest["artifact_format_version"] == ARTIFACT_FORMAT_VERSION
    assert manifest["model_file"] == MODEL_FILENAME
    assert manifest["model_type"].endswith("ExampleModel")
    assert manifest["metadata"]["target_name"] == "humidity"


def test_model_file_is_a_valid_joblib_artifact(tmp_path):
    model = ExampleModel(offset=4.0)
    artifact_dir = tmp_path / "joblib_test"

    save_model_artifact(
        model,
        artifact_dir,
        {},
    )

    loaded_model = joblib.load(artifact_dir / MODEL_FILENAME)

    assert loaded_model.predict([1.0]) == [5.0]


def test_existing_nonempty_directory_is_not_overwritten(tmp_path):
    artifact_dir = tmp_path / "existing"
    artifact_dir.mkdir()

    existing_file = artifact_dir / "keep.txt"
    existing_file.write_text("preserve this file", encoding="utf-8")

    with pytest.raises(FileExistsError):
        save_model_artifact(
            ExampleModel(offset=1.0),
            artifact_dir,
            {},
        )

    assert existing_file.read_text(encoding="utf-8") == "preserve this file"


def test_non_json_metadata_is_rejected_before_model_save(tmp_path):
    artifact_dir = tmp_path / "invalid_metadata"

    with pytest.raises(TypeError):
        save_model_artifact(
            ExampleModel(offset=1.0),
            artifact_dir,
            {"invalid": object()},
        )

    assert not (artifact_dir / MODEL_FILENAME).exists()


def test_nan_metadata_is_rejected_before_model_save(tmp_path):
    artifact_dir = tmp_path / "nan_metadata"

    with pytest.raises(ValueError):
        save_model_artifact(
            ExampleModel(offset=1.0),
            artifact_dir,
            {"invalid_score": float("nan")},
        )

    assert not (artifact_dir / MODEL_FILENAME).exists()


def test_missing_model_file_is_reported(tmp_path):
    artifact_dir = tmp_path / "missing_model"
    artifact_dir.mkdir()

    (artifact_dir / MANIFEST_FILENAME).write_text(
        json.dumps(
            {
                "artifact_format_version": ARTIFACT_FORMAT_VERSION,
                "model_file": MODEL_FILENAME,
                "model_type": "example.ExampleModel",
                "metadata": {},
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(FileNotFoundError, match="Model file is missing"):
        load_model_artifact(artifact_dir)


def test_missing_manifest_is_reported(tmp_path):
    artifact_dir = tmp_path / "missing_manifest"
    artifact_dir.mkdir()

    joblib.dump(
        ExampleModel(offset=1.0),
        artifact_dir / MODEL_FILENAME,
    )

    with pytest.raises(FileNotFoundError, match="Manifest file is missing"):
        load_model_artifact(artifact_dir)


def test_unsupported_manifest_version_is_rejected(tmp_path):
    artifact_dir = tmp_path / "unsupported_version"
    artifact_dir.mkdir()

    (artifact_dir / MODEL_FILENAME).touch()
    (artifact_dir / MANIFEST_FILENAME).write_text(
        json.dumps(
            {
                "artifact_format_version": 999,
                "model_file": MODEL_FILENAME,
                "model_type": "example.ExampleModel",
                "metadata": {},
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Unsupported artifact format"):
        load_model_artifact(artifact_dir)


def test_model_type_mismatch_is_rejected(tmp_path):
    artifact_dir = tmp_path / "type_mismatch"

    save_model_artifact(
        ExampleModel(offset=1.0),
        artifact_dir,
        {},
    )

    manifest_path = artifact_dir / MANIFEST_FILENAME
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["model_type"] = "wrong.Model"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(ValueError, match="model type does not match"):
        load_model_artifact(artifact_dir)
