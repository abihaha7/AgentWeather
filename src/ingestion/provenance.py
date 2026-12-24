"""Fail-closed as-of eligibility for future operational inputs."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta

import pandas as pd

from config.settings import AIR_QUALITY_VARIABLES, WEATHER_VARIABLES
from src.ingestion.normalize import (
    NORMALIZED_UNITS,
    PRECEDING_HOUR,
    UNIT_SPECS,
    validate_physical_value,
)


# No operational source/variable has been approved for model features yet.
# Future entries map (source, product, variable) to (unit, interval semantics, kind).
APPROVED_OPERATIONAL_INPUTS: dict[tuple[str, str, str], tuple[str, str, str]] = {}

# Target/source pairs require independent approval; none is approved yet.
APPROVED_OPERATIONAL_BASELINES: dict[tuple[str, str, str, str, str], str] = {}


def _utc_timestamp(value: object, field: str) -> pd.Timestamp:
    if not isinstance(value, (str, datetime)):
        raise ValueError(f"{field} must be a known timezone-aware timestamp")
    try:
        timestamp = pd.Timestamp(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"Invalid {field}") from exc
    if pd.isna(timestamp) or timestamp.tzinfo is None or timestamp.utcoffset() != timedelta(0):
        raise ValueError(f"{field} must be a known UTC-aware timestamp")
    return timestamp.tz_convert("UTC")


def require_eligible_record(
    record: Mapping[str, object], origin: datetime, expected_valid_time: datetime
) -> None:
    """Reject records not approved and actually available at the given origin."""
    key = (record.get("source"), record.get("product"), record.get("variable"))
    if not all(isinstance(part, str) for part in key):
        raise ValueError("Source, product and variable must be approved")
    approval = APPROVED_OPERATIONAL_INPUTS.get((str(key[0]), str(key[1]), str(key[2])))
    if approval is None:
        raise ValueError("Source and variable are not approved")
    unit, semantics, approved_kind = approval
    variable = str(key[2])
    if (
        variable not in NORMALIZED_UNITS
        or unit != NORMALIZED_UNITS[variable]
        or record.get("unit") != unit
        or record.get("quality_status") != "valid"
    ):
        raise ValueError("Unit or quality is not approved")
    if key[0] == "Open-Meteo":
        source_variables = {
            "weather": WEATHER_VARIABLES,
            "air_quality": AIR_QUALITY_VARIABLES,
        }
        if (
            variable not in source_variables.get(str(key[1]), ())
            or record.get("provider_unit") != UNIT_SPECS[variable]
            or record.get("unit_status") != "valid"
            or semantics != (
                "preceding_hour"
                if key[1] == "weather" and variable in PRECEDING_HOUR
                else "instant"
            )
        ):
            raise ValueError("Open-Meteo product, unit or interval semantics is invalid")
    validate_physical_value(variable, record.get("value"))

    start = _utc_timestamp(record.get("request_started_at_utc"), "request start")
    published = _utc_timestamp(record.get("publication_time_utc"), "publication time")
    received = _utc_timestamp(record.get("response_received_at_utc"), "response receipt")
    validated = _utc_timestamp(record.get("validation_completed_at_utc"), "validation completion")
    available = _utc_timestamp(record.get("available_at_utc"), "accessibility time")
    origin_time = _utc_timestamp(origin, "forecast origin")
    valid_time = _utc_timestamp(record.get("valid_time_utc"), "valid time")
    expected = _utc_timestamp(expected_valid_time, "expected valid time")
    interval_start = _utc_timestamp(record.get("interval_start_utc"), "interval start")
    interval_end = _utc_timestamp(record.get("interval_end_utc"), "interval end")
    if not start <= received <= validated <= available <= origin_time or published > received:
        raise ValueError("Publication, receipt, validation or accessibility is not available at forecast origin")
    vintage = record.get("source_vintage_utc")
    if vintage is not None and _utc_timestamp(vintage, "source vintage") > published:
        raise ValueError("Source vintage is later than publication")
    if valid_time != expected or valid_time != valid_time.floor("h"):
        raise ValueError("Valid time does not match the requested feature time")
    if semantics == "instant":
        valid_interval = interval_start == valid_time == interval_end
    elif semantics == "preceding_hour":
        valid_interval = interval_end == valid_time and interval_start == valid_time - pd.Timedelta(hours=1)
    else:
        raise ValueError("Unknown approved interval semantics")
    if not valid_interval:
        raise ValueError("Invalid interval semantics")
    statistic = record.get("statistic_type")
    if not (
        (semantics == "instant" and statistic == "instantaneous")
        or (
            semantics == "preceding_hour"
            and statistic in ("hourly_accumulation", "hourly_mean")
        )
    ):
        raise ValueError("Statistic type is unknown or inconsistent")
    kind = record.get("data_kind")
    if kind not in ("observation", "forecast") or kind != approved_kind:
        raise ValueError("Data kind is not approved")
    if interval_end > origin_time:
        raise ValueError(f"{kind.capitalize()} interval extends beyond forecast origin")
    if kind == "observation" and published < interval_end:
        raise ValueError("Observation was published before its interval completed")


def require_eligible_baseline_record(
    record: Mapping[str, object],
    origin: datetime,
    expected_valid_time: datetime,
    *,
    source_dataset: str,
    source_column: str,
) -> None:
    """Require a separately approved, completed observation available by origin."""
    key = (
        source_dataset, source_column, record.get("source"),
        record.get("product"), record.get("variable"),
    )
    approved_statistic = APPROVED_OPERATIONAL_BASELINES.get(key)
    if approved_statistic is None:
        raise ValueError("Baseline source is not approved for this target")
    require_eligible_record(record, origin, expected_valid_time)
    if record.get("data_kind") != "observation":
        raise ValueError("Baseline must be an observation")
    statistic = record.get("statistic_type")
    if statistic != approved_statistic:
        raise ValueError("Baseline statistic type is unknown or inconsistent")
