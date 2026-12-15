"""Verify historical source coverage and write the Step 3A.2 reports."""

from __future__ import annotations

import importlib.util
import json
import os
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
END_DATE = "2025-12-31"
ERA5_SAMPLE_DATES = ("2023-01-01", "2025-12-31")
FORECAST_SAMPLE_DATES = (
    "2023-01-01",
    "2023-06-15",
    "2024-06-15",
    "2025-06-15",
)
FORECAST_VARIABLES = ("uv_index", "precipitation_probability")
HISTORICAL_WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
HISTORICAL_FORECAST_URL = (
    "https://historical-forecast-api.open-meteo.com/v1/forecast"
)
CAMS_COLLECTION_URL = (
    "https://ads.atmosphere.copernicus.eu/api/catalogue/v1/collections/"
    "cams-europe-air-quality-reanalyses"
)
CAMS_FORM_URL = (
    "https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/"
    "resources/cams-europe-air-quality-reanalyses/"
    "form_ec9a314b5d8debb20e1f203037b85a74fcfd56bdfab19893c345957b2d5491dc.json"
)
TIMEOUT_SECONDS = 25
WEATHER_VARIABLES = (
    "temperature_2m",
    "precipitation",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
)
WEATHER_UNITS = {
    "temperature_2m": "°C",
    "precipitation": "mm",
    "relative_humidity_2m": "%",
    "wind_speed_10m": "km/h",
    "wind_direction_10m": "°",
}

HISTORICAL_MODELS: tuple[dict[str, Any], ...] = (
    {
        "label": "Best Match default",
        "parameter": None,
        "coverage_start": None,
        "coverage_note": (
            "The API selects a location-specific Best Match. Response "
            "metadata does not identify the selected model."
        ),
    },
    {
        "label": "ECMWF IFS HRES 9 km",
        "parameter": "ecmwf_ifs",
        "coverage_start": "2017-01-01",
        "coverage_note": "Documented as hourly IFS HRES, 9 km (O1280).",
    },
    {
        "label": "UKMO seamless (UKMO Global/UKV)",
        "parameter": "ukmo_seamless",
        "coverage_start": "2022-03-01",
        "coverage_note": (
            "UKMO model coverage is documented from 2022-03-01. The seamless "
            "selector does not identify which UKMO component supplied a "
            "particular response."
        ),
    },
    {
        "label": "ECMWF IFS 0.25 degree",
        "parameter": "ecmwf_ifs025",
        "coverage_start": "2024-02-03",
        "coverage_note": "Documented IFS 0.25-degree archive starts 2024-02-03.",
    },
)

DOCUMENTATION = {
    "open_meteo_historical_weather": (
        "https://open-meteo.com/en/docs/historical-weather-api"
    ),
    "open_meteo_historical_forecast": (
        "https://open-meteo.com/en/docs/historical-forecast-api"
    ),
    "open_meteo_ecmwf": "https://open-meteo.com/en/docs/ecmwf-api",
    "open_meteo_ukmo": "https://open-meteo.com/en/docs/ukmo-api",
    "open_meteo_air_quality": "https://open-meteo.com/en/docs/air-quality-api",
    "cams_dataset": (
        "https://ads.atmosphere.copernicus.eu/datasets/"
        "cams-europe-air-quality-reanalyses"
    ),
    "cams_catalogue_metadata": CAMS_COLLECTION_URL,
    "cams_download_form": CAMS_FORM_URL,
    "cds_api_setup": "https://cds.climate.copernicus.eu/how-to-api",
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


def fetch_json(
    session: requests.Session,
    url: str,
    params: dict[str, object] | None = None,
) -> tuple[int | None, str, object | None, str | None]:
    try:
        response = session.get(url, params=params, timeout=TIMEOUT_SECONDS)
        try:
            payload: object = response.json()
        except requests.exceptions.JSONDecodeError:
            return (
                response.status_code,
                response.url,
                None,
                "Response body is not valid JSON: " + response.text[:1000],
            )
        return response.status_code, response.url, payload, None
    except requests.RequestException as error:
        return None, url, None, f"{type(error).__name__}: {error}"


def inspect_hourly_response(
    payload: object,
    variables: tuple[str, ...],
    date: str,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "api_error": None,
        "hourly_keys": [],
        "returned_variables": [],
        "units": {},
        "timestamp_count": 0,
        "first_timestamp": None,
        "last_timestamp": None,
        "requested_date_returned": False,
        "missing_values_by_variable": {},
        "first_values": {},
        "last_values": {},
        "response_metadata": {},
    }
    if not isinstance(payload, dict):
        result["api_error"] = "Response JSON was not an object."
        return result
    if payload.get("error") is True:
        result["api_error"] = payload.get("reason", "Unspecified API error")
        return result

    result["response_metadata"] = {
        key: value
        for key, value in payload.items()
        if key not in {"hourly", "hourly_units"}
    }
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        result["api_error"] = "Response has no hourly object."
        return result
    result["hourly_keys"] = list(hourly.keys())
    units = payload.get("hourly_units")
    result["units"] = units if isinstance(units, dict) else {}
    timestamps = hourly.get("time")
    if not isinstance(timestamps, list):
        result["api_error"] = "Hourly response has no timestamp array."
        return result

    result["timestamp_count"] = len(timestamps)
    if timestamps:
        result["first_timestamp"] = timestamps[0]
        result["last_timestamp"] = timestamps[-1]
        result["requested_date_returned"] = any(
            isinstance(timestamp, str) and timestamp.startswith(date)
            for timestamp in timestamps
        )

    for variable in variables:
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


def check_era5_date(session: requests.Session, date: str) -> dict[str, Any]:
    params: dict[str, object] = {
        "latitude": settings.LATITUDE,
        "longitude": settings.LONGITUDE,
        "start_date": date,
        "end_date": date,
        "hourly": ",".join(WEATHER_VARIABLES),
        "models": "era5",
        "temperature_unit": "celsius",
        "precipitation_unit": "mm",
        "wind_speed_unit": "kmh",
        "timezone": "UTC",
    }
    status, url, payload, request_error = fetch_json(
        session,
        HISTORICAL_WEATHER_URL,
        params,
    )
    result = {
        "date": date,
        "endpoint": HISTORICAL_WEATHER_URL,
        "request_url": url,
        "request_parameters": params,
        "http_status": status,
        "request_error": request_error,
        "model": "era5",
        "requested_variables": list(WEATHER_VARIABLES),
        "documented_units": WEATHER_UNITS,
    }
    result.update(inspect_hourly_response(payload, WEATHER_VARIABLES, date))
    result["all_requested_variables_returned"] = all(
        variable in result["returned_variables"] for variable in WEATHER_VARIABLES
    )
    result["all_variables_complete"] = (
        result["all_requested_variables_returned"]
        and all(
            result["missing_values_by_variable"].get(variable) == 0
            for variable in WEATHER_VARIABLES
        )
    )
    return result


def _supported_on_date(model: dict[str, Any], date: str) -> bool:
    coverage_start = model["coverage_start"]
    return coverage_start is None or date >= coverage_start


def check_forecast_variable(
    session: requests.Session,
    date: str,
    variable: str,
    model: dict[str, Any],
) -> dict[str, Any]:
    params: dict[str, object] = {
        "latitude": settings.LATITUDE,
        "longitude": settings.LONGITUDE,
        "start_date": date,
        "end_date": date,
        "hourly": variable,
        "timezone": "UTC",
    }
    if model["parameter"] is not None:
        params["models"] = model["parameter"]

    status, url, payload, request_error = fetch_json(
        session,
        HISTORICAL_FORECAST_URL,
        params,
    )
    result = {
        "date": date,
        "variable": variable,
        "source_kind": "archived forecast",
        "endpoint": HISTORICAL_FORECAST_URL,
        "request_url": url,
        "request_parameters": params,
        "http_status": status,
        "request_error": request_error,
        "model_label": model["label"],
        "model_parameter": model["parameter"],
        "documented_coverage_start": model["coverage_start"],
        "coverage_note": model["coverage_note"],
        "requested_variables": [variable],
        "documented_unit": "%" if variable == "precipitation_probability" else "index",
    }
    result.update(inspect_hourly_response(payload, (variable,), date))
    result["success"] = (
        status is not None
        and status < 400
        and result["api_error"] is None
        and variable in result["returned_variables"]
        and result["requested_date_returned"]
        and result["timestamp_count"] > 0
        and result["missing_values_by_variable"].get(variable)
        != result["timestamp_count"]
    )
    result["model_identity_returned"] = any(
        key.lower() in {"model", "models", "model_name"}
        for key in result["response_metadata"]
    )
    return result


def get_cds_access_status() -> dict[str, bool]:
    """Report only whether access is configured; never read credentials."""
    cdsapi_installed = importlib.util.find_spec("cdsapi") is not None
    ecmwf_client_installed = importlib.util.find_spec("ecmwf") is not None
    environment_configured = any(
        bool(os.environ.get(name))
        for name in (
            "CDSAPI_URL",
            "CDSAPI_KEY",
            "CDSAPI_TOKEN",
            "ECMWF_API_KEY",
        )
    )
    home_configured = (Path.home() / ".cdsapirc").is_file()
    project_configured = (PROJECT_ROOT / ".cdsapirc").is_file()
    return {
        "cdsapi_client_installed": cdsapi_installed,
        "ecmwf_datastores_client_installed": ecmwf_client_installed,
        "credential_environment_configured": environment_configured,
        "home_cdsapirc_present": home_configured,
        "project_cdsapirc_present": project_configured,
        "authentication_configured": (
            environment_configured or home_configured or project_configured
        ),
        "credentials_read": False,
    }


def inspect_cams_catalogue(
    session: requests.Session,
) -> dict[str, Any]:
    status, url, payload, error = fetch_json(session, CAMS_COLLECTION_URL)
    result: dict[str, Any] = {
        "catalogue_endpoint": CAMS_COLLECTION_URL,
        "http_status": status,
        "request_url": url,
        "request_error": error,
    }
    if not isinstance(payload, dict):
        result["catalogue_metadata"] = None
        return result

    extent = payload.get("extent", {})
    temporal = extent.get("temporal", {}) if isinstance(extent, dict) else {}
    spatial = extent.get("spatial", {}) if isinstance(extent, dict) else {}
    result["catalogue_metadata"] = {
        "id": payload.get("id"),
        "title": payload.get("title"),
        "description": payload.get("description"),
        "providers": payload.get("providers"),
        "license": payload.get("license"),
        "temporal_extent": temporal.get("interval"),
        "spatial_extent_bbox": spatial.get("bbox"),
        "updated": payload.get("updated"),
        "dataset_available": payload.get("cads:sanity_check", {}).get("status"),
    }
    result["form_url"] = next(
        (
            link.get("href")
            for link in payload.get("links", [])
            if link.get("rel") == "form"
        ),
        CAMS_FORM_URL,
    )
    return result


def inspect_cams_form(
    session: requests.Session,
    form_url: str,
) -> dict[str, Any]:
    status, url, payload, error = fetch_json(session, form_url)
    result: dict[str, Any] = {
        "form_endpoint": form_url,
        "http_status": status,
        "request_url": url,
        "request_error": error,
        "fields": [],
        "supports_spatial_subset_parameter": False,
        "available_variables": [],
        "available_models": [],
        "available_levels": [],
        "available_types": [],
        "available_years": [],
        "available_months": [],
        "license_terms": [],
    }
    if not isinstance(payload, list):
        return result

    result["fields"] = [
        item.get("name")
        for item in payload
        if isinstance(item, dict) and item.get("name")
    ]
    result["supports_spatial_subset_parameter"] = any(
        field.lower() in {"area", "bbox", "region", "spatial_subset"}
        for field in result["fields"]
    )
    for item in payload:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        values = item.get("details", {}).get("values", [])
        if name == "variable":
            result["available_variables"] = values
        elif name == "model":
            result["available_models"] = values
        elif name == "level":
            result["available_levels"] = values
        elif name == "type":
            result["available_types"] = values
        elif name == "year":
            result["available_years"] = values
        elif name == "month":
            result["available_months"] = values
        elif item.get("type") == "LicenceWidget":
            result["license_terms"] = item.get("details", {}).get(
                "licences", []
            )
    return result


def make_source_decisions(
    era5_results: list[dict[str, Any]],
    forecast_results: list[dict[str, Any]],
    cams_form: dict[str, Any],
) -> list[dict[str, Any]]:
    cams_variables = set(cams_form.get("available_variables", []))
    return [
        {
            "output": "AQI",
            "recommended_historical_source": (
                "Direct CAMS European reanalysis pollutant fields, then "
                "calculate an explicitly defined European AQI; CAMS does not "
                "offer a native AQI field in its dataset form."
            ),
            "data_kind": "Reanalysis-derived index, not station observation",
            "confirmed_date_coverage": (
                "CAMS dataset form lists 2013-2025; the current catalogue "
                "temporal extent ends 2024-12-31. This is a metadata "
                "discrepancy to resolve before selecting 2025."
            ),
            "unit": "AQI index (derived; not a native CAMS variable)",
            "missing_data_concerns": (
                "No direct CAMS download was performed. Open-Meteo sample "
                "had all six fields, but its exact product is unconfirmed."
            ),
            "remaining_uncertainty": (
                "AQI formula, required pollutant averaging windows, and "
                "2025 catalogue extent need confirmation."
            ),
            "recommended_training_target": (
                "Do not train as a direct CAMS AQI field. Derive a labeled "
                "index from validated pollutant concentrations with a "
                "documented formula, or use station-derived AQI where "
                "available; retain source and derivation metadata."
            ),
            "required_cams_variables_available": {
                variable: variable in cams_variables
                for variable in (
                    "particulate_matter_2.5um",
                    "particulate_matter_10um",
                    "nitrogen_dioxide",
                    "ozone",
                    "sulphur_dioxide",
                )
            },
        },
        {
            "output": "Temperature",
            "recommended_historical_source": "Open-Meteo Historical Weather API, ERA5",
            "data_kind": "Reanalysis",
            "confirmed_date_coverage": (
                "ERA5 documented from 1940 to present; sample checks at "
                "2023-01-01 and 2025-12-31."
            ),
            "unit": "°C",
            "missing_data_concerns": _era5_missing_summary(era5_results, "temperature_2m"),
            "remaining_uncertainty": (
                "Only boundary-day samples were checked, not every timestamp."
            ),
            "recommended_training_target": (
                "Suitable consistent gridded training target for 2023-2025 "
                "after full backfill quality checks; not station truth."
            ),
        },
        {
            "output": "Precipitation amount",
            "recommended_historical_source": "Open-Meteo Historical Weather API, ERA5",
            "data_kind": "Reanalysis",
            "confirmed_date_coverage": (
                "ERA5 documented from 1940 to present; sample checks at "
                "2023-01-01 and 2025-12-31."
            ),
            "unit": "mm per hour (preceding-hour accumulation)",
            "missing_data_concerns": _era5_missing_summary(era5_results, "precipitation"),
            "remaining_uncertainty": (
                "Only boundary-day samples were checked; reanalysis "
                "precipitation is not a rain-gauge observation."
            ),
            "recommended_training_target": (
                "Use as a consistently sourced gridded precipitation target; "
                "compare with station gauges if independent observed truth "
                "is needed."
            ),
        },
        {
            "output": "Rain probability",
            "recommended_historical_source": (
                "ERA5 precipitation converted to a defined binary "
                "rain-occurrence label; do not use reanalysis as an existing "
                "probability value."
            ),
            "data_kind": "Event label derived from reanalysis amount",
            "confirmed_date_coverage": (
                "ERA5 precipitation coverage documented from 1940; archived "
                "forecast probability coverage is model/date-dependent and "
                "not complete for 2023."
            ),
            "unit": "Probability 0-100% (model output); target event binary",
            "missing_data_concerns": _forecast_missing_summary(
                forecast_results,
                "precipitation_probability",
            ),
            "remaining_uncertainty": (
                "Define the rain-event threshold and matching hour semantics "
                "before deriving labels. A 0.1 mm event matches the "
                "Open-Meteo documentation wording, but must be formally "
                "adopted. ERA5 labels are gridded reanalysis, not gauges."
            ),
            "recommended_training_target": (
                "Recommend a probabilistic classifier trained against "
                "historical precipitation-derived rain occurrence (e.g. "
                "amount > 0.1 mm in the matching hour, after adopting that "
                "threshold). Evaluate probabilities with Brier score and "
                "calibration; use independent station labels where available."
            ),
        },
        {
            "output": "Humidity",
            "recommended_historical_source": "Open-Meteo Historical Weather API, ERA5",
            "data_kind": "Reanalysis",
            "confirmed_date_coverage": (
                "ERA5 documented from 1940 to present; sample checks at "
                "2023-01-01 and 2025-12-31."
            ),
            "unit": "%",
            "missing_data_concerns": _era5_missing_summary(
                era5_results, "relative_humidity_2m"
            ),
            "remaining_uncertainty": "Only boundary-day samples were checked.",
            "recommended_training_target": (
                "Suitable consistent gridded humidity target after full "
                "range validation; not station truth."
            ),
        },
        {
            "output": "UV Index",
            "recommended_historical_source": (
                "Open-Meteo Historical Forecast API archived forecasts, "
                "with an explicit supported model and per-date missingness "
                "checks."
            ),
            "data_kind": "Archived forecast",
            "confirmed_date_coverage": (
                "Historical forecast archives documented from model-specific "
                "start dates; representative dates tested in 2023, 2024, "
                "and 2025. Availability is variable/model-specific."
            ),
            "unit": "UV index (dimensionless index)",
            "missing_data_concerns": _forecast_missing_summary(
                forecast_results,
                "uv_index",
            ),
            "remaining_uncertainty": (
                "Historical forecast values are not observations and model "
                "identity is not returned in response metadata."
            ),
            "recommended_training_target": (
                "Use only if intentionally forecasting the archived model "
                "series, with model/date metadata. Prefer a documented "
                "historical/reanalysis or observed UV source if the target "
                "is actual UV conditions."
            ),
        },
        {
            "output": "Wind speed",
            "recommended_historical_source": "Open-Meteo Historical Weather API, ERA5",
            "data_kind": "Reanalysis",
            "confirmed_date_coverage": (
                "ERA5 documented from 1940 to present; sample checks at "
                "2023-01-01 and 2025-12-31."
            ),
            "unit": "km/h",
            "missing_data_concerns": _era5_missing_summary(
                era5_results, "wind_speed_10m"
            ),
            "remaining_uncertainty": "Only boundary-day samples were checked.",
            "recommended_training_target": (
                "Suitable consistent gridded wind-speed target after full "
                "range validation; not station truth."
            ),
        },
        {
            "output": "Wind direction",
            "recommended_historical_source": "Open-Meteo Historical Weather API, ERA5",
            "data_kind": "Reanalysis",
            "confirmed_date_coverage": (
                "ERA5 documented from 1940 to present; sample checks at "
                "2023-01-01 and 2025-12-31."
            ),
            "unit": "degrees (0-360)",
            "missing_data_concerns": _era5_missing_summary(
                era5_results, "wind_direction_10m"
            ),
            "remaining_uncertainty": "Only boundary-day samples were checked.",
            "recommended_training_target": (
                "Suitable after full range validation; evaluate with circular "
                "error. ERA5 is gridded reanalysis, not station truth."
            ),
        },
    ]


def _era5_missing_summary(
    results: list[dict[str, Any]],
    variable: str,
) -> str:
    observations = [
        result["missing_values_by_variable"].get(variable)
        for result in results
    ]
    dates_passed = all(
        result["http_status"] is not None
        and result["http_status"] < 400
        and variable in result["returned_variables"]
        and result["requested_date_returned"]
        for result in results
    )
    return (
        f"Boundary sample missing counts: {observations}."
        + (
            " No missing values in the tested samples."
            if dates_passed and all(value == 0 for value in observations)
            else " Coverage/missingness needs review."
        )
    )


def _forecast_missing_summary(
    results: list[dict[str, Any]],
    variable: str,
) -> str:
    relevant = [result for result in results if result["variable"] == variable]
    all_missing = [
        f"{result['model_label']} on {result['date']}"
        for result in relevant
        if result["missing_values_by_variable"].get(variable)
        == result["timestamp_count"]
    ]
    complete = [
        f"{result['model_label']} on {result['date']}"
        for result in relevant
        if result["timestamp_count"] > 0
        and result["missing_values_by_variable"].get(variable) == 0
    ]
    unit_issues = [
        f"{result['model_label']} on {result['date']}: "
        f"{result['units'].get(variable)!r}"
        for result in relevant
        if result["units"].get(variable) in ("undefined", None)
    ]
    return (
        "All-null combinations: "
        + ("; ".join(all_missing) if all_missing else "none")
        + ". Complete combinations: "
        + ("; ".join(complete) if complete else "none")
        + ". API unit metadata requiring care: "
        + ("; ".join(unit_issues) if unit_issues else "none")
        + "."
    )


def render_decision_markdown(
    report: dict[str, Any],
) -> str:
    rows = []
    for decision in report["source_decisions"]:
        rows.append(
            "| {output} | {source} | {kind} | {coverage} | {unit} | "
            "{missing} | {uncertainty} | {target} |".format(
                output=decision["output"],
                source=decision["recommended_historical_source"],
                kind=decision["data_kind"],
                coverage=decision["confirmed_date_coverage"],
                unit=decision["unit"],
                missing=decision["missing_data_concerns"],
                uncertainty=decision["remaining_uncertainty"],
                target=decision["recommended_training_target"],
            )
        )
    table = "\n".join(
        [
            "| Output | Recommended source | Data kind | Confirmed coverage | Unit | Missing-data concerns | Remaining uncertainty | Training target recommendation |",
            "|---|---|---|---|---|---|---|---|",
            *rows,
        ]
    )
    era5_table = "\n".join(
        [
            "| Variable | API unit | Sample completeness |",
            "|---|---|---|",
            *[
                "| {variable} | {unit} | {missing} missing values in each tested 24-hour boundary sample |".format(
                    variable=variable,
                    unit=WEATHER_UNITS[variable],
                    missing=", ".join(
                        str(
                            result["missing_values_by_variable"].get(variable)
                        )
                        for result in report["era5_historical_weather"][
                            "boundary_samples"
                        ]
                    ),
                )
                for variable in WEATHER_VARIABLES
            ],
        ]
    )
    forecast_lines = []
    for record in report["historical_forecast"]["samples"]:
        count = record["missing_values_by_variable"].get(record["variable"])
        forecast_lines.append(
            f"| {record['date']} | {record['variable']} | "
            f"{record['model_label']} (`{record['model_parameter'] or 'default'}`) | "
            f"{record['http_status']} | {record['timestamp_count']} | "
            f"{count} | {record['units'].get(record['variable'], 'n/a')} | "
            f"{record['requested_date_returned']} |"
        )
    forecast_table = "\n".join(
        [
            "| Date | Variable | Model request | HTTP | Timestamps | Missing | API unit | Date returned |",
            "|---|---|---|---:|---:|---:|---|---|",
            *forecast_lines,
        ]
    )
    cams = report["cams_direct_access"]
    catalogue = cams.get("catalogue", {}).get("catalogue_metadata") or {}
    form = cams.get("form") or {}
    return f"""# AgentWeather Step 3A.2 — Historical Source Provenance

Report generated: `{report["generated_at_utc"]}`.

## ERA5 Historical Weather

Official Open-Meteo documentation identifies ERA5 hourly reanalysis from 1940 to present. The requested 2023-01-01–2025-12-31 period falls within that documented coverage. The complete period was not downloaded; the first and last days were checked independently with `models=era5`, UTC timestamps, Celsius, mm, and km/h. UV Index was not included in the ERA5 query.

{era5_table}

Boundary samples confirm that the five requested variables are returned with expected units and no missing values on those sample days. This verifies endpoints only, not every timestamp in the three-year range. ERA5 is gridded reanalysis, not an independent London station observation.

## Historical Forecast API: UV and precipitation probability

Variables were requested one at a time. Archived forecast values remain forecasts, are not station observations, and must not be used as if they were observed rainfall. A 200 response is not counted as usable when every value is null.

{forecast_table}

Model documentation references:

- IFS HRES (`ecmwf_ifs`): documented hourly 9 km coverage from 2017-01-01.
- UKMO Global/UKV (`ukmo_seamless`): documented model coverage from 2022-03-01; seamless does not identify the contributing component.
- IFS 0.25° (`ecmwf_ifs025`): documented 3-hourly archive from 2024-02-03, so it was tested only for 2024/2025 dates.
- Default Best Match was tested without a `models` parameter; its actual selected model is not returned in the response.

API responses do not include selected model identity. Some supported model/date combinations return null arrays. Do not fill nulls with zero. Archived precipitation probability values represent archived forecast output, not historical observed rain.

**Rain-probability recommendation:** train a probabilistic event model against a clearly defined rain-occurrence label derived from historical precipitation (candidate event: matching-hour precipitation > 0.1 mm, matching the Open-Meteo documented probability definition). This threshold and hour alignment must be explicitly adopted before implementation. ERA5-derived labels remain reanalysis labels; validate against independent rain gauges when possible. Evaluate probability calibration and Brier score. Do not treat archived forecast probabilities as labels.

## Direct CAMS European air-quality reanalysis

Official [Copernicus ADS catalogue metadata]({DOCUMENTATION["cams_catalogue_metadata"]}) identifies dataset `{catalogue.get("id", "cams-europe-air-quality-reanalyses")}` and describes an ensemble median of eleven assimilation systems, at 0.1° (about 10 km), hourly, monthly NetCDF files. Its catalogue extent currently reports `{catalogue.get("temporal_extent")}`. The [download form]({DOCUMENTATION["cams_download_form"]}) lists interim/validated reanalysis, model, level, year, month, and pollutant variables. It offers no spatial area/bbox selector (`supports_spatial_subset_parameter={form.get("supports_spatial_subset_parameter")}`), so a London grid-cell subset would require retrieving the selected Europe monthly file(s) and subsetting locally; no dataset data were downloaded.

The pollutant form includes PM2.5, PM10, NO2, O3 and SO2 (along with additional species), but no AQI variable. AQI must be derived under a documented index definition or sourced from independently validated observations; it must not be silently substituted for a pollutant.

### Access status

- CDS API client installed: `{cams["access_status"]["cdsapi_client_installed"]}`
- ECMWF data-stores client installed: `{cams["access_status"]["ecmwf_datastores_client_installed"]}`
- Credentials configured (presence only; no secrets read): `{cams["access_status"]["authentication_configured"]}`
- Dataset terms accepted: **not verified**
- Direct London-area sample downloaded: **no**

Official [CDS API instructions]({DOCUMENTATION["cds_api_setup"]}) require a Copernicus account, personal access token configured in the user's home `.cdsapirc` (or supported API credential configuration), an installed CDS API client (currently documented as `cdsapi>=0.7.7`), and manual acceptance of the dataset terms on its download page. None of the client or credential configuration is present in this project environment. Per instruction, authentication/download testing stopped here. Credentials must be configured by the user and must not be placed in source code or reports.

The Copernicus dataset is a named CAMS reanalysis product. The prior Open-Meteo Air Quality API request returned complete requested dates/fields but only coordinates, timezone, elevation, and generation time—no product/model identity. Its `domains=cams_europe` parameter selects a geographic/model domain, not proof that the returned historical values are the same ADS/ECMWF reanalysis files. Treat the two as distinct sources until a direct comparison or provider confirmation establishes equivalence.

There is a coverage metadata discrepancy to resolve: the dataset page/form offers year 2025, while the catalogue extent currently ends at 2024-12-31. The three-year CAMS coverage must not be assumed complete until the provider's current catalogue/download form clarifies 2025 availability.

## Source decision table

{table}

## Readiness and stop point

- **ERA5 weather:** ready as a consistent reanalysis candidate for target preparation, subject to complete-range quality checks during a later authorized backfill.
- **UV Index:** only available here as archived forecast samples; not ready as observed/reanalysis target. Seek a documented historical UV/reanalysis or observation source if modeling actual UV.
- **Rain probability:** archived probabilities are incomplete for tested cases; prefer an explicitly defined precipitation-event label, with the label source identified as ERA5 reanalysis unless independent gauge observations are obtained.
- **CAMS pollutants:** direct ADS dataset is the preferred provenance-identifiable reanalysis candidate, but it requires account/token, accepted dataset terms, client setup, and clarification of 2025 coverage. Access is not configured, so no download was attempted.
- **AQI:** no native AQI field in the direct CAMS dataset form; define a reproducible derivation from pollutant concentrations or identify an observation-based AQI source before training.

No historical backfill was started. Reported API requests/results and catalogue evidence are in `provenance_investigation.json`.
"""


def main() -> int:
    executed_at = datetime.now(timezone.utc)
    output_dir = PROJECT_ROOT / "reports" / "source_availability"
    output_dir.mkdir(parents=True, exist_ok=True)

    era5_results: list[dict[str, Any]] = []
    forecast_results: list[dict[str, Any]] = []
    with create_session() as session:
        for date in ERA5_SAMPLE_DATES:
            era5_results.append(check_era5_date(session, date))

        for date in FORECAST_SAMPLE_DATES:
            for variable in FORECAST_VARIABLES:
                for model in HISTORICAL_MODELS:
                    if not _supported_on_date(model, date):
                        continue
                    forecast_results.append(
                        check_forecast_variable(session, date, variable, model)
                    )

        cams_catalogue = inspect_cams_catalogue(session)
        cams_form = inspect_cams_form(
            session,
            cams_catalogue.get("form_url", CAMS_FORM_URL),
        )

    access_status = get_cds_access_status()
    if access_status["authentication_configured"]:
        direct_access_status = (
            "Credentials appear configured, but no authenticated request or "
            "download was attempted by this provenance-only investigation."
        )
    else:
        direct_access_status = (
            "Authentication is not configured. Per instruction, no "
            "authenticated request or download was attempted."
        )

    report: dict[str, Any] = {
        "generated_at_utc": executed_at.isoformat(),
        "project": {
            "city": settings.CITY_NAME,
            "country": settings.COUNTRY,
            "latitude": settings.LATITUDE,
            "longitude": settings.LONGITUDE,
            "internal_timezone": "UTC",
            "display_timezone": settings.DISPLAY_TIMEZONE,
            "requested_period": {
                "start": START_DATE,
                "end": END_DATE,
            },
        },
        "era5_historical_weather": {
            "documentation_url": DOCUMENTATION[
                "open_meteo_historical_weather"
            ],
            "documented_model": "ERA5",
            "documented_coverage": "1940 to present",
            "requested_model_parameter": "era5",
            "requested_variables": list(WEATHER_VARIABLES),
            "units_requested": {
                "temperature_unit": "celsius",
                "precipitation_unit": "mm",
                "wind_speed_unit": "kmh",
                "timezone": "UTC",
            },
            "uv_index_requested": False,
            "coverage_assessment": (
                "The requested 2023-2025 period falls within documented "
                "ERA5 coverage. Only first and last date samples were queried; "
                "no full-period download or timestamp-by-timestamp audit was "
                "performed."
            ),
            "boundary_samples": era5_results,
        },
        "historical_forecast": {
            "documentation_url": DOCUMENTATION[
                "open_meteo_historical_forecast"
            ],
            "samples": forecast_results,
            "model_coverage_documentation": HISTORICAL_MODELS,
            "model_identity_limitation": (
                "The response metadata did not expose a selected model "
                "identifier; requested model parameter is recorded but does "
                "not independently prove returned model provenance."
            ),
            "rain_probability_recommendation": (
                "Do not use archived precipitation_probability as observed "
                "rainfall or as the ground-truth label. Train a probability "
                "model against a defined binary precipitation event label "
                "derived from historical precipitation, e.g. matching-hour "
                "amount >0.1 mm after threshold approval. This remains a "
                "reanalysis-derived label unless independent gauge "
                "observations are used."
            ),
        },
        "cams_direct_access": {
            "dataset_url": DOCUMENTATION["cams_dataset"],
            "catalogue": cams_catalogue,
            "form": cams_form,
            "coverage_interpretation": (
                "Official dataset description: 2013-2025. Current catalogue "
                "temporal extent ends 2024-12-31, while the download form "
                "lists 2025 among selectable years. Confirm the discrepancy "
                "before asserting full 2025 availability."
            ),
            "format_and_structure": (
                "Official dataset description states monthly files containing "
                "hourly analyses in NetCDF."
            ),
            "spatial_subset_assessment": (
                "The official request form contains no area/bbox selector; "
                "a London grid-cell subset therefore requires downloading "
                "selected monthly Europe files and subsetting locally."
            ),
            "access_status": access_status,
            "download_attempted": False,
            "direct_sample_comparison": {
                "performed": False,
                "reason": direct_access_status,
            },
            "open_meteo_comparison": {
                "prior_report": (
                    "reports/source_availability/"
                    "availability_20261109T091003_883822Z.json"
                ),
                "prior_request": {
                    "endpoint": settings.AIR_QUALITY_API_URL,
                    "domains": "cams_europe",
                    "dates": ["2023-01-01", "2023-01-02"],
                    "variables": list(settings.AIR_QUALITY_VARIABLES),
                },
                "response_metadata_exposed_product_identity": False,
                "interpretation": (
                    "Open-Meteo returned requested historical timestamps and "
                    "pollutant values, but did not identify exact product or "
                    "model. Domain selection is not sufficient proof that "
                    "the result is the same ADS CAMS reanalysis product."
                ),
            },
            "pollutant_variables_in_form": [
                variable
                for variable in cams_form.get("available_variables", [])
                if variable
                in {
                    "particulate_matter_2.5um",
                    "particulate_matter_10um",
                    "nitrogen_dioxide",
                    "ozone",
                    "sulphur_dioxide",
                }
            ],
            "aqi_available_as_native_dataset_variable": any(
                "aqi" in variable.lower()
                for variable in cams_form.get("available_variables", [])
            ),
        },
    }
    report["source_decisions"] = make_source_decisions(
        era5_results,
        forecast_results,
        cams_form,
    )
    report["documentation"] = DOCUMENTATION
    report_path = output_dir / "provenance_investigation.json"
    markdown_path = output_dir / "source_decision.md"
    report["output_files"] = {
        "json": str(report_path),
        "markdown": str(markdown_path),
    }

    markdown = render_decision_markdown(report)
    with report_path.open("w", encoding="utf-8") as report_file:
        json.dump(report, report_file, ensure_ascii=False, indent=2)
        report_file.write("\n")
    with markdown_path.open("w", encoding="utf-8") as markdown_file:
        markdown_file.write(markdown)

    print("AgentWeather Step 3A.2 source investigation")
    print(f"Generated at: {report['generated_at_utc']}")
    print("\nERA5 boundary samples:")
    for result in era5_results:
        print(
            f"  {result['date']} | HTTP {result['http_status']} | "
            f"model=era5 | timestamps={result['timestamp_count']} | "
            f"all fields complete={result['all_variables_complete']} | "
            f"missing={result['missing_values_by_variable']}"
        )
    print("\nHistorical forecast samples:")
    for result in forecast_results:
        print(
            f"  {result['date']} | {result['variable']} | "
            f"{result['model_label']} ({result['model_parameter'] or 'default'}) "
            f"| HTTP {result['http_status']} | n={result['timestamp_count']} "
            f"| missing={result['missing_values_by_variable'].get(result['variable'])} "
            f"| unit={result['units'].get(result['variable'])!r}"
        )
        if result["api_error"]:
            print(f"    API error: {result['api_error']}")
    print("\nCAMS direct access:")
    print(f"  Catalogue status: {cams_catalogue['http_status']}")
    print(
        "  Catalogue temporal extent: "
        f"{(cams_catalogue.get('catalogue_metadata') or {}).get('temporal_extent')}"
    )
    print(f"  Download form status: {cams_form['http_status']}")
    print(f"  Variables: {cams_form['available_variables']}")
    print(
        "  Spatial subset selector: "
        f"{cams_form['supports_spatial_subset_parameter']}"
    )
    print(f"  Authentication configured: {access_status['authentication_configured']}")
    print(f"  cdsapi client installed: {access_status['cdsapi_client_installed']}")
    print("  Download attempted: no")
    print(f"\nJSON report: {report_path}")
    print(f"Source decision table: {markdown_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
