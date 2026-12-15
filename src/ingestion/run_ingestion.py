"""Orchestration and persistence for hourly Open-Meteo snapshots."""

import json
import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import pandas as pd
import requests

from config import settings
from src.ingestion.client import (
    create_session,
    fetch_air_quality_data,
    fetch_weather_data,
)
from src.ingestion.normalize import (
    convert_hourly_response,
    merge_weather_and_air_quality,
)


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


def _write_raw_snapshot(
    run_id: str,
    ingested_at_utc: str,
    weather_payload: dict[str, object] | None,
    air_quality_payload: dict[str, object] | None,
    errors: dict[str, str],
) -> None:
    settings.RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    raw_path = settings.RAW_DATA_DIR / f"{settings.CITY_SLUG}_raw_{run_id}.json"
    raw_record: dict[str, Any] = {
        "run_id": run_id,
        "ingested_at_utc": ingested_at_utc,
        "location": {
            "city": settings.CITY_NAME,
            "country": settings.COUNTRY,
            "latitude": settings.LATITUDE,
            "longitude": settings.LONGITUDE,
        },
        "sources": {
            "weather": {
                "name": WEATHER_SOURCE,
                "endpoint": settings.WEATHER_API_URL,
                "data_kind": "forecast",
                "requested_variables": list(settings.WEATHER_VARIABLES),
                "request_parameters": {
                    "temperature_unit": "celsius",
                    "precipitation_unit": "mm",
                    "wind_speed_unit": "kmh",
                },
                "response": weather_payload,
                "error": errors.get("weather"),
            },
            "air_quality": {
                "name": AIR_QUALITY_SOURCE,
                "endpoint": settings.AIR_QUALITY_API_URL,
                "data_kind": "forecast",
                "requested_variables": list(settings.AIR_QUALITY_VARIABLES),
                "response": air_quality_payload,
                "error": errors.get("air_quality"),
            },
        },
        "request": {
            "timezone": settings.API_TIMEZONE,
            "forecast_days": settings.FORECAST_DAYS,
            "timeout_seconds": settings.REQUEST_TIMEOUT_SECONDS,
        },
    }
    with raw_path.open("w", encoding="utf-8") as raw_file:
        json.dump(raw_record, raw_file, ensure_ascii=False, indent=2)
        raw_file.write("\n")
    LOGGER.info("Raw API responses saved to %s", raw_path)


def _missing_source_frame(
    timestamps: pd.Series,
    variables: tuple[str, ...],
) -> pd.DataFrame:
    frame = pd.DataFrame({"valid_time_utc": timestamps})
    for variable in variables:
        frame[variable] = float("nan")
    return frame


def _save_processed_snapshot(dataframe: pd.DataFrame) -> None:
    settings.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    snapshot_path = settings.SNAPSHOT_FILE
    if snapshot_path.exists():
        existing_columns = list(pd.read_csv(snapshot_path, nrows=0).columns)
        if existing_columns != list(dataframe.columns):
            raise ValueError(
                f"Existing snapshot file {snapshot_path} has a different schema; "
                "no rows were appended."
            )
        dataframe.to_csv(
            snapshot_path,
            mode="a",
            header=False,
            index=False,
            encoding="utf-8",
        )
    else:
        dataframe.to_csv(snapshot_path, index=False, encoding="utf-8")

    dataframe.to_csv(
        settings.LATEST_FILE,
        index=False,
        encoding="utf-8",
    )
    LOGGER.info("Processed snapshot saved to %s", snapshot_path)
    LOGGER.info("Latest snapshot saved to %s", settings.LATEST_FILE)


def run_ingestion() -> pd.DataFrame:
    """Fetch both sources, preserve responses, and persist the merged snapshot.

    A single source failure is logged and represented as missing values while
    the other source remains usable. If both sources fail, the raw failure
    record is saved and an IngestionError is raised.
    """
    _configure_logging()
    run_id = uuid4().hex
    ingested_at_utc = datetime.now(timezone.utc).isoformat()
    LOGGER.info("Starting AgentWeather ingestion.")
    LOGGER.info("Location: %s, %s", settings.CITY_NAME, settings.COUNTRY)

    payloads: dict[str, dict[str, object] | None] = {
        "weather": None,
        "air_quality": None,
    }
    errors: dict[str, str] = {}

    with create_session() as session:
        for source_name, fetch in (
            ("weather", fetch_weather_data),
            ("air_quality", fetch_air_quality_data),
        ):
            try:
                LOGGER.info("Fetching %s data.", source_name.replace("_", "-"))
                payloads[source_name] = fetch(session)
                LOGGER.info(
                    "%s data fetched successfully.",
                    source_name.replace("_", "-").capitalize(),
                )
            except (requests.RequestException, ValueError) as error:
                errors[source_name] = str(error)
                LOGGER.error("Failed to fetch %s data: %s", source_name, error)

    weather_payload = payloads["weather"]
    air_quality_payload = payloads["air_quality"]
    try:
        _write_raw_snapshot(
            run_id,
            ingested_at_utc,
            weather_payload,
            air_quality_payload,
            errors,
        )
    except OSError:
        LOGGER.exception("Could not save raw API responses.")
        raise

    if weather_payload is None and air_quality_payload is None:
        LOGGER.error("Ingestion failed: both source requests failed.")
        raise IngestionError(
            "Both weather and air-quality requests failed. "
            f"See {settings.LOG_FILE} and the raw failure record for details."
        )

    try:
        if weather_payload is not None:
            weather_data = convert_hourly_response(
                weather_payload,
                settings.WEATHER_VARIABLES,
                "Weather API",
            )
        else:
            LOGGER.warning("Weather source unavailable; weather values will be missing.")
            if air_quality_payload is None:
                raise IngestionError("No source data is available.")
            reference = convert_hourly_response(
                air_quality_payload,
                settings.AIR_QUALITY_VARIABLES,
                "Air-quality API",
            )
            weather_data = _missing_source_frame(
                reference["valid_time_utc"],
                settings.WEATHER_VARIABLES,
            )

        if air_quality_payload is not None:
            air_quality_data = convert_hourly_response(
                air_quality_payload,
                settings.AIR_QUALITY_VARIABLES,
                "Air-quality API",
            )
        else:
            LOGGER.warning(
                "Air-quality source unavailable; air-quality values will be missing."
            )
            air_quality_data = _missing_source_frame(
                weather_data["valid_time_utc"],
                settings.AIR_QUALITY_VARIABLES,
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
        _save_processed_snapshot(dataframe)
    except (OSError, ValueError):
        LOGGER.exception("Ingestion data validation or storage failed.")
        raise

    LOGGER.info("AgentWeather ingestion completed successfully.")
    return dataframe
