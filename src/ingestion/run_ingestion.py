"""Orchestration and persistence for hourly Open-Meteo snapshots."""

import json
import logging
from datetime import datetime, timezone
from collections.abc import Mapping
from uuid import uuid4

import pandas as pd
import requests

from config import settings
from src.ingestion.client import (
    ResponsePage,
    ResponsePageError,
    create_session,
    fetch_air_quality_data,
    fetch_weather_data,
    utc_now,
    weather_forecast_window,
)
from src.ingestion.normalize import (
    UNIT_SPECS,
    convert_hourly_response,
    merge_weather_and_air_quality,
)
from src.ingestion.provenance import _utc_timestamp


LOGGER = logging.getLogger("agentweather.ingestion")
WEATHER_SOURCE = "Open-Meteo Weather Forecast API"
AIR_QUALITY_SOURCE = "Open-Meteo Air Quality API"


class IngestionError(RuntimeError):
    """Raised when an ingestion run cannot produce any usable source data."""


def _configure_logging() -> None:
    settings.LOG_DIR.mkdir(parents=True, exist_ok=True)
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False

    if not any(
        isinstance(handler, logging.FileHandler)
        and getattr(handler, "baseFilename", None)
        == str(settings.LOG_FILE.resolve())
        for handler in LOGGER.handlers
    ):
        file_handler = logging.FileHandler(
            settings.LOG_FILE,
            encoding="utf-8",
        )
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        )
        LOGGER.addHandler(file_handler)

    if not any(
        isinstance(handler, logging.StreamHandler)
        and not isinstance(handler, logging.FileHandler)
        for handler in LOGGER.handlers
    ):
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
        LOGGER.addHandler(stream_handler)


def _records_for_page(
    product: str, page: ResponsePage, frame: pd.DataFrame,
    variables: tuple[str, ...], origin: str | None,
) -> tuple[list[dict[str, object]], datetime]:
    if page.payload.get("utc_offset_seconds") != 0:
        raise ValueError(f"{product} response does not confirm UTC offset zero")
    units = page.payload.get("hourly_units")
    if not isinstance(units, Mapping):
        raise ValueError(f"{product} response lacks hourly unit metadata")
    if units.get("time") != "iso8601":
        raise ValueError(f"{product} response does not confirm ISO 8601 time format")
    for variable in variables:
        raw_unit = units.get(variable)
        if not isinstance(raw_unit, str) or raw_unit != UNIT_SPECS[variable]:
            LOGGER.warning("%s variable %s has missing or unexpected unit %r", product, variable, raw_unit)
    records: list[dict[str, object]] = []
    for _, row in frame.iterrows():
        valid_time = row["valid_time_utc"]
        for variable in variables:
            raw_unit = units.get(variable)
            unit_valid = isinstance(raw_unit, str) and raw_unit == UNIT_SPECS[variable]
            value = row[variable]
            quality = "missing" if pd.isna(value) else "valid" if unit_valid else "invalid_unit"
            precipitation = product == "weather" and variable == "precipitation"
            interval_start = valid_time - pd.Timedelta(hours=1) if precipitation else None
            records.append({
                "source": "Open-Meteo", "product": product,
                "request_id": page.request_id, "page_id": page.request_id,
                "request_started_at_utc": page.request_started_at_utc.isoformat(),
                "response_received_at_utc": page.response_received_at_utc.isoformat(),
                "forecast_origin_utc": origin, "valid_time_utc": valid_time.isoformat(),
                "source_run_id": None, "source_vintage_utc": None,
                "publication_time_utc": None, "available_at_utc": None,
                "statistic_type": (
                    "hourly_accumulation" if precipitation else None
                ),
                "variable": variable,
                "value": None if pd.isna(value) else float(value),
                "unit": "index" if variable == "uv_index" and raw_unit == "" else raw_unit,
                "provider_unit": raw_unit, "quality_status": quality,
                "unit_status": "valid" if unit_valid else "invalid",
                "interval_start_utc": interval_start.isoformat() if interval_start is not None else None,
                "interval_end_utc": valid_time.isoformat() if precipitation else None, "data_kind": "forecast",
            })
    validated = _utc_timestamp(utc_now(), "validation completion").to_pydatetime()
    if validated < page.response_received_at_utc:
        raise ValueError("Validation completion precedes response receipt")
    for record in records:
        record["validation_completed_at_utc"] = validated.isoformat()
    return records, validated


def _write_provenance(run_id: str, record: dict[str, object]) -> None:
    serialized = json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False)
    settings.PROVENANCE_DIR.mkdir(parents=True, exist_ok=True)
    path = settings.PROVENANCE_DIR / f"{settings.CITY_SLUG}_provenance_v1_{run_id}.json"
    with path.open("x", encoding="utf-8") as output:
        output.write(serialized + "\n")
    LOGGER.info("Versioned provenance saved to %s", path)


def _response_fields(payload: dict[str, object] | None) -> dict[str, object]:
    try:
        json.dumps(payload, allow_nan=False)
    except ValueError:
        return {
            "response": None,
            "response_nonstandard_json": json.dumps(payload, ensure_ascii=False, allow_nan=True),
        }
    return {"response": payload, "response_nonstandard_json": None}


def _missing_source_frame(
    timestamps: pd.Series,
    variables: tuple[str, ...],
) -> pd.DataFrame:
    frame = pd.DataFrame({"valid_time_utc": timestamps})
    for variable in variables:
        frame[variable] = float("nan")
    return frame


def run_ingestion(forecast_origin_utc: datetime | None = None) -> pd.DataFrame:
    """Fetch forecasts and write a separate immutable provenance record."""
    origin_timestamp = (
        _utc_timestamp(forecast_origin_utc, "forecast origin")
        if forecast_origin_utc is not None else None
    )
    if origin_timestamp is not None and origin_timestamp != origin_timestamp.floor("h"):
        raise ValueError("Forecast origin must be a timezone-aware UTC hour")
    origin_time = origin_timestamp.to_pydatetime() if origin_timestamp is not None else None
    origin = origin_time.isoformat() if origin_time is not None else None
    _configure_logging()
    run_id = uuid4().hex
    ingested_at_utc = datetime.now(timezone.utc).isoformat()
    LOGGER.info("Starting AgentWeather ingestion.")
    LOGGER.info("Location: %s, %s", settings.CITY_NAME, settings.COUNTRY)

    pages: dict[str, ResponsePage] = {}
    frames: dict[str, pd.DataFrame] = {}
    records: list[dict[str, object]] = []
    validated_times: dict[str, datetime] = {}
    errors: dict[str, str] = {}
    failed_pages: dict[str, ResponsePageError] = {}
    try:
        with create_session() as session:
            for source, fetch, variables in (
                ("weather", fetch_weather_data, settings.WEATHER_VARIABLES),
                ("air_quality", fetch_air_quality_data, settings.AIR_QUALITY_VARIABLES),
            ):
                try:
                    if source == "weather" and origin_time is not None:
                        page = fetch(session, forecast_origin_utc=origin_time)
                    else:
                        page = fetch(session)
                except (requests.RequestException, ValueError) as error:
                    errors[source] = str(error)
                    if isinstance(error, ResponsePageError):
                        failed_pages[source] = error
                    LOGGER.error("Failed to fetch %s data: %s", source, error)
                    continue
                pages[source] = page
                try:
                    frame = convert_hourly_response(page.payload, variables, source)
                    if source == "weather":
                        reference = pd.Timestamp(page.request_started_at_utc).floor("h")
                        required = pd.date_range(reference + pd.Timedelta(hours=1), periods=24, freq="h")
                        missing = required.difference(pd.DatetimeIndex(frame["valid_time_utc"]))
                        if not missing.empty:
                            raise ValueError(
                                "weather response is missing required forecast hours: "
                                + ", ".join(timestamp.isoformat() for timestamp in missing)
                            )
                    page_records, validated = _records_for_page(source, page, frame, variables, origin)
                    for variable in variables:
                        if any(r["variable"] == variable and r["unit_status"] == "invalid" for r in page_records):
                            frame[variable] = float("nan")
                except ValueError as error:
                    errors[source] = str(error)
                    raise
                frames[source] = frame
                records.extend(page_records)
                validated_times[source] = validated
        if not frames:
            LOGGER.error("Ingestion failed: both source requests failed.")
            raise IngestionError("Both weather and air-quality requests failed.")
        if "weather" in frames:
            weather_data = frames["weather"]
        else:
            LOGGER.warning("Weather source unavailable; weather values will be missing.")
            weather_data = _missing_source_frame(
                frames["air_quality"]["valid_time_utc"], settings.WEATHER_VARIABLES,
            )
        if "air_quality" in frames:
            air_quality_data = frames["air_quality"]
        else:
            LOGGER.warning("Air-quality source unavailable; air-quality values will be missing.")
            air_quality_data = _missing_source_frame(
                weather_data["valid_time_utc"], settings.AIR_QUALITY_VARIABLES,
            )
        dataframe = merge_weather_and_air_quality(weather_data, air_quality_data)
        dataframe["run_id"] = run_id
        dataframe["ingested_at_utc"] = ingested_at_utc
        dataframe["city"] = settings.CITY_NAME
        dataframe["country"] = settings.COUNTRY
        dataframe["latitude"] = settings.LATITUDE
        dataframe["longitude"] = settings.LONGITUDE
        dataframe["weather_source"] = WEATHER_SOURCE
        dataframe["weather_data_kind"] = "forecast"
        dataframe["air_quality_source"] = AIR_QUALITY_SOURCE
        dataframe["air_quality_data_kind"] = "forecast"

        missing_values = dataframe.isna().sum()
        LOGGER.info("Total rows collected: %d", len(dataframe))
        LOGGER.info("Missing values by column:\n%s", missing_values.to_string())
    except (OSError, ValueError):
        LOGGER.exception("Ingestion data validation or storage failed.")
        raise
    finally:
        weather_page = pages.get("weather") or failed_pages.get("weather")
        weather_request_window = (
            weather_forecast_window(weather_page.request_started_at_utc)
            if weather_page is not None else None
        )
        _write_provenance(run_id, {
            "schema_version": 1, "run_id": run_id,
            "run_started_at_utc": ingested_at_utc, "forecast_origin_utc": origin,
            "source_selection": "open_meteo_only_no_cross_provider_blending",
            "location": {"city": settings.CITY_NAME, "country": settings.COUNTRY,
                         "latitude": settings.LATITUDE, "longitude": settings.LONGITUDE},
            "sources": {
                source: {
                    **_response_fields(pages[source].payload if source in pages else failed_pages[source].payload if source in failed_pages else None),
                    "request_id": pages[source].request_id if source in pages else failed_pages[source].request_id if source in failed_pages else None,
                    "request_started_at_utc": pages[source].request_started_at_utc.isoformat() if source in pages else failed_pages[source].request_started_at_utc.isoformat() if source in failed_pages else None,
                    "response_received_at_utc": pages[source].response_received_at_utc.isoformat() if source in pages else failed_pages[source].response_received_at_utc.isoformat() if source in failed_pages and failed_pages[source].response_received_at_utc is not None else None,
                    "validation_completed_at_utc": validated_times[source].isoformat() if source in validated_times else None,
                    "source_run_id": None,
                    "publication_time_utc": None,
                    "status": "validated" if source in frames else "failed" if source in errors else "not_attempted",
                    "coverage": {
                        variable: {
                            quality: sum(1 for record in records if record["product"] == source and record["variable"] == variable and record["quality_status"] == quality)
                            for quality in ("valid", "missing", "invalid_unit")
                        }
                        for variable in (settings.WEATHER_VARIABLES if source == "weather" else settings.AIR_QUALITY_VARIABLES)
                    },
                    "endpoint": settings.WEATHER_API_URL if source == "weather" else settings.AIR_QUALITY_API_URL,
                    "requested_variables": list(settings.WEATHER_VARIABLES if source == "weather" else settings.AIR_QUALITY_VARIABLES),
                    "error": errors.get(source),
                }
                for source in ("weather", "air_quality")
            },
            "request": {"timezone": settings.API_TIMEZONE, "forecast_days": settings.FORECAST_DAYS,
                        "weather_window": weather_request_window,
                        "timeout_seconds": settings.REQUEST_TIMEOUT_SECONDS,
                        "weather_units": {"temperature": "celsius", "precipitation": "mm", "wind_speed": "kmh"}},
            "records": records,
        })

    LOGGER.info("AgentWeather ingestion completed successfully.")
    return dataframe
