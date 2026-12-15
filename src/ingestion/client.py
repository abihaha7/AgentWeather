"""HTTP client for the Open-Meteo weather and air-quality APIs."""

from collections.abc import Mapping

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config.settings import (
    AIR_QUALITY_API_URL,
    AIR_QUALITY_VARIABLES,
    API_TIMEZONE,
    FORECAST_DAYS,
    LATITUDE,
    LONGITUDE,
    REQUEST_TIMEOUT_SECONDS,
    WEATHER_API_URL,
    WEATHER_VARIABLES,
)


def create_session() -> requests.Session:
    """Create an HTTP session with bounded retries for transient GET failures."""
    retry_strategy = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def _fetch_hourly(
    url: str,
    variables: tuple[str, ...],
    session: requests.Session | None,
) -> dict[str, object]:
    request_session = session if session is not None else create_session()
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "hourly": ",".join(variables),
        "timezone": API_TIMEZONE,
        "forecast_days": FORECAST_DAYS,
    }
    if url == WEATHER_API_URL:
        params.update(
            {
                "temperature_unit": "celsius",
                "precipitation_unit": "mm",
                "wind_speed_unit": "kmh",
            }
        )

    response = request_session.get(
        url,
        params=params,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, Mapping):
        raise ValueError(f"Open-Meteo returned a non-object response from {url}.")
    if payload.get("error") is True:
        reason = payload.get("reason", "unspecified API error")
        raise ValueError(f"Open-Meteo rejected the request: {reason}")
    return dict(payload)


def fetch_weather_data(session: requests.Session | None = None) -> dict[str, object]:
    """Fetch the configured hourly weather forecast."""
    return _fetch_hourly(WEATHER_API_URL, WEATHER_VARIABLES, session)


def fetch_air_quality_data(
    session: requests.Session | None = None,
) -> dict[str, object]:
    """Fetch the configured hourly European AQI and pollutant forecast."""
    return _fetch_hourly(AIR_QUALITY_API_URL, AIR_QUALITY_VARIABLES, session)
