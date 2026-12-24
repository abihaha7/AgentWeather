
"""Tests for safe AgentWeather Hopsworks Model Registry integration."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from src.features.forecast_feature_policy import (
    FEATURE_POLICIES,
    GuardedForecastModel,
)
from src.models.artifacts import save_model_artifact
from src.models.classical.trainer import BoundedRegressionModel
import src.registry.hopsworks_model_registry as registry_module


class DummyModel:
    """Minimal model object for registry tests."""


def valid_metadata() -> dict:
    """Return representative metadata from a promoted artifact."""

    return {
        "promoted": True,
        "target_name": "target_temperature_t24_c",
        "model_name": "sarimax",
        "task": "regression",
        "primary_metric": "rmse",
        "best_score": 2.6851,
        "baseline_score": 2.7059,
        "candidate_validation_metrics": {
            "rmse": 2.6851,
            "mae": 2.1148,
            "r2": 0.7526,
        },
        "input_features": ["hour", "day", "month"],
        "source_dataset": "weather",
        "target_column": "target_temperature_t24_c",
    }


def patch_artifact_loader(monkeypatch, metadata=None, model=None):
    """Replace artifact loading with a controlled test artifact."""

    if metadata is None:
        metadata = valid_metadata()
    if model is None:
        model = DummyModel()

    monkeypatch.setattr(
        registry_module,
        "load_model_artifact",
        lambda artifact_dir: (model, metadata),
    )


def test_validate_artifact_accepts_promoted_model(monkeypatch, tmp_path):
    """A valid promoted artifact should pass validation."""

    patch_artifact_loader(monkeypatch)

    model, metadata = registry_module.validate_artifact(tmp_path)

    assert isinstance(model, DummyModel)
    assert metadata["promoted"] is True
    assert metadata["target_name"] == "target_temperature_t24_c"


def test_registry_bounded_inference_check_rejects_legacy_but_preserves_loading(
    tmp_path,
):
    metadata = valid_metadata()
    metadata.update(
        target_name="target_humidity_t24_pct",
        target_column="target_humidity_t24_pct",
        model_name="ridge",
    )
    features = FEATURE_POLICIES["weather"]
    legacy = GuardedForecastModel(DummyModel(), "weather", features)
    legacy_path = save_model_artifact(legacy, tmp_path / "legacy", metadata)
    loaded, _ = registry_module.validate_artifact(legacy_path)
    assert type(loaded) is GuardedForecastModel
    with pytest.raises(ValueError, match="supported prediction wrapper"):
        registry_module.validate_artifact(
            legacy_path, require_bounded_inference=True,
        )

    compliant = BoundedRegressionModel(
        DummyModel(), "weather", features, 0.0, 100.0,
    )
    compliant_path = save_model_artifact(
        compliant, tmp_path / "compliant", metadata,
    )
    loaded, _ = registry_module.validate_artifact(
        compliant_path, require_bounded_inference=True,
    )
    assert type(loaded) is BoundedRegressionModel


@pytest.mark.parametrize(
    "updates, message",
    [
        ({"target_column": "rain_event_t24"}, "name and column"),
        (
            {"target_name": "unknown", "target_column": "unknown"},
            "unknown target",
        ),
        ({"task": "classification"}, "task does not match"),
    ],
)
def test_registry_bounded_check_rejects_unverifiable_target(
    monkeypatch, tmp_path, updates, message,
):
    metadata = valid_metadata()
    metadata.update(updates)
    patch_artifact_loader(monkeypatch, metadata)
    with pytest.raises(ValueError, match=message):
        registry_module.validate_artifact(
            tmp_path, require_bounded_inference=True,
        )


def test_registry_bounded_check_does_not_require_wrapper_for_classification(
    tmp_path,
):
    metadata = valid_metadata()
    metadata.update(
        target_name="rain_event_t24",
        target_column="rain_event_t24",
        task="classification",
    )
    model = GuardedForecastModel(
        DummyModel(), "weather", FEATURE_POLICIES["weather"],
    )
    path = save_model_artifact(model, tmp_path / "classification", metadata)
    loaded, _ = registry_module.validate_artifact(
        path, require_bounded_inference=True,
    )
    assert type(loaded) is GuardedForecastModel


@pytest.mark.parametrize("dry_run", [True, False])
def test_registration_rejects_legacy_before_cloud_access(
    monkeypatch, tmp_path, dry_run,
):
    metadata = valid_metadata()
    metadata.update(
        target_name="target_humidity_t24_pct",
        target_column="target_humidity_t24_pct",
        model_name="ridge",
    )
    legacy = GuardedForecastModel(
        DummyModel(), "weather", FEATURE_POLICIES["weather"],
    )
    path = save_model_artifact(legacy, tmp_path / "legacy", metadata)
    monkeypatch.setattr(
        registry_module,
        "load_hopsworks_credentials",
        lambda: pytest.fail("Legacy registration must not access credentials"),
    )
    monkeypatch.setitem(
        sys.modules,
        "hopsworks",
        SimpleNamespace(login=lambda **kwargs: pytest.fail("Unexpected login")),
    )
    with pytest.raises(ValueError, match="supported prediction wrapper"):
        registry_module.register_model(
            path, "synthetic", 1, dry_run=dry_run,
        )


def test_registration_dry_run_accepts_compliant_bounded_model(tmp_path, capsys):
    metadata = valid_metadata()
    metadata["model_name"] = "ridge"
    model = BoundedRegressionModel(
        DummyModel(), "weather", FEATURE_POLICIES["weather"], -273.15, None,
    )
    path = save_model_artifact(model, tmp_path / "compliant", metadata)
    registry_module.register_model(path, "synthetic", 1, dry_run=True)
    assert "DRY RUN PASSED" in capsys.readouterr().out


def test_registration_rejects_mismatched_bounded_model(tmp_path):
    metadata = valid_metadata()
    metadata.update(
        target_name="target_humidity_t24_pct",
        target_column="target_humidity_t24_pct",
        model_name="ridge",
    )
    model = BoundedRegressionModel(
        DummyModel(), "weather", FEATURE_POLICIES["weather"], 0.0, 99.0,
    )
    path = save_model_artifact(model, tmp_path / "wrong-bounds", metadata)
    with pytest.raises(ValueError, match="bounds do not match"):
        registry_module.register_model(path, "synthetic", 1, dry_run=True)


def test_registration_dry_run_accepts_classification_model(tmp_path, capsys):
    metadata = valid_metadata()
    metadata.update(
        target_name="rain_event_t24",
        target_column="rain_event_t24",
        task="classification",
    )
    model = GuardedForecastModel(
        DummyModel(), "weather", FEATURE_POLICIES["weather"],
    )
    path = save_model_artifact(model, tmp_path / "classification", metadata)
    registry_module.register_model(path, "synthetic", 1, dry_run=True)
    assert "DRY RUN PASSED" in capsys.readouterr().out


def test_validate_artifact_rejects_unpromoted_model(monkeypatch, tmp_path):
    """An unpromoted artifact must never be registered."""

    metadata = valid_metadata()
    metadata["promoted"] = False
    patch_artifact_loader(monkeypatch, metadata)

    with pytest.raises(ValueError, match="not marked as promoted"):
        registry_module.validate_artifact(tmp_path)


def test_validate_artifact_rejects_missing_metadata(monkeypatch, tmp_path):
    """Required metadata fields must be present."""

    metadata = valid_metadata()
    del metadata["input_features"]
    patch_artifact_loader(monkeypatch, metadata)

    with pytest.raises(ValueError, match="input_features"):
        registry_module.validate_artifact(tmp_path)


def test_validate_artifact_rejects_non_finite_metrics(
    monkeypatch,
    tmp_path,
):
    """NaN and infinite validation metrics must be rejected."""

    metadata = valid_metadata()
    metadata["candidate_validation_metrics"]["rmse"] = float("nan")
    patch_artifact_loader(monkeypatch, metadata)

    with pytest.raises(ValueError, match="finite number"):
        registry_module.validate_artifact(tmp_path)


def test_dry_run_does_not_connect_to_hopsworks(
    monkeypatch,
    tmp_path,
    capsys,
):
    """Dry-run must not attempt a Hopsworks connection."""

    patch_artifact_loader(
        monkeypatch,
        model=BoundedRegressionModel(
            DummyModel(), "weather", FEATURE_POLICIES["weather"], -273.15, None,
        ),
    )

    def unexpected_login(**kwargs):
        raise AssertionError(
            "Hopsworks login must not occur during dry-run"
        )

    monkeypatch.setitem(
        sys.modules,
        "hopsworks",
        SimpleNamespace(login=unexpected_login),
    )

    registry_module.register_model(
        artifact_dir=tmp_path,
        registry_name="agentweather_test_model",
        version=1,
        dry_run=True,
    )

    output = capsys.readouterr().out

    assert "DRY RUN PASSED" in output
    assert "Dry run: True" in output


def test_registration_rejects_existing_model_version(
    monkeypatch,
    tmp_path,
):
    """An existing registry version must never be overwritten."""

    patch_artifact_loader(
        monkeypatch,
        model=BoundedRegressionModel(
            DummyModel(), "weather", FEATURE_POLICIES["weather"], -273.15, None,
        ),
    )

    class DummyRegistry:
        """Mock registry containing an existing model."""

        def get_model(self, name, version):
            assert name == "agentweather_test_model"
            assert version == 1
            return object()

    class DummyProject:
        """Mock Hopsworks project without an unsupported close method."""

        def get_model_registry(self):
            return DummyRegistry()

    project = DummyProject()

    monkeypatch.setattr(
        registry_module,
        "load_hopsworks_credentials",
        lambda: (
            "eu-west.cloud.hopsworks.ai",
            "agentweather_fs26",
            "test",
        ),
    )

    monkeypatch.setitem(
        sys.modules,
        "hopsworks",
        SimpleNamespace(login=lambda **kwargs: project),
    )

    with pytest.raises(FileExistsError, match="already exists"):
        registry_module.register_model(
            artifact_dir=tmp_path,
            registry_name="agentweather_test_model",
            version=1,
            dry_run=False,
        )
