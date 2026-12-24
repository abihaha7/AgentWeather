"""HTTP client for the Open-Meteo weather and air-quality APIs."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import requests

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


@dataclass(frozen=True)
class ResponsePage:
    request_id: str
    request_started_at_utc: datetime
    response_received_at_utc: datetime
    payload: dict[str, object]

    def __post_init__(self) -> None:
        for timestamp in (self.request_started_at_utc, self.response_received_at_utc):
            if (
                not isinstance(timestamp, datetime)
                or timestamp.tzinfo is None
                or timestamp.utcoffset() != timedelta(0)
            ):
                raise ValueError("Request and response timestamps must be timezone-aware UTC")
        if self.response_received_at_utc < self.request_started_at_utc:
            raise ValueError("Response receipt precedes request start")


class ResponsePageError(ValueError):
    """A failed request or response with the timestamps that are actually known."""

    def __init__(
        self, message: str, request_id: str, started: datetime,
        received: datetime | None, payload: dict[str, object] | None = None,
    ) -> None:
        super().__init__(message)
        self.request_id = request_id
        self.request_started_at_utc = started
        self.response_received_at_utc = received
        self.payload = payload


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def fetch_response_page(
    session: requests.Session, url: str, params: dict[str, object], *,
    weather_window: bool = False,
) -> ResponsePage:
    request_id = uuid4().hex
    started = utc_now()
    if weather_window:
        params = {**params, **weather_forecast_window(started)}
    try:
        response = session.get(
            url, params=params, timeout=REQUEST_TIMEOUT_SECONDS, allow_redirects=False
        )
    except requests.RequestException as exc:
        raise ResponsePageError(str(exc), request_id, started, None) from exc
    received = utc_now()
    if received < started:
        raise ResponsePageError("Response receipt precedes request start", request_id, started, received)
    try:
        response.raise_for_status()
        if 300 <= response.status_code < 400:
            raise ValueError(f"Unexpected redirect from {url}")
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ResponsePageError(str(exc), request_id, started, received) from exc
    if not isinstance(payload, Mapping):
        raise ResponsePageError(f"Open-Meteo returned a non-object response from {url}.", request_id, started, received)
    if payload.get("error") is True:
        raise ResponsePageError(
            f"Open-Meteo rejected the request: {payload.get('reason', 'unspecified API error')}",
            request_id, started, received, dict(payload),
        )
    return ResponsePage(request_id, started, received, dict(payload))


def create_session() -> requests.Session:
    """Create a session without hidden retry or redirect requests."""
    return requests.Session()


def weather_forecast_window(request_started_at_utc: datetime) -> dict[str, object]:
    if (
        not isinstance(request_started_at_utc, datetime)
        or request_started_at_utc.tzinfo is None
        or request_started_at_utc.utcoffset() != timedelta(0)
    ):
        raise ValueError("Request start must be timezone-aware UTC")
    first = request_started_at_utc.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    last = first + timedelta(hours=23)
    return {
        "start_hour": first.strftime("%Y-%m-%dT%H:%M"),
        "end_hour": last.strftime("%Y-%m-%dT%H:%M"),
    }


def _fetch_hourly(
    url: str,
    variables: tuple[str, ...],
    session: requests.Session | None,
) -> ResponsePage:
    request_session = session if session is not None else create_session()
    params: dict[str, object] = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "hourly": ",".join(variables),
        "timezone": API_TIMEZONE,
    }
    if url == WEATHER_API_URL:
        params.update(
            {
                "temperature_unit": "celsius",
                "precipitation_unit": "mm",
                "wind_speed_unit": "kmh",
            }
        )
    else:
        params["forecast_days"] = FORECAST_DAYS

    return fetch_response_page(request_session, url, params, weather_window=url == WEATHER_API_URL)


def fetch_weather_data(
    session: requests.Session | None = None, *, forecast_origin_utc: datetime | None = None
) -> ResponsePage:
    """Fetch weather relative to request start, not the optional forecast origin."""
    if forecast_origin_utc is not None and (
        not isinstance(forecast_origin_utc, datetime)
        or forecast_origin_utc.tzinfo is None
        or forecast_origin_utc.utcoffset() != timedelta(0)
        or forecast_origin_utc.minute or forecast_origin_utc.second or forecast_origin_utc.microsecond
    ):
        raise ValueError("Forecast origin must be a timezone-aware UTC hour")
    return _fetch_hourly(WEATHER_API_URL, WEATHER_VARIABLES, session)


def fetch_air_quality_data(
    session: requests.Session | None = None,
) -> ResponsePage:
    """Fetch the configured hourly European AQI and pollutant forecast."""
    return _fetch_hourly(AIR_QUALITY_API_URL, AIR_QUALITY_VARIABLES, session)
