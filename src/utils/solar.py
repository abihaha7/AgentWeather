
"""Solar geometry utilities for London UV forecast post-processing."""
from __future__ import annotations

import numpy as np
import pandas as pd


LONDON_LATITUDE = 51.5072
LONDON_LONGITUDE = -0.1276
APPARENT_HORIZON_DEGREES = -0.833
SOLAR_SAMPLE_MINUTES = 5


def _normalize_unix_timestamps_ns(timestamps: np.ndarray) -> np.ndarray:
    """Normalize Unix timestamps in seconds, ms, us, or ns to nanoseconds."""
    values = np.asarray(timestamps, dtype=np.int64).reshape(-1)

    if values.size == 0:
        return values

    magnitude = int(np.max(np.abs(values.astype(object))))

    if magnitude >= 100_000_000_000_000_000:
        multiplier = 1                  # nanoseconds
    elif magnitude >= 100_000_000_000_000:
        multiplier = 1_000              # microseconds
    elif magnitude >= 100_000_000_000:
        multiplier = 1_000_000          # milliseconds
    else:
        multiplier = 1_000_000_000      # seconds

    return values * multiplier


def _solar_elevation_degrees(timestamps_ns: np.ndarray) -> np.ndarray:
    """Calculate approximate solar elevation using NOAA equations.

    Accepts Unix timestamps in seconds, milliseconds, microseconds,
    or nanoseconds. Values are normalized internally.
    """
    timestamps_ns = _normalize_unix_timestamps_ns(timestamps_ns)

    julian_day = (
        timestamps_ns.astype(np.float64)
        / 1_000_000_000.0
        / 86_400.0
        + 2_440_587.5
    )

    century = (julian_day - 2_451_545.0) / 36_525.0

    longitude = (
        280.46646
        + century * (
            36_000.76983
            + century * 0.0003032
        )
    ) % 360.0

    anomaly = (
        357.52911
        + century * (35_999.05029 - 0.0001537 * century)
    )
    anomaly_rad = np.deg2rad(anomaly)

    eccentricity = (
        0.016708634
        - century * (
            0.000042037
            + 0.0000001267 * century
        )
    )

    equation_center = (
        np.sin(anomaly_rad)
        * (
            1.914602
            - century * (0.004817 + 0.000014 * century)
        )
        + np.sin(2.0 * anomaly_rad)
        * (0.019993 - 0.000101 * century)
        + np.sin(3.0 * anomaly_rad) * 0.000289
    )

    true_longitude = longitude + equation_center
    omega = 125.04 - 1934.136 * century

    apparent_longitude = (
        true_longitude
        - 0.00569
        - 0.00478 * np.sin(np.deg2rad(omega))
    )

    mean_obliquity = (
        23.0
        + (
            26.0
            + (
                21.448
                - century * (
                    46.815
                    + century * (
                        0.00059
                        - century * 0.001813
                    )
                )
            ) / 60.0
        ) / 60.0
    )

    corrected_obliquity = (
        mean_obliquity
        + 0.00256 * np.cos(np.deg2rad(omega))
    )

    declination = np.arcsin(
        np.sin(np.deg2rad(corrected_obliquity))
        * np.sin(np.deg2rad(apparent_longitude))
    )

    obliquity_rad = np.deg2rad(corrected_obliquity)
    longitude_rad = np.deg2rad(longitude)
    y = np.tan(obliquity_rad / 2.0) ** 2

    equation_of_time = 4.0 * np.rad2deg(
        y * np.sin(2.0 * longitude_rad)
        - 2.0 * eccentricity * np.sin(anomaly_rad)
        + 4.0 * eccentricity * y
        * np.sin(anomaly_rad)
        * np.cos(2.0 * longitude_rad)
        - 0.5 * y**2 * np.sin(4.0 * longitude_rad)
        - 1.25 * eccentricity**2 * np.sin(2.0 * anomaly_rad)
    )

    seconds_of_day = (
        timestamps_ns % 86_400_000_000_000
    ).astype(np.float64) / 1_000_000_000.0

    utc_minutes = seconds_of_day / 60.0

    true_solar_minutes = (
        utc_minutes
        + equation_of_time
        + 4.0 * LONDON_LONGITUDE
    ) % 1440.0

    hour_angle = true_solar_minutes / 4.0 - 180.0

    latitude_rad = np.deg2rad(LONDON_LATITUDE)
    hour_angle_rad = np.deg2rad(hour_angle)

    elevation_sine = (
        np.sin(latitude_rad) * np.sin(declination)
        + np.cos(latitude_rad)
        * np.cos(declination)
        * np.cos(hour_angle_rad)
    )

    return np.rad2deg(
        np.arcsin(np.clip(elevation_sine, -1.0, 1.0))
    )


def uv_dark_interval_mask(
    target_timestamps_utc: pd.Series | pd.DatetimeIndex | np.ndarray,
) -> np.ndarray:
    """Return True when the entire preceding hour is astronomically dark."""
    timestamps = pd.DatetimeIndex(
        pd.to_datetime(
            target_timestamps_utc,
            utc=True,
            errors="raise",
        )
    )

    if timestamps.isna().any():
        raise ValueError("Target timestamps must not contain NaT.")

    timestamps_ns = timestamps.as_unit("ns").asi8

    offsets_ns = (
        np.arange(-60, 1, SOLAR_SAMPLE_MINUTES, dtype=np.int64)
        * 60
        * 1_000_000_000
    )

    sample_timestamps_ns = (
        timestamps_ns[:, None] + offsets_ns[None, :]
    )

    elevations = _solar_elevation_degrees(
        sample_timestamps_ns.reshape(-1)
    ).reshape(sample_timestamps_ns.shape)

    maximum_elevation = elevations.max(axis=1)

    return maximum_elevation <= APPARENT_HORIZON_DEGREES


def clamp_uv_predictions_for_dark_intervals(
    predictions: np.ndarray,
    target_timestamps_utc: pd.Series | pd.DatetimeIndex | np.ndarray,
) -> np.ndarray:
    """Set UV predictions to zero when the full preceding hour is dark."""
    values = np.asarray(predictions, dtype=float).reshape(-1).copy()
    dark_mask = uv_dark_interval_mask(target_timestamps_utc)

    if len(values) != len(dark_mask):
        raise ValueError(
            "Prediction and timestamp lengths differ: "
            f"{len(values)} predictions versus {len(dark_mask)} timestamps."
        )

    values[dark_mask] = 0.0
    return values
