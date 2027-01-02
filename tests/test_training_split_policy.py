"""Regression tests for the named historical training split policy."""

from __future__ import annotations

import json
import argparse
from pathlib import Path

import pandas as pd

import scripts.train_horizon_bundles as cli
from src.features.training_adapter import build_horizon_split_masks
from src.features.training_split_policy import FIXED_2023_2024_V1
from src.models.statistical.trainer import (
    TEMPERATURE_FIT_END_UTC,
    TEMPERATURE_FIT_ROWS,
    TEMPERATURE_FIT_START_UTC,
)


def test_fixed_policy_exact_boundaries():
    policy = FIXED_2023_2024_V1

    assert policy.name == "fixed_2023_2024_v1"
    assert policy.version == 1
    assert policy.training_start_utc == pd.Timestamp("2023-01-01T00:00:00Z")
    assert policy.training_end_utc == pd.Timestamp("2023-12-30T23:00:00Z")
    assert policy.embargo_start_utc == pd.Timestamp("2023-12-31T00:00:00Z")
    assert policy.embargo_end_utc == pd.Timestamp("2023-12-31T23:00:00Z")
    assert policy.validation_start_utc == pd.Timestamp("2024-01-01T00:00:00Z")
    assert policy.validation_end_utc == pd.Timestamp("2024-12-30T23:00:00Z")
    assert policy.target_end_utc == pd.Timestamp("2025-01-01T00:00:00Z")
    assert policy.embargo_hours == 24
    assert policy.max_horizon_hours == 24


def test_policy_masks_preserve_embargo_and_target_cutoff():
    times = pd.date_range(
        "2023-12-29T00:00:00Z",
        "2025-01-02T00:00:00Z",
        freq="h",
        tz="UTC",
    )
    masks = build_horizon_split_masks(
        times,
        [True] * len(times),
        horizon=24,
    )

    embargo_times = times[masks.training_embargo]
    assert len(embargo_times) == 24
    assert embargo_times[0] == FIXED_2023_2024_V1.embargo_start_utc
    assert embargo_times[-1] == FIXED_2023_2024_V1.embargo_end_utc
    assert (
        times[masks.training][-1]
        == FIXED_2023_2024_V1.training_end_utc
    )
    assert (
        times[masks.validation][0]
        == FIXED_2023_2024_V1.validation_start_utc
    )
    assert (
        times[masks.validation][-1]
        == FIXED_2023_2024_V1.validation_end_utc
    )
    assert not masks.training[masks.training_embargo].any()
    assert not masks.validation[masks.training_embargo].any()
    eligible_targets = times[masks.eligible] + pd.Timedelta(hours=24)
    assert (eligible_targets < FIXED_2023_2024_V1.target_end_utc).all()


def test_sarimax_boundaries_derive_from_policy():
    assert TEMPERATURE_FIT_START_UTC == (
        FIXED_2023_2024_V1.training_start_utc
    )
    assert TEMPERATURE_FIT_END_UTC == FIXED_2023_2024_V1.training_end_utc
    assert TEMPERATURE_FIT_ROWS == 8736


def test_lead_report_contains_split_policy_provenance(
    tmp_path,
    monkeypatch,
    capsys,
):
    policy_path = tmp_path / "report.json"
    monkeypatch.setattr(
        cli,
        "_write_lead_report",
        lambda directory, run_id, configuration, hashes, lead: (
            policy_path.write_text(
                json.dumps(configuration),
                encoding="utf-8",
            )
        ),
    )
    args = argparse.Namespace()
    args.metric = ["temperature"]
    args.lead = [1]
    args.source = "hopsworks"
    args.hopsworks_export_path = None
    args.execute = False
    args.save_bundles = False
    args.bundle_version = 1
    args.artifact_root = Path("unused")
    args.lstm_epochs = 1
    args.lstm_batch_size = 1
    args.sarimax_maxiter = 1
    args.skip_lstm = False
    args.skip_sarimax = False
    args.report_dir = tmp_path

    assert cli.run(args) == 0
    output = capsys.readouterr().out
    plan, _ = json.JSONDecoder().raw_decode(output)

    assert plan["split_policy"] == FIXED_2023_2024_V1.report()
