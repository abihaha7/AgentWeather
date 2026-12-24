"""Versioned, strict five-pollutant historical AQI candidate."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.features.calendar_pipeline import prepare_calendar_pipeline
from src.features.epa_aqi import calculate_hourly_aqi


AQI_METHOD_VERSION = "cams-five-pollutant-us-aqi-may2024-v1"
POLLUTANTS = {
    "PM2.5": ("cams_pm25_ug_m3", "epa_pm25_subindex"),
    "PM10": ("cams_pm10_ug_m3", "epa_pm10_subindex"),
    "O3": ("cams_o3_ug_m3", "epa_o3_subindex"),
    "SO2": ("cams_so2_ug_m3", "epa_so2_subindex"),
    "NO2": ("cams_no2_ug_m3", "epa_no2_subindex"),
}
AQI_TARGETS = tuple(f"target_aqi_estimate_t{lead:02d}" for lead in range(1, 25))


def validate_aqi_timeline(frame: pd.DataFrame) -> pd.DatetimeIndex:
    if frame.empty or not frame.columns.is_unique or "timestamp_utc" not in frame:
        raise ValueError("AQI input must have unique columns and nonempty timestamps")
    try:
        last = pd.Timestamp(frame["timestamp_utc"].iloc[-1])
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Invalid final AQI timestamp") from exc
    prepare_calendar_pipeline(
        frame[["timestamp_utc"]], origin_utc=last, data_kind="observation",
        timestamp_column="timestamp_utc", metric="aqi", features=("hour",),
    )
    times = pd.DatetimeIndex([pd.Timestamp(value).tz_convert("UTC") for value in frame["timestamp_utc"]])
    if times.has_duplicates or not times.equals(pd.date_range(times[0], periods=len(times), freq="h")):
        raise ValueError("AQI timestamps must be unique, ordered and continuous hourly")
    if times[0] < pd.Timestamp("2023-01-01", tz="UTC") or times[-1] >= pd.Timestamp("2025-01-01", tz="UTC"):
        raise ValueError("AQI timestamps must be within 2023 and 2024")
    return times


def pollutant_quality(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    cleaned = pd.DataFrame(index=frame.index)
    invalid = pd.DataFrame(index=frame.index)
    for column, _ in POLLUTANTS.values():
        if column not in frame:
            raise ValueError(f"Missing CAMS input column: {column}")
        source = frame[column]
        numeric = pd.to_numeric(source, errors="coerce").astype(float)
        boolean = source.map(lambda value: isinstance(value, (bool, np.bool_)))
        invalid[column] = source.notna() & (boolean | ~np.isfinite(numeric) | (numeric < 0))
        cleaned[column] = numeric.mask(invalid[column])
    return cleaned, invalid


def build_aqi_candidate(frame: pd.DataFrame) -> pd.DataFrame:
    """Derive research labels without changing the source frame or filling gaps."""
    data = frame.reset_index(drop=True)
    times = validate_aqi_timeline(data)
    cleaned, invalid = pollutant_quality(data)
    calculation = cleaned.copy()
    calculation.insert(0, "timestamp_utc", times)
    calculated = calculate_hourly_aqi(calculation, breakpoint_policy="may_2024")

    source_columns = [column for column, _ in POLLUTANTS.values()]
    subindices = [column for _, column in POLLUTANTS.values()]
    eligible = cleaned.notna().all(axis=1) & calculated[subindices].notna().all(axis=1)
    calculated["epa_aqi_estimate"] = calculated["epa_aqi_estimate"].where(eligible)
    calculated["epa_aqi_estimate_driving_pollutant"] = (
        calculated["epa_aqi_estimate_driving_pollutant"].where(eligible)
    )
    calculated["epa_aqi_estimate_missing_inputs"] = [
        ";".join(
            name for name, (source, subindex) in POLLUTANTS.items()
            if pd.isna(cleaned.at[index, source]) or pd.isna(calculated.at[index, subindex])
        )
        for index in data.index
    ]
    calculated["epa_aqi_estimate_invalid_inputs"] = [
        ";".join(name for name, (source, _) in POLLUTANTS.items() if invalid.at[index, source])
        for index in data.index
    ]
    calculated["epa_aqi_strict_eligible"] = eligible
    output = data[["timestamp_utc", *source_columns]].copy()
    output["timestamp_utc"] = times
    for column in calculated.columns:
        if column != "timestamp_utc" and column not in source_columns:
            output[column] = calculated[column]
    targets = {
        column: output["epa_aqi_estimate"].shift(-lead)
        for lead, column in enumerate(AQI_TARGETS, 1)
    }
    return pd.concat([output, pd.DataFrame(targets, index=output.index)], axis=1)
