"""CAMS-derived US EPA AQI estimate calculations.

This module implements project-specific hourly adaptations of EPA concentration
methods. It is not a measured, station, certified, or daily regulatory AQI.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
from fractions import Fraction
from typing import Iterable, Literal

import numpy as np
import pandas as pd


TIE_ORDER = ("PM2.5", "PM10", "O3", "SO2", "NO2")
BREAKPOINT_REVISION = pd.Timestamp("2024-05-06", tz="UTC")

PM25_BREAKPOINTS = (
    (0.0, 9.0, 0, 50),
    (9.1, 35.4, 51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 125.4, 151, 200),
    (125.5, 225.4, 201, 300),
    (225.5, 325.4, 301, 500),
)

PM25_BREAKPOINTS_PRE_2024 = (
    (0.0, 12.0, 0, 50),
    (12.1, 35.4, 51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 150.4, 151, 200),
    (150.5, 250.4, 201, 300),
    (250.5, 350.4, 301, 400),
    (350.5, 500.4, 401, 500),
)

PM10_BREAKPOINTS = (
    (0, 54, 0, 50),
    (55, 154, 51, 100),
    (155, 254, 101, 150),
    (255, 354, 151, 200),
    (355, 424, 201, 300),
    (425, 604, 301, 500),
)

PM10_BREAKPOINTS_PRE_2024 = (
    *PM10_BREAKPOINTS[:-1],
    (425, 504, 301, 400),
    (505, 604, 401, 500),
)

O3_8H_BREAKPOINTS = (
    (0.000, 0.054, 0, 50),
    (0.055, 0.070, 51, 100),
    (0.071, 0.085, 101, 150),
    (0.086, 0.105, 151, 200),
    (0.106, 0.200, 201, 300),
)

O3_1H_BREAKPOINTS = (
    (0.125, 0.164, 101, 150),
    (0.165, 0.204, 151, 200),
    (0.205, 0.404, 201, 300),
    (0.405, 0.604, 301, 500),
)

O3_1H_BREAKPOINTS_PRE_2024 = (
    *O3_1H_BREAKPOINTS[:-1],
    (0.405, 0.504, 301, 400),
    (0.505, 0.604, 401, 500),
)

SO2_1H_BREAKPOINTS = (
    (0, 35, 0, 50),
    (36, 75, 51, 100),
    (76, 185, 101, 150),
    (186, 304, 151, 200),
)

SO2_24H_BREAKPOINTS = (
    (305, 604, 201, 300),
    (605, 1004, 301, 500),
)

SO2_24H_BREAKPOINTS_PRE_2024 = (
    *SO2_24H_BREAKPOINTS[:-1],
    (605, 804, 301, 400),
    (805, 1004, 401, 500),
)

NO2_1H_BREAKPOINTS = (
    (0, 53, 0, 50),
    (54, 100, 51, 100),
    (101, 360, 101, 150),
    (361, 649, 151, 200),
    (650, 1249, 201, 300),
    (1250, 2049, 301, 500),
)

NO2_1H_BREAKPOINTS_PRE_2024 = (
    *NO2_1H_BREAKPOINTS[:-1],
    (1250, 1649, 301, 400),
    (1650, 2049, 401, 500),
)


def _finite_float(value: object) -> float | None:
    if value is None or pd.isna(value):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid pollutant concentration: {value!r}") from exc
    if not np.isfinite(number) or number < 0:
        raise ValueError(f"Invalid pollutant concentration: {value!r}")
    return number


def round_half_up(value: float, places: int = 0) -> float:
    quantum = Decimal("1").scaleb(-places)
    return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP))


def truncate(value: float, decimals: int = 0) -> float:
    if not np.isfinite(value):
        return float("nan")
    quantum = Decimal("1").scaleb(-decimals)
    return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_DOWN))


def truncate_gas_concentration(
    concentration_ug_m3: object, molecular_weight: float, decimals: int
) -> float:
    concentration = _finite_float(concentration_ug_m3)
    if concentration is None:
        return float("nan")
    # Keep the actual input float exact until the EPA truncation is complete.
    converted = (
        Fraction.from_float(concentration) * Fraction("24.45")
        / Fraction(str(molecular_weight))
    )
    scale = 10 ** decimals
    return (converted * scale // 1) / scale


def interpolate_subindex(
    concentration: float,
    breakpoints: Iterable[tuple[float, float, int, int]],
) -> int | None:
    concentration = float(concentration)
    if not np.isfinite(concentration) or concentration < 0:
        raise ValueError(f"Invalid pollutant concentration: {concentration!r}")
    segments = tuple(breakpoints)
    for bp_lo, bp_hi, i_lo, i_hi in segments:
        if bp_lo <= concentration <= bp_hi:
            if bp_hi == bp_lo:
                result = i_lo
            else:
                result = i_lo + ((i_hi - i_lo) / (bp_hi - bp_lo)) * (
                    concentration - bp_lo
                )
            return int(round_half_up(result))
    if segments and segments[-1][3] == 500 and concentration > segments[-1][1]:
        return extrapolate_above_aqs(concentration, *segments[-1])
    return None


def extrapolate_above_aqs(
    concentration: float,
    bp_lo: float,
    bp_hi: float,
    i_lo: int,
    i_hi: int,
) -> int:
    result = i_lo + ((i_hi - i_lo) / (bp_hi - bp_lo)) * (
        concentration - bp_lo
    )
    return int(round_half_up(result))


def pm25_nowcast(values: Iterable[object]) -> float | None:
    """Calculate the 12-hour PM2.5 NowCast without filling missing positions."""
    window = list(values)[-12:]
    finite = [
        converted
        for raw in window
        if (converted := _finite_float(raw)) is not None
    ]
    recent = [_finite_float(raw) for raw in window[-3:]]
    if len(finite) < 9 or sum(value is not None for value in recent) < 2:
        return None

    c_max = Fraction(str(max(finite)))
    c_min = Fraction(str(min(finite)))
    if c_max <= 0:
        weight = Fraction(1)
    elif c_min == c_max:
        weight = Fraction(1)
    else:
        weight = max(Fraction(1, 2), c_min / c_max)

    numerator = Fraction(0)
    denominator = Fraction(0)
    # Window is oldest-to-newest; the current hour has exponent zero.
    for age, raw in enumerate(reversed(window)):
        value = _finite_float(raw)
        if value is None:
            continue
        factor = weight**age
        numerator += Fraction(str(value)) * factor
        denominator += factor

    if denominator <= 0:
        return None
    return (numerator * 10 // denominator) / 10


def trailing_mean(
    series: pd.Series,
    periods: int,
    minimum: int,
) -> pd.Series:
    finite_count = series.rolling(window=periods, min_periods=1).count()
    means = series.rolling(window=periods, min_periods=minimum).mean()
    return means.where(finite_count >= minimum)


def pm10_subindex_series(
    series: pd.Series, timestamps: pd.Series, *, revised_only: bool = False
) -> pd.Series:
    means = trailing_mean(series, 24, 18).apply(
        lambda value: truncate(float(value), 0)
        if pd.notna(value)
        else np.nan
    )
    return pd.Series([
        interpolate_subindex(
            float(value),
            PM10_BREAKPOINTS_PRE_2024
            if not revised_only and timestamp < BREAKPOINT_REVISION else PM10_BREAKPOINTS,
        ) if pd.notna(value) else np.nan
        for value, timestamp in zip(means, timestamps, strict=True)
    ], index=series.index, dtype=float)


def ozone_8h_subindex_series(series: pd.Series) -> pd.Series:
    finite_count = series.rolling(window=8, min_periods=1).count()
    means = series.rolling(window=8, min_periods=6).mean()
    means = means.where(finite_count >= 6)
    return means.apply(
        lambda ug: interpolate_subindex(
            truncate_gas_concentration(float(ug), 48.0 * 1000, 3),
            O3_8H_BREAKPOINTS,
        )
        if pd.notna(ug)
        else np.nan
    )


def ozone_1h_subindex(
    concentration_ug_m3: object, timestamp: pd.Timestamp, *, revised_only: bool = False
) -> int | None:
    concentration = _finite_float(concentration_ug_m3)
    if concentration is None:
        return None
    ppm = truncate_gas_concentration(concentration, 48.0 * 1000, 3)
    if ppm < 0.125:
        return None
    return interpolate_subindex(
        ppm,
        O3_1H_BREAKPOINTS_PRE_2024
        if not revised_only and timestamp < BREAKPOINT_REVISION else O3_1H_BREAKPOINTS,
    )


def gas_subindex_ppb(concentration_ug_m3: object, molecular_weight: float) -> float:
    concentration = _finite_float(concentration_ug_m3)
    if concentration is None:
        return float("nan")
    return concentration * 24.45 / molecular_weight


def calculate_hourly_aqi(
    frame: pd.DataFrame, *, breakpoint_policy: Literal["historical", "may_2024"] = "historical"
) -> pd.DataFrame:
    """Calculate CAMS-derived hourly US EPA AQI estimate columns."""
    if breakpoint_policy not in ("historical", "may_2024"):
        raise ValueError(f"Unknown AQI breakpoint policy: {breakpoint_policy}")
    revised_only = breakpoint_policy == "may_2024"
    result = frame.copy()

    pollutant_columns = (
        "cams_pm25_ug_m3", "cams_pm10_ug_m3", "cams_o3_ug_m3",
        "cams_so2_ug_m3", "cams_no2_ug_m3",
    )
    for column in pollutant_columns:
        if column not in result:
            result[column] = np.nan
        result[column] = result[column].map(
            lambda value: np.nan if (number := _finite_float(value)) is None else number
        )
    pm25, pm10, o3, so2, no2 = (result[column] for column in pollutant_columns)

    pm25_subindex = []
    pm10_subindex = pm10_subindex_series(pm10, result["timestamp_utc"], revised_only=revised_only)
    pm10_subindex.loc[
        result["timestamp_utc"].dt.year >= 2025
    ] = np.nan
    o3_subindex = []
    so2_subindex = []
    no2_subindex = []

    o3_finite_count = o3.rolling(window=8, min_periods=1).count()
    o3_means = o3.rolling(window=8, min_periods=6).mean().where(o3_finite_count >= 6)

    for index in range(len(result)):
        timestamp = result["timestamp_utc"].iloc[index]
        if timestamp.year >= 2025:
            pm25_subindex.append(np.nan)
            o3_subindex.append(np.nan)
            so2_subindex.append(np.nan)
            no2_subindex.append(np.nan)
            continue

        pm25_window = pm25.iloc[max(0, index - 11): index + 1].tolist()
        nowcast = pm25_nowcast(pm25_window)
        pm25_subindex.append(
            interpolate_subindex(
                nowcast,
                PM25_BREAKPOINTS_PRE_2024
                if not revised_only and timestamp < BREAKPOINT_REVISION
                else PM25_BREAKPOINTS,
            )
            if nowcast is not None
            else np.nan
        )

        # Ozone sub-index is the maximum of eligible 8-hour mean and
        # the explicitly applicable high-concentration 1-hour exception.
        candidates = []
        for o3_mean in o3_means.iloc[max(0, index - 7):index + 1].tolist():
            if pd.isna(o3_mean):
                continue
            ppm = truncate_gas_concentration(float(o3_mean), 48.0 * 1000, 3)
            eight_hour = interpolate_subindex(ppm, O3_8H_BREAKPOINTS)
            if eight_hour is not None:
                candidates.append(eight_hour)
        one_hour = ozone_1h_subindex(o3.iloc[index], timestamp, revised_only=revised_only)
        if one_hour is not None:
            candidates.append(one_hour)
        o3_subindex.append(max(candidates) if candidates else np.nan)

        so2_value = _finite_float(so2.iloc[index])
        so2_candidates = []
        if so2_value is not None:
            ppb = truncate_gas_concentration(so2_value, 64.066, 0)
            if ppb <= 304:
                one_hour = interpolate_subindex(ppb, SO2_1H_BREAKPOINTS)
                if one_hour is not None:
                    so2_candidates.append(one_hour)
        if timestamp.hour == 23 and pd.api.types.is_datetime64_any_dtype(result["timestamp_utc"]):
            timestamp = result["timestamp_utc"].iloc[index]
            block_start = timestamp.floor("D")
            block = result.loc[
                (result["timestamp_utc"] >= block_start)
                & (result["timestamp_utc"] <= timestamp),
                "cams_so2_ug_m3",
            ]
            if block.count() >= 18:
                block_ppb = truncate_gas_concentration(float(block.mean()), 64.066, 0)
                block_index = interpolate_subindex(
                    block_ppb,
                    SO2_24H_BREAKPOINTS_PRE_2024
                    if not revised_only and timestamp < BREAKPOINT_REVISION else SO2_24H_BREAKPOINTS,
                )
                if block_index is not None:
                    so2_candidates.append(block_index)
                elif block_ppb <= 304 and truncate_gas_concentration(
                    float(block.max()), 64.066, 0
                ) >= 305:
                    so2_candidates.append(200)
        so2_subindex.append(max(so2_candidates) if so2_candidates else np.nan)

        no2_value = _finite_float(no2.iloc[index])
        if no2_value is None:
            no2_subindex.append(np.nan)
        else:
            ppb = truncate_gas_concentration(no2_value, 46.0055, 0)
            no2_subindex.append(
                interpolate_subindex(
                    ppb,
                    NO2_1H_BREAKPOINTS_PRE_2024
                    if not revised_only and timestamp < BREAKPOINT_REVISION else NO2_1H_BREAKPOINTS,
                )
            )

    result["epa_pm25_subindex"] = pm25_subindex
    result["epa_pm10_subindex"] = pm10_subindex.to_numpy()
    result["epa_o3_subindex"] = o3_subindex
    result["epa_so2_subindex"] = so2_subindex
    result["epa_no2_subindex"] = no2_subindex

    subindex_columns = (
        "epa_pm25_subindex",
        "epa_pm10_subindex",
        "epa_o3_subindex",
        "epa_so2_subindex",
        "epa_no2_subindex",
    )
    subindex_names = dict(zip(subindex_columns, TIE_ORDER))

    composites = []
    driving = []
    available_counts = []
    missing_inputs = []

    for _, row in result.iterrows():
        available = [
            (subindex_names[column], row[column])
            for column in subindex_columns
            if pd.notna(row[column])
        ]
        available_counts.append(len(available))
        if not available:
            composites.append(np.nan)
            driving.append(np.nan)
        else:
            maximum = max(value for _, value in available)
            composites.append(maximum)
            driving.append(
                next(name for name, value in available if value == maximum)
            )
        missing = [
            subindex_names[column]
            for column in subindex_columns
            if pd.isna(row[column])
        ]
        missing_inputs.append(";".join(missing) if missing else "")

    result["epa_aqi_estimate_valid_input_count"] = [
        sum(
            _finite_float(row[column]) is not None
            for column in (
                "cams_pm25_ug_m3",
                "cams_pm10_ug_m3",
                "cams_o3_ug_m3",
                "cams_so2_ug_m3",
                "cams_no2_ug_m3",
            )
        )
        for _, row in result.iterrows()
    ]
    result["epa_aqi_available_subindices"] = available_counts
    result["epa_aqi_estimate"] = composites
    result["epa_aqi_estimate_driving_pollutant"] = driving
    result["epa_aqi_estimate_missing_inputs"] = missing_inputs
    return result
