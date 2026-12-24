"""Tests for verified Hopsworks Feature View training retrieval."""

from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from src.features.hopsworks_feature_view_training import (
    FEATURE_VIEW_SPECS,
    _retrieve_verified_batch,
    _verify_numeric_values,
    _verify_timestamps,
)
from src.features.training_adapter import TrainingBatch


def test_feature_view_specs_cover_all_supported_targets():
    assert len(FEATURE_VIEW_SPECS) == 8

    assert FEATURE_VIEW_SPECS["target_aqi_estimate_t24"]["name"] == (
        "london_aqi_training"
    )
    assert FEATURE_VIEW_SPECS["target_uv_index_t24"]["name"] == (
        "london_uv_training"
    )


def test_numeric_values_accept_matching_finite_values():
    _verify_numeric_values(
        [1.0, 2.0, 3.0],
        [1.0, 2.0, 3.0],
        context="test",
    )


def test_numeric_values_accept_values_within_tolerance():
    _verify_numeric_values(
        [1.0, 2.0],
        [1.0 + 5e-13, 2.0 - 5e-13],
        context="test",
        tolerance=1e-12,
    )


def test_numeric_values_reject_values_outside_tolerance():
    with pytest.raises(ValueError, match="numeric values differ"):
        _verify_numeric_values(
            [1.0, 2.0],
            [1.0, 2.1],
            context="test",
        )


def test_numeric_values_reject_different_shapes():
    with pytest.raises(ValueError, match="value shapes differ"):
        _verify_numeric_values(
            [1.0, 2.0],
            [1.0],
            context="test",
        )


def test_numeric_values_accept_matching_nan_positions():
    _verify_numeric_values(
        [1.0, np.nan, 3.0],
        [1.0, np.nan, 3.0],
        context="test",
    )


def test_numeric_values_reject_different_nan_positions():
    with pytest.raises(
        ValueError,
        match="missing-value positions differ",
    ):
        _verify_numeric_values(
            [1.0, np.nan, 3.0],
            [1.0, 2.0, np.nan],
            context="test",
        )


@pytest.mark.parametrize(
    "expected,actual",
    [
        ([1.0, np.inf], [1.0, np.inf]),
        ([1.0, -np.inf], [1.0, -np.inf]),
        ([1.0, np.inf], [1.0, 2.0]),
        ([1.0, -np.inf], [1.0, 2.0]),
        ([1.0, 2.0], [1.0, np.inf]),
        ([1.0, 2.0], [1.0, -np.inf]),
    ],
)
def test_numeric_values_reject_infinity(expected, actual):
    with pytest.raises(
        ValueError,
        match="infinite numeric values are not permitted",
    ):
        _verify_numeric_values(
            expected,
            actual,
            context="test",
        )


def test_numeric_values_reject_non_numeric_values():
    with pytest.raises((ValueError, TypeError)):
        _verify_numeric_values(
            [1.0, "not-a-number"],
            [1.0, 2.0],
            context="test",
        )


def test_timestamps_accept_equivalent_timezone_representations():
    expected = pd.Series(
        pd.to_datetime(
            [
                "2024-01-01T00:00:00Z",
                "2024-01-01T01:00:00Z",
            ],
            utc=True,
        )
    )

    actual = pd.Series(
        [
            "2024-01-01T01:00:00+01:00",
            "2024-01-01T02:00:00+01:00",
        ]
    )

    _verify_timestamps(
        expected,
        actual,
        context="test",
    )


def test_timestamps_reject_different_row_counts():
    with pytest.raises(ValueError, match="timestamp row count differs"):
        _verify_timestamps(
            pd.Series(["2024-01-01T00:00:00Z"]),
            pd.Series(
                [
                    "2024-01-01T00:00:00Z",
                    "2024-01-01T01:00:00Z",
                ]
            ),
            context="test",
        )


def test_timestamps_reject_different_order_or_values():
    with pytest.raises(ValueError, match="timestamp mismatches"):
        _verify_timestamps(
            pd.Series(
                [
                    "2024-01-01T00:00:00Z",
                    "2024-01-01T01:00:00Z",
                ]
            ),
            pd.Series(
                [
                    "2024-01-01T01:00:00Z",
                    "2024-01-01T00:00:00Z",
                ]
            ),
            context="test",
        )


def test_retrieve_verified_batch_returns_verified_feature_view_data():
    timestamps = pd.Series(
        pd.to_datetime(
            [
                "2024-01-01T00:00:00Z",
                "2024-01-01T01:00:00Z",
            ],
            utc=True,
        )
    )

    batch = TrainingBatch(
        timestamp_utc=timestamps,
        X=pd.DataFrame({"hour": [0, 1]}),
        y=pd.Series([10.0, 20.0]),
    )

    features = pd.DataFrame(
        {
            "timestamp_utc": timestamps,
            "hour": [0, 1],
        }
    )
    labels = pd.DataFrame(
        {"test_label": [10.0, 20.0]}
    )

    feature_view = Mock()
    feature_view.get_training_data.return_value = (
        features,
        labels,
    )

    result = _retrieve_verified_batch(
        feature_view,
        batch,
        ("hour",),
        "test_label",
        context="test",
    )

    pd.testing.assert_series_equal(
        result.timestamp_utc,
        timestamps.reset_index(drop=True),
    )
    pd.testing.assert_frame_equal(
        result.X,
        features.loc[:, ["hour"]].reset_index(drop=True),
    )
    pd.testing.assert_series_equal(
        result.y,
        labels["test_label"].reset_index(drop=True),
    )

    feature_view.get_training_data.assert_called_once()

    call_kwargs = (
        feature_view.get_training_data.call_args.kwargs
    )

    assert call_kwargs["training_dataset_version"] == 1
    assert call_kwargs["event_time"] is True

    pd.testing.assert_frame_equal(
        call_kwargs["spine_df"],
        pd.DataFrame(
            {
                "timestamp_utc": timestamps,
                "hour": [0, 1],
            }
        ),
    )


def test_retrieve_verified_batch_rejects_feature_value_mismatch():
    timestamps = pd.Series(
        pd.to_datetime(
            ["2024-01-01T00:00:00Z"],
            utc=True,
        )
    )

    batch = TrainingBatch(
        timestamp_utc=timestamps,
        X=pd.DataFrame({"hour": [0]}),
        y=pd.Series([10.0]),
    )

    feature_view = Mock()
    feature_view.get_training_data.return_value = (
        pd.DataFrame(
            {
                "timestamp_utc": timestamps,
                "hour": [1],
            }
        ),
        pd.DataFrame({"test_label": [10.0]}),
    )

    with pytest.raises(ValueError, match="numeric values differ"):
        _retrieve_verified_batch(
            feature_view,
            batch,
            ("hour",),
            "test_label",
            context="test",
        )


def test_retrieve_verified_batch_rejects_infinite_feature_values():
    timestamps = pd.Series(
        pd.to_datetime(
            ["2024-01-01T00:00:00Z"],
            utc=True,
        )
    )

    batch = TrainingBatch(
        timestamp_utc=timestamps,
        X=pd.DataFrame({"hour": [0]}),
        y=pd.Series([10.0]),
    )

    feature_view = Mock()
    feature_view.get_training_data.return_value = (
        pd.DataFrame(
            {
                "timestamp_utc": timestamps,
                "hour": [np.inf],
            }
        ),
        pd.DataFrame({"test_label": [10.0]}),
    )

    with pytest.raises(
        ValueError,
        match="infinite numeric values are not permitted",
    ):
        _retrieve_verified_batch(
            feature_view,
            batch,
            ("hour",),
            "test_label",
            context="test",
        )


def test_retrieve_verified_batch_rejects_missing_hour_feature():
    timestamps = pd.Series(
        pd.to_datetime(
            ["2024-01-01T00:00:00Z"],
            utc=True,
        )
    )

    batch = TrainingBatch(
        timestamp_utc=timestamps,
        X=pd.DataFrame({"day": [1]}),
        y=pd.Series([10.0]),
    )

    feature_view = Mock()

    with pytest.raises(
        ValueError,
        match="approved calendar feature 'hour' is missing",
    ):
        _retrieve_verified_batch(
            feature_view,
            batch,
            ("day",),
            "test_label",
            context="test",
        )

    feature_view.get_training_data.assert_not_called()


def test_retrieve_verified_batch_rejects_empty_batch():
    batch = TrainingBatch(
        timestamp_utc=pd.Series(
            pd.to_datetime([], utc=True)
        ),
        X=pd.DataFrame({"hour": pd.Series(dtype=int)}),
        y=pd.Series(dtype=float),
    )

    feature_view = Mock()

    with pytest.raises(
        ValueError,
        match="cannot retrieve an empty batch",
    ):
        _retrieve_verified_batch(
            feature_view,
            batch,
            ("hour",),
            "test_label",
            context="test",
        )

    feature_view.get_training_data.assert_not_called()