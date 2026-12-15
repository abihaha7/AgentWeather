"""Check availability and hourly coverage for proposed historical sources."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import settings  # noqa: E402


START_DATE = "2023-01-01"
END_DATE = "2023-01-02"
TIMEZONE = "UTC"
TIMEOUT_SECONDS = 20
LOGGER = logging.getLogger("agentweather.source_availability")

SOURCES: tuple[dict[str, Any], ...] = (
    {
        "name": "ERA5 Historical Weather",
        "endpoint": "https://archive-api.open-meteo.com/v1/archive",
        "variables": (
            "temperature_2m",
            "precipitation",
            "relative_humidity_2m",
            "wind_speed_10m",
            "wind_direction_10m",
        ),
        "params": {
            "start_date": START_DATE,
            "end_date": END_DATE,
            "hourly": (
                "temperature_2m,precipitation,relative_humidity_2m,"
                "wind_speed_10m,wind_direction_10m"
            ),
            "models": "era5",
            "temperature_unit": "celsius",
            "wind_speed_unit": "kmh",
            "precipitation_unit": "mm",
            "timezone": TIMEZONE,
        },
        "expected_units": {
            "temperature_2m": "°C",
            "precipitation": "mm",
            "relative_humidity_2m": "%",
            "wind_speed_10m": "km/h",
            "wind_direction_10m": "°",
        },
    },
    {
        "name": "Historical Forecast API",
        "endpoint": "https://historical-forecast-api.open-meteo.com/v1/forecast",
        "variables": (
            "precipitation_probability",
            "uv_index",
            "temperature_2m",
            "precipitation",
        ),
        "params": {
            "start_date": START_DATE,
            "end_date": END_DATE,
            "hourly": (
                "precipitation_probability,uv_index,temperature_2m,precipitation"
            ),
            "temperature_unit": "celsius",
            "precipitation_unit": "mm",
            "timezone": TIMEZONE,
        },
        "expected_units": {
            "precipitation_probability": "%",
            "uv_index": "",
            "temperature_2m": "°C",
            "precipitation": "mm",
        },
    },
    {
        "name": "Historical Air Quality (CAMS Europe)",
        "endpoint": settings.AIR_QUALITY_API_URL,
        "variables": settings.AIR_QUALITY_VARIABLES,
        "params": {
            "start_date": START_DATE,
            "end_date": END_DATE,
            "hourly": ",".join(settings.AIR_QUALITY_VARIABLES),
            "domains": "cams_europe",
            "timezone": TIMEZONE,
        },
        "expected_units": {
            "european_aqi": "EAQI",
            "pm2_5": "μg/m³",
            "pm10": "μg/m³",
            "nitrogen_dioxide": "μg/m³",
            "ozone": "μg/m³",
            "sulphur_dioxide": "μg/m³",
        },
    },
)


def create_session() -> requests.Session:
    """Create a session with limited retries for transient GET failures."""
    retry = Retry(
        total=2,
        connect=2,
        read=2,
        status=2,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def _api_error(payload: object) -> object | None:
    if not isinstance(payload, dict) or payload.get("error") is not True:
        return None
    return {
        "error": payload.get("error"),
        "reason": payload.get("reason"),
    }


def _metadata(payload: dict[str, Any]) -> dict[str, object]:
    excluded = {"hourly", "hourly_units"}
    return {key: value for key, value in payload.items() if key not in excluded}


def _validate_payload(
    payload: object,
    source: dict[str, Any],
) -> dict[str, Any]:
    requested_variables = source["variables"]
    expected_units = source["expected_units"]
    result: dict[str, Any] = {
        "api_error": _api_error(payload),
        "hourly_object_present": False,
        "requested_variables": list(requested_variables),
        "returned_variables": [],
        "units": {},
        "timestamp_count": 0,
        "first_timestamp": None,
        "last_timestamp": None,
        "expected_first_timestamp": None,
        "expected_last_timestamp": None,
        "timestamps_cover_requested_dates": False,
        "timestamps_chronological": False,
        "timestamps_hourly": False,
        "duplicate_timestamp_count": None,
        "missing_values_by_variable": {},
        "validation_errors": [],
        "source_metadata": {},
    }
    if not isinstance(payload, dict):
        result["validation_errors"].append("Response JSON is not an object.")
        return result
    if result["api_error"]:
        result["validation_errors"].append(
            f"API error: {result['api_error'].get('reason') or 'no reason provided'}"
        )
        return result

    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        result["validation_errors"].append(
            "Response has no valid hourly object."
        )
        result["source_metadata"] = _metadata(payload)
        return result

    result["hourly_object_present"] = True
    result["source_metadata"] = _metadata(payload)
    units = payload.get("hourly_units")
    result["units"] = units if isinstance(units, dict) else {}
    timestamps = hourly.get("time")
    if not isinstance(timestamps, list):
        result["validation_errors"].append(
            "Hourly response has no timestamp list."
        )
        timestamps = []

    result["timestamp_count"] = len(timestamps)
    if "start_date" in source["params"] and "end_date" in source["params"]:
        result["expected_first_timestamp"] = (
            f"{source['params']['start_date']}T00:00"
        )
        result["expected_last_timestamp"] = (
            f"{source['params']['end_date']}T23:00"
        )
    if timestamps:
        result["first_timestamp"] = timestamps[0]
        result["last_timestamp"] = timestamps[-1]
        result["timestamps_cover_requested_dates"] = (
            timestamps[0] == result["expected_first_timestamp"]
            and timestamps[-1] == result["expected_last_timestamp"]
        )
        result["timestamps_chronological"] = timestamps == sorted(timestamps)
        result["duplicate_timestamp_count"] = len(timestamps) - len(set(timestamps))
        try:
            parsed = [datetime.fromisoformat(value) for value in timestamps]
            result["timestamps_hourly"] = all(
                (later - earlier).total_seconds() == 3600
                for earlier, later in zip(parsed, parsed[1:])
            )
        except (TypeError, ValueError):
            result["validation_errors"].append(
                "One or more timestamps are not valid ISO date/time values."
            )

    if not result["timestamps_chronological"]:
        result["validation_errors"].append(
            "Timestamps are not in chronological order."
        )
    if not result["timestamps_cover_requested_dates"]:
        result["validation_errors"].append(
            "Returned timestamps do not span the requested UTC sample dates."
        )
    if result["duplicate_timestamp_count"] not in (0, None):
        result["validation_errors"].append("Duplicate timestamps were returned.")
    if len(timestamps) > 1 and not result["timestamps_hourly"]:
        result["validation_errors"].append(
            "Timestamps are not separated by exactly one hour."
        )

    returned_variables = [
        variable for variable in requested_variables if variable in hourly
    ]
    result["returned_variables"] = returned_variables
    for variable in requested_variables:
        if variable not in hourly:
            result["validation_errors"].append(
                f"Requested variable {variable!r} is missing from hourly response."
            )
            result["missing_values_by_variable"][variable] = None
            continue

        values = hourly[variable]
        if not isinstance(values, list):
            result["validation_errors"].append(
                f"Hourly variable {variable!r} is not a list."
            )
            result["missing_values_by_variable"][variable] = None
            continue
        if len(values) != len(timestamps):
            result["validation_errors"].append(
                f"Hourly variable {variable!r} length does not match timestamps."
            )
        result["missing_values_by_variable"][variable] = sum(
            value is None for value in values
        )
        if values and all(value is None for value in values):
            result["validation_errors"].append(
                f"Requested variable {variable!r} has no non-missing values "
                "in the sample."
            )

        actual_unit = result["units"].get(variable)
        expected_unit = expected_units.get(variable)
        if actual_unit is None:
            result["validation_errors"].append(
                f"Returned units are missing for {variable!r}."
            )
        elif expected_unit and actual_unit != expected_unit:
            result["validation_errors"].append(
                f"Unit for {variable!r} is {actual_unit!r}; "
                f"expected {expected_unit!r}."
            )

    for key in ("latitude", "longitude"):
        if key not in payload:
            result["validation_errors"].append(
                f"Response is missing returned coordinate {key!r}."
            )

    return result


def check_source(
    session: requests.Session,
    source: dict[str, Any],
) -> dict[str, Any]:
    """Request and validate one sample without preventing other source tests."""
    result: dict[str, Any] = {
        "name": source["name"],
        "endpoint": source["endpoint"],
        "request_parameters": source["params"],
        "requested_variables": list(source["variables"]),
        "http_status": None,
        "success": False,
        "api_error": None,
        "request_error": None,
    }
    try:
        response = session.get(
            source["endpoint"],
            params={
                "latitude": settings.LATITUDE,
                "longitude": settings.LONGITUDE,
                **source["params"],
            },
            timeout=TIMEOUT_SECONDS,
        )
        result["http_status"] = response.status_code
        try:
            payload: object = response.json()
        except requests.exceptions.JSONDecodeError:
            payload = None
            result["request_error"] = (
                "Response body was not valid JSON: "
                + response.text[:1000]
            )

        validation = _validate_payload(
            payload,
            source,
        )
        result.update(validation)
        if response.status_code >= 400:
            result["request_error"] = (
                f"HTTP {response.status_code}: {response.text[:1000]}"
            )
        result["success"] = (
            response.status_code < 400
            and result["api_error"] is None
            and not result["validation_errors"]
        )
    except requests.RequestException as error:
        result["request_error"] = f"{type(error).__name__}: {error}"
        result.update(
            _validate_payload(
                None,
                source,
            )
        )
    except (TypeError, ValueError) as error:
        result["request_error"] = f"{type(error).__name__}: {error}"
        result.update(
            _validate_payload(
                None,
                source,
            )
        )
    return result


def print_summary(report: dict[str, Any]) -> None:
    """Print the complete compact validation summary for each source."""
    print("AgentWeather historical source availability")
    print(f"Executed at: {report['executed_at_utc']}")
    print(
        f"Location: {report['location']['city']}, "
        f"{report['location']['country']} "
        f"({report['location']['latitude']}, "
        f"{report['location']['longitude']})"
    )
    print(
        f"Sample period: {report['sample_period']['start_date']} to "
        f"{report['sample_period']['end_date']} "
        f"(timezone: {report['sample_period']['timezone']})"
    )

    for source in report["sources"]:
        print(f"\n{source['name']}: {'PASS' if source['success'] else 'FAIL'}")
        print(f"  Endpoint: {source['endpoint']}")
        print(f"  HTTP status: {source['http_status']}")
        print(f"  Requested variables: {', '.join(source['requested_variables'])}")
        print(f"  Returned variables: {', '.join(source.get('returned_variables', []))}")
        print(f"  Units: {json.dumps(source.get('units', {}), ensure_ascii=True)}")
        print(
            "  Timestamps: "
            f"{source.get('timestamp_count', 0)}; "
            f"{source.get('first_timestamp')} to {source.get('last_timestamp')}"
        )
        print(
            "  Requested date coverage: "
            f"{source.get('timestamps_cover_requested_dates')}"
        )
        print(
            "  Chronological/hourly/duplicates: "
            f"{source.get('timestamps_chronological')}/"
            f"{source.get('timestamps_hourly')}/"
            f"{source.get('duplicate_timestamp_count')}"
        )
        print(
            "  Missing values: "
            f"{json.dumps(source.get('missing_values_by_variable', {}), sort_keys=True)}"
        )
        print(
            "  Returned coordinates: "
            f"{json.dumps({key: source.get('source_metadata', {}).get(key) for key in ('latitude', 'longitude')}, ensure_ascii=True)}"
        )
        print(
            "  Source/model metadata: "
            f"{json.dumps(source.get('source_metadata', {}), ensure_ascii=True, sort_keys=True)}"
        )
        if source.get("api_error") is not None:
            print(f"  API error: {json.dumps(source['api_error'], ensure_ascii=True)}")
        if source.get("request_error") is not None:
            print(
                "  Request error: "
                f"{source['request_error'].encode('ascii', 'backslashreplace').decode('ascii')}"
            )
        if source.get("validation_errors"):
            for error in source["validation_errors"]:
                print(f"  Validation issue: {error}")

    print(f"\nJSON report: {report['report_path']}")


def main() -> int:
    """Test all selected endpoints independently and save a JSON report."""
    execution_time = datetime.now(timezone.utc)
    report_directory = PROJECT_ROOT / "reports" / "source_availability"
    report_directory.mkdir(parents=True, exist_ok=True)
    report_path = report_directory / (
        "availability_"
        + execution_time.strftime("%Y%m%dT%H%M%S_%fZ")
        + ".json"
    )

    results: list[dict[str, Any]] = []
    with create_session() as session:
        for source in SOURCES:
            LOGGER.info("Checking %s", source["name"])
            results.append(check_source(session, source))

    report: dict[str, Any] = {
        "executed_at_utc": execution_time.isoformat(),
        "location": {
            "city": settings.CITY_NAME,
            "country": settings.COUNTRY,
            "latitude": settings.LATITUDE,
            "longitude": settings.LONGITUDE,
        },
        "sample_period": {
            "start_date": START_DATE,
            "end_date": END_DATE,
            "timezone": TIMEZONE,
        },
        "sources": results,
        "report_path": str(report_path),
    }
    with report_path.open("x", encoding="utf-8") as report_file:
        json.dump(report, report_file, ensure_ascii=False, indent=2)
        report_file.write("\n")

    print_summary(report)
    return 0 if all(source["success"] for source in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
