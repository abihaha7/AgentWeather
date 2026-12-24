"""Project configuration settings."""

import math
import os
import re
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
PROVENANCE_DIR = PROCESSED_DATA_DIR / "open_meteo_provenance_v1"
BACKFILL_DATA_DIR = DATA_DIR / "backfill"
LOG_DIR = PROJECT_ROOT / "logs"
THRESHOLDS_FILE = PROJECT_ROOT / "config" / "thresholds.yaml"


def _read_coordinate(name: str, default: str, minimum: float, maximum: float) -> float:
    """Read and validate a geographic coordinate from the environment."""
    try:
        value = float(os.getenv(name, default))
    except ValueError as error:
        raise ValueError(f"{name} must be a number.") from error
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}.")
    return value


CITY_NAME = os.getenv("CITY_NAME", "London").strip()
COUNTRY = os.getenv("COUNTRY", "United Kingdom").strip()
if not CITY_NAME or not COUNTRY:
    raise ValueError("CITY_NAME and COUNTRY must not be empty.")

CITY_SLUG = re.sub(r"[^a-z0-9]+", "_", CITY_NAME.lower()).strip("_")
LATITUDE = _read_coordinate("LATITUDE", "51.5072", -90.0, 90.0)
LONGITUDE = _read_coordinate("LONGITUDE", "-0.1276", -180.0, 180.0)
DISPLAY_TIMEZONE = "Europe/London"
API_TIMEZONE = "UTC"

WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"
HISTORICAL_WEATHER_API_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_QUALITY_API_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
FORECAST_DAYS = 2
REQUEST_TIMEOUT_SECONDS = 30
ERA5_VALIDATION_VARIABLES = (
    "temperature_2m",
    "precipitation",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
)

WEATHER_VARIABLES = (
    "temperature_2m",
    "precipitation",
    "precipitation_probability",
    "relative_humidity_2m",
    "uv_index",
    "wind_speed_10m",
    "wind_direction_10m",
)
AIR_QUALITY_VARIABLES = (
    "european_aqi",
    "us_aqi",
    "pm2_5",
    "pm10",
    "nitrogen_dioxide",
    "ozone",
    "sulphur_dioxide",
    "carbon_monoxide",
    "carbon_dioxide",
    "ammonia",
    "methane",
    "dust",
)

SNAPSHOT_FILE = PROCESSED_DATA_DIR / f"{CITY_SLUG}_hourly_snapshots.csv"
LATEST_FILE = PROCESSED_DATA_DIR / f"latest_{CITY_SLUG}_snapshot.csv"
LOG_FILE = LOG_DIR / "ingestion.log"
