
"""Tests for solar geometry and UV dark-interval post-processing."""

import numpy as np
import pandas as pd
import pytest

from src.utils.solar import (
    _solar_elevation_degrees,
    clamp_uv_predictions_for_dark_intervals,
    uv_dark_interval_mask,
)


def test_solar_elevation_matches_known_london_solstice_positions():
    timestamps = pd.to_datetime(
        [
            "2024-06-21 00:00:00Z",
            "2024-06-21 12:00:00Z",
            "2024-12-21 00:00:00Z",
            "2024-12-21 12:00:00Z",
        ],
        utc=True,
    ).as_unit("ns")

    elevations = _solar_elevation_degrees(timestamps.asi8)

    assert elevations[0] < -10.0
    assert 60.0 < elevations[1] < 63.0
    assert elevations[2] < -50.0
    assert 14.0 < elevations[3] < 16.0


def test_solar_elevation_is_invariant_to_timestamp_units():
    timestamps = pd.to_datetime(
        [
            "2024-06-21 00:00:00Z",
            "2024-06-21 06:00:00Z",
            "2024-06-21 12:00:00Z",
            "2024-06-21 18:00:00Z",
        ],
        utc=True,
    )

    microseconds = timestamps.as_unit("us").asi8
    nanoseconds = timestamps.as_unit("ns").asi8

    assert np.allclose(
        _solar_elevation_degrees(microseconds),
        _solar_elevation_degrees(nanoseconds),
    )


def test_dark_interval_mask_is_invariant_to_datetime_resolution():
    timestamps = pd.to_datetime(
        [
            "2024-06-21 00:00:00Z",
            "2024-06-21 06:00:00Z",
            "2024-06-21 12:00:00Z",
            "2024-06-21 18:00:00Z",
        ],
        utc=True,
    )

    microsecond_mask = uv_dark_interval_mask(
        timestamps.as_unit("us")
    )
    nanosecond_mask = uv_dark_interval_mask(
        timestamps.as_unit("ns")
    )

    np.testing.assert_array_equal(
        microsecond_mask,
        nanosecond_mask,
    )


def test_dark_interval_mask_identifies_night_and_day():
    timestamps = pd.to_datetime(
        [
            "2024-06-21 00:00:00Z",
            "2024-06-21 12:00:00Z",
        ],
        utc=True,
    )

    mask = uv_dark_interval_mask(timestamps)

    assert mask[0]
    assert not mask[1]


def test_clamp_sets_predictions_to_zero_only_during_dark_intervals():
    timestamps = pd.to_datetime(
        [
            "2024-06-21 00:00:00Z",
            "2024-06-21 12:00:00Z",
        ],
        utc=True,
    )

    predictions = np.array([2.5, 3.5])

    corrected = clamp_uv_predictions_for_dark_intervals(
        predictions,
        timestamps,
    )

    np.testing.assert_allclose(corrected, [0.0, 3.5])
    np.testing.assert_allclose(predictions, [2.5, 3.5])


def test_clamp_rejects_mismatched_prediction_and_timestamp_lengths():
    timestamps = pd.to_datetime(
        ["2024-06-21 00:00:00Z"],
        utc=True,
    )

    with pytest.raises(ValueError, match="lengths differ"):
        clamp_uv_predictions_for_dark_intervals(
            np.array([1.0, 2.0]),
            timestamps,
        )
