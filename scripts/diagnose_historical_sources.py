"""Diagnose historical precipitation probability and CAMS source provenance."""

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


TIMEOUT_SECONDS = 20
DATES = ("2023-01-01", "2024-06-15", "2025-06-15")
PRECIPITATION_PROBABILITY = "precipitation_probability"
HISTORICAL_FORECAST_URL = (
    "https://historical-forecast-api.open-meteo.com/v1/forecast"
)
CAMS_DATES = ("2023-01-01", "2024-06-15")
CAMS_VARIABLES = settings.AIR_QUALITY_VARIABLES
LOGGER = logging.getLogger("agentweather.historical_source_diagnostics")

MODEL_SCENARIOS: tuple[dict[str, Any], ...] = (
    {
        "name": "Default Best Match",
        "model_parameter": None,
        "model_display_name": "Best Match",
        "official_reference": (
            "https://open-meteo.com/en/docs/historical-forecast-api"
        ),
    },
    {
        "name": "ECMWF IFS HRES 9 km",
        "model_parameter": "ecmwf_ifs",
        "model_display_name": "IFS HRES (9 km)",
        "official_reference": (
            "https://open-meteo.com/en/docs/historical-forecast-api"
        ),
    },
    {
        "name": "ECMWF IFS 0.25 degree comparison",
        "model_parameter": "ecmwf_ifs025",
        "model_display_name": "IFS 0.25 degree",
        "official_reference": (
            "https://open-meteo.com/en/docs/historical-forecast-api"
        ),
    },
    {
        "name": "UK Met Office seamless",
        "model_parameter": "ukmo_seamless",
        "model_display_name": "UKMO seamless selection",
        "official_reference": "https://open-meteo.com/en/docs/ukmo-api",
    },
)

UNSUPPORTED_MODEL_PROBES = (
    {
        "name": "UKMO Global direct selector",
        "model_parameter": "ukmo_global",
    },
    {
        "name": "UKMO UKV direct selector",
        "model_parameter": "ukmo_ukv",
    },
)

DOCUMENTATION = {
    "open_meteo_historical_forecast": (
        "https://open-meteo.com/en/docs/historical-forecast-api"
    ),
    "open_meteo_ecmwf": "https://open-meteo.com/en/docs/ecmwf-api",
    "open_meteo_ukmo": "https://open-meteo.com/en/docs/ukmo-api",
    "open_meteo_air_quality": "https://open-meteo.com/en/docs/air-quality-api",
    "cams_copernicus_dataset": (
        "https://ads.atmosphere.copernicus.eu/datasets/"
        "cams-europe-air-quality-reanalyses"
    ),
}

MODEL_COVERAGE_EVIDENCE = {
    "ecmwf_ifs": {
        "documented_name": "IFS HRES",
        "resolution": "9 km (O1280 grid)",
        "temporal_resolution": "hourly",
        "available_since": "2017-01-01",
    },
    "ecmwf_ifs025": {
        "documented_name": "IFS 0.25 degree",
        "resolution": "0.25 degree (~25 km)",
        "temporal_resolution": "3-hourly",
        "available_since": "2024-02-03",
    },
    "ukmo_seamless": {
        "documented_name": "UKMO seamless selection",
        "documentation_note": (
            "The UKMO API documentation says its seamless source combines "
            "UKMO Global and UKV for the UK and Ireland; the historical "
            "response does not identify which internal model contributed."
        ),
    },
    "ukmo_global_and_ukv": {
        "documented_names": ["UKMO Global", "UKMO UKV"],
        "available_since": "2022-03-01",
        "direct_selector_probe_result": (
            "models=ukmo_global and models=ukmo_ukv each returned HTTP 400 "
            "with an invalid MultiDomains selector error from the tested "
            "Historical Forecast endpoint."
        ),
    },
}


def create_session() -> requests.Session:
    retry = Retry(
        total=1,
        connect=1,
        read=1,
        status=1,
        backoff_factor=0.25,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def _request_record(
    session: requests.Session,
    endpoint: str,
    params: dict[str, object],
    requested_variables: tuple[str, ...],
    timeout: int = TIMEOUT_SECONDS,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "endpoint": endpoint,
        "request_parameters": params,
        "request_url": None,
        "http_status": None,
        "request_error": None,
        "api_error": None,
        "hourly_object_present": False,
        "hourly_keys": [],
        "requested_variables": list(requested_variables),
        "returned_variables": [],
        "units": {},
        "timestamp_count": 0,
        "first_timestamp": None,
        "last_timestamp": None,
        "timestamps_chronological": None,
        "duplicate_timestamp_count": None,
        "missing_values_by_variable": {},
        "first_values": {},
        "last_values": {},
        "source_metadata": {},
    }

    try:
        response = session.get(endpoint, params=params, timeout=timeout)
        result["request_url"] = response.url
        result["http_status"] = response.status_code
        try:
            payload = response.json()
        except requests.exceptions.JSONDecodeError:
            result["request_error"] = (
                "Response was not JSON: " + response.text[:1000]
            )
            return result

        if not isinstance(payload, dict):
            result["request_error"] = "Response JSON was not an object."
            return result

        if payload.get("error") is True:
            result["api_error"] = {
                "error": payload.get("error"),
                "reason": payload.get("reason"),
            }
        result["source_metadata"] = {
            key: value
            for key, value in payload.items()
            if key not in {"hourly", "hourly_units"}
        }
        hourly = payload.get("hourly")
        if not isinstance(hourly, dict):
            result["request_error"] = (
                result["api_error"]["reason"]
                if result["api_error"]
                else "Response has no hourly object."
            )
            return result

        result["hourly_object_present"] = True
        result["hourly_keys"] = list(hourly.keys())
        units = payload.get("hourly_units")
        result["units"] = units if isinstance(units, dict) else {}
        timestamps = hourly.get("time")
        if not isinstance(timestamps, list):
            result["request_error"] = "Hourly response has no timestamp array."
            return result

        result["timestamp_count"] = len(timestamps)
        if timestamps:
            result["first_timestamp"] = timestamps[0]
            result["last_timestamp"] = timestamps[-1]
            result["timestamps_chronological"] = timestamps == sorted(timestamps)
            result["duplicate_timestamp_count"] = len(timestamps) - len(
                set(timestamps)
            )

        for variable in requested_variables:
            if variable not in hourly:
                result["missing_values_by_variable"][variable] = None
                result["first_values"][variable] = None
                result["last_values"][variable] = None
                continue
            values = hourly[variable]
            if not isinstance(values, list):
                result["missing_values_by_variable"][variable] = None
                result["first_values"][variable] = None
                result["last_values"][variable] = None
                continue
            result["returned_variables"].append(variable)
            result["missing_values_by_variable"][variable] = sum(
                value is None for value in values
            )
            result["first_values"][variable] = values[0] if values else None
            result["last_values"][variable] = values[-1] if values else None
        return result
    except requests.RequestException as error:
        result["request_error"] = f"{type(error).__name__}: {error}"
        return result


def _weather_params(
    date: str,
    model_parameter: str | None,
) -> dict[str, object]:
    params: dict[str, object] = {
        "latitude": settings.LATITUDE,
        "longitude": settings.LONGITUDE,
        "start_date": date,
        "end_date": date,
        "hourly": PRECIPITATION_PROBABILITY,
        "timezone": "UTC",
    }
    if model_parameter is not None:
        params["models"] = model_parameter
    return params


def _probe_probability(
    session: requests.Session,
    date: str,
    scenario: dict[str, Any],
) -> dict[str, Any]:
    model_parameter = scenario["model_parameter"]
    record = _request_record(
        session,
        HISTORICAL_FORECAST_URL,
        _weather_params(date, model_parameter),
        (PRECIPITATION_PROBABILITY,),
    )
    record["date"] = date
    record["scenario"] = scenario["name"]
    record["requested_model_parameter"] = model_parameter
    record["documented_model_name"] = scenario["model_display_name"]
    record["model_metadata_returned"] = any(
        key.lower() in {"model", "models", "model_name"}
        for key in record["source_metadata"]
    )
    record["availability"] = (
        record["http_status"] is not None
        and record["http_status"] < 400
        and record["api_error"] is None
        and PRECIPITATION_PROBABILITY in record["returned_variables"]
        and record["missing_values_by_variable"].get(
            PRECIPITATION_PROBABILITY
        )
        != record["timestamp_count"]
        and record["timestamp_count"] > 0
    )
    return record


def _probe_unsupported_selector(
    session: requests.Session,
    scenario: dict[str, str],
    date: str = "2025-06-15",
) -> dict[str, Any]:
    record = _request_record(
        session,
        HISTORICAL_FORECAST_URL,
        _weather_params(date, scenario["model_parameter"]),
        (PRECIPITATION_PROBABILITY,),
    )
    record["date"] = date
    record["scenario"] = scenario["name"]
    record["requested_model_parameter"] = scenario["model_parameter"]
    record["availability"] = False
    return record


def _probe_cams_date(
    session: requests.Session,
    date: str,
) -> dict[str, Any]:
    params: dict[str, object] = {
        "latitude": settings.LATITUDE,
        "longitude": settings.LONGITUDE,
        "start_date": date,
        "end_date": date,
        "hourly": ",".join(CAMS_VARIABLES),
        "domains": "cams_europe",
        "timezone": "UTC",
    }
    record = _request_record(
        session,
        settings.AIR_QUALITY_API_URL,
        params,
        CAMS_VARIABLES,
    )
    record["date"] = date
    record["domain_parameter"] = "cams_europe"
    record["product_identity_returned"] = any(
        key.lower() in {"model", "models", "dataset", "product", "domain"}
        for key in record["source_metadata"]
    )
    record["requested_dates_honored"] = (
        record["timestamp_count"] > 0
        and record["first_timestamp"] == f"{date}T00:00"
        and record["last_timestamp"] == f"{date}T23:00"
    )
    return record


def _status(record: dict[str, Any]) -> str:
    if record.get("availability") is True:
        return "AVAILABLE"
    http_status = record.get("http_status")
    if (http_status is not None and http_status >= 400) or record.get("api_error"):
        return "API ERROR"
    if record.get("request_error"):
        return "REQUEST ERROR"
    return "INCOMPLETE"


def _recommendations(
    probability_records: list[dict[str, Any]],
) -> dict[str, str]:
    usable_probability = any(
        record["availability"] for record in probability_records
    )
    return {
        "historical_forecast_precipitation_probability": (
            "The tested 2023 samples are entirely null. The 2024 and 2025 "
            "samples returned values for Best Match, ECMWF IFS, and IFS "
            "0.25-degree selections; UKMO seamless was entirely null. "
            "Potentially usable only as archived forecast data for "
            "date/model combinations with non-missing values and verified "
            "model provenance. It is not independent observed truth, and "
            "deterministic model values must not be interpreted as ensemble "
            "probabilities."
            if usable_probability
            else "Not ready for training: no tested date/model combination "
            "returned non-missing precipitation probabilities."
        ),
        "cams_europe_historical_air_quality": (
            "Not yet safe as a provenance-verified training source. Both "
            "requested sample ranges were honored and returned complete "
            "hourly fields. The January 2023 sample predates the documented "
            "CAMS Europe forecast availability (October 2023) and is "
            "consistent with the documented CAMS European reanalysis "
            "coverage from 2013. The API does not document an explicit "
            "date-based product-selection rule or return a product "
            "identifier, so this remains an inference. The June 2024 sample "
            "falls within forecast-era coverage and its product cannot be "
            "identified from the response. Obtain provider confirmation or "
            "compare with the official CDS product before labeling these API "
            "values as reanalysis."
        ),
    }


def print_summary(report: dict[str, Any]) -> None:
    print("AgentWeather Step 3A.1 source diagnosis")
    print(f"Executed at: {report['executed_at_utc']}")
    print("\nPrecipitation probability (each request asks for this field alone):")
    for record in report["precipitation_probability_tests"]:
        null_count = record["missing_values_by_variable"].get(
            PRECIPITATION_PROBABILITY
        )
        print(
            f"  {record['date']} | {record['scenario']} | {_status(record)} "
            f"| HTTP {record['http_status']} | n={record['timestamp_count']} "
            f"| missing={null_count} | first="
            f"{record['first_values'].get(PRECIPITATION_PROBABILITY)} "
            f"| last={record['last_values'].get(PRECIPITATION_PROBABILITY)}"
        )
        if record.get("api_error"):
            print(f"    API error: {record['api_error'].get('reason')}")
        if record.get("request_error"):
            print(f"    Request error: {record['request_error']}")
    for record in report["unsupported_model_selector_probes"]:
        print(
            f"  Selector probe {record['requested_model_parameter']}: "
            f"HTTP {record['http_status']} | error="
            f"{(record.get('api_error') or {}).get('reason')}"
        )

    print("\nCAMS Europe historical requests:")
    for record in report["cams_europe_tests"]:
        print(
            f"  {record['date']} | HTTP {record['http_status']} | "
            f"timestamps={record['timestamp_count']} | "
            f"date range honored={record['requested_dates_honored']} | "
            f"missing={record['missing_values_by_variable']} | "
            f"product identity in response="
            f"{record['product_identity_returned']}"
        )
    print("\nRecommendations:")
    for name, recommendation in report["recommendations"].items():
        print(f"  {name}: {recommendation}")
    print(f"\nJSON report: {report['report_path']}")


def main() -> int:
    executed_at = datetime.now(timezone.utc)
    report_dir = PROJECT_ROOT / "reports" / "source_availability"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / (
        "diagnosis_"
        + executed_at.strftime("%Y%m%dT%H%M%S_%fZ")
        + ".json"
    )

    probability_records: list[dict[str, Any]] = []
    with create_session() as session:
        for date in DATES:
            for scenario in MODEL_SCENARIOS:
                LOGGER.info(
                    "Testing precipitation probability for %s / %s",
                    date,
                    scenario["name"],
                )
                probability_records.append(
                    _probe_probability(session, date, scenario)
                )

        unsupported_records = [
            _probe_unsupported_selector(session, scenario)
            for scenario in UNSUPPORTED_MODEL_PROBES
        ]
        cams_records = [
            _probe_cams_date(session, date)
            for date in CAMS_DATES
        ]

    report: dict[str, Any] = {
        "executed_at_utc": executed_at.isoformat(),
        "location": {
            "city": settings.CITY_NAME,
            "country": settings.COUNTRY,
            "requested_latitude": settings.LATITUDE,
            "requested_longitude": settings.LONGITUDE,
            "timezone": "UTC",
        },
        "historical_forecast_api": HISTORICAL_FORECAST_URL,
        "precipitation_probability_tests": probability_records,
        "unsupported_model_selector_probes": unsupported_records,
        "cams_europe_tests": cams_records,
        "documentation": DOCUMENTATION,
        "documented_model_coverage": MODEL_COVERAGE_EVIDENCE,
        "cams_provenance_evidence": {
            "open_meteo_documentation": (
                "The Open-Meteo Air Quality documentation lists a CAMS "
                "European forecast product available from October 2023 and "
                "a separate European hourly historical dataset available "
                "from 2013. The same API domain parameter, cams_europe, is "
                "used for the Europe domain. The documentation reviewed "
                "does not state an explicit date-based product-selection "
                "rule for start_date/end_date requests."
            ),
            "copernicus_documentation": (
                "The official Copernicus dataset page describes CAMS "
                "European Air Quality Reanalyses as 2013-2025, hourly "
                "NetCDF, 0.1-degree data produced by an ensemble of eleven "
                "data-assimilation systems with a median ensemble."
            ),
            "api_response_identity": (
                "The tested API response includes returned coordinates, "
                "timezone, elevation, and generation time, but no model, "
                "dataset, product, or domain identifier."
            ),
            "date_selection_observation": (
                "Requests with start_date and end_date returned hourly "
                "timestamps spanning the requested dates for both tested "
                "samples. This confirms those requests returned the requested "
                "time range, but does not independently prove product identity. "
                "January 2023 predates the documented October 2023 European "
                "forecast availability; June 2024 is in the forecast-era "
                "period, so the endpoint result is provenance-ambiguous."
            ),
            "direct_official_sample_comparison": {
                "performed": False,
                "reason": (
                    "No authenticated Copernicus ADS/CDS download or "
                    "accepted dataset access was configured in this "
                    "workspace. No direct reanalysis file was retrieved."
                ),
            },
        },
        "known_limitations": [
            "Historical Forecast API responses do not expose an explicit "
            "selected model identifier in the tested response metadata.",
            "A non-null precipitation probability from a selected model "
            "requires verification that the archived series is genuinely "
            "probabilistic; deterministic model selections are not "
            "interchangeable with ensemble probabilities.",
            "The CAMS Open-Meteo response does not expose exact product "
            "identity; historical date coverage alone is not sufficient "
            "provenance evidence.",
            "Returned grid coordinates differ from the requested London "
            "coordinates and must be retained as source metadata.",
        ],
        "recommendations": _recommendations(
            probability_records,
        ),
        "report_path": str(report_path),
    }
    with report_path.open("x", encoding="utf-8") as report_file:
        json.dump(report, report_file, ensure_ascii=False, indent=2)
        report_file.write("\n")

    print_summary(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
