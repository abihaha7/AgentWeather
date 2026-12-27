
"""Append validated Open-Meteo live snapshots to dedicated Hopsworks groups.

Safety:
- Only connects to the expected AgentWeather Hopsworks project.
- Uses two dedicated offline-only Feature Groups.
- Never modifies the six historical Feature Groups.
- Never overwrites or deletes existing records.
- Validates both schemas before inserting.
- Rejects duplicate primary keys within incoming and persisted data.
- Verifies provenance run linkage before connecting.
- Reports partial failure if the second insert fails.

This module performs no cloud operation when imported.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

import pandas as pd

from config import settings


EXPECTED_PROJECT_NAME = "agentweather_fs26"
EXPECTED_PROJECT_ID = 63645

FEATURE_GROUP_VERSION = 1

RAW_GROUP_NAME = "london_open_meteo_live_raw"
FORECAST_GROUP_NAME = "london_open_meteo_live_forecasts"

RAW_PRIMARY_KEY = [
    "request_id",
    "product",
    "variable",
    "valid_time_utc",
]

FORECAST_PRIMARY_KEY = [
    "run_id",
    "valid_time_utc",
]

RAW_EVENT_TIME = "valid_time_utc"
FORECAST_EVENT_TIME = "valid_time_utc"


RAW_TIMESTAMP_FIELDS = [
    "request_started_at_utc",
    "response_received_at_utc",
    "forecast_origin_utc",
    "valid_time_utc",
    "source_vintage_utc",
    "publication_time_utc",
    "available_at_utc",
    "interval_start_utc",
    "interval_end_utc",
    "validation_completed_at_utc",
]

RAW_STRING_FIELDS = [
    "source",
    "product",
    "request_id",
    "page_id",
    "source_run_id",
    "statistic_type",
    "variable",
    "unit",
    "provider_unit",
    "quality_status",
    "unit_status",
    "data_kind",
]

RAW_FIELDS = {
    "source": "string",
    "product": "string",
    "request_id": "string",
    "page_id": "string",
    "request_started_at_utc": "timestamp",
    "response_received_at_utc": "timestamp",
    "forecast_origin_utc": "timestamp",
    "valid_time_utc": "timestamp",
    "source_run_id": "string",
    "source_vintage_utc": "timestamp",
    "publication_time_utc": "timestamp",
    "available_at_utc": "timestamp",
    "statistic_type": "string",
    "variable": "string",
    "value": "double",
    "unit": "string",
    "provider_unit": "string",
    "quality_status": "string",
    "unit_status": "string",
    "interval_start_utc": "timestamp",
    "interval_end_utc": "timestamp",
    "data_kind": "string",
    "validation_completed_at_utc": "timestamp",
}

FORECAST_TIMESTAMP_FIELDS = [
    "valid_time_utc",
    "valid_time_london",
    "ingested_at_utc",
]

FORECAST_STRING_FIELDS = [
    "run_id",
    "city",
    "country",
    "weather_source",
    "weather_data_kind",
    "air_quality_source",
    "air_quality_data_kind",
]


class PartialLiveWriteError(RuntimeError):
    """Raised when raw insertion succeeds but forecast insertion fails."""


def build_forecast_fields() -> dict[str, str]:
    """Build the processed schema from the approved ingestion settings."""
    fields = {
        "valid_time_utc": "timestamp",
        "valid_time_london": "timestamp",
    }

    for variable in settings.WEATHER_VARIABLES:
        fields[variable] = "double"

    for variable in settings.AIR_QUALITY_VARIABLES:
        if variable in fields:
            raise RuntimeError(
                f"Duplicate live forecast field: {variable}"
            )
        fields[variable] = "double"

    fields.update({
        "run_id": "string",
        "ingested_at_utc": "timestamp",
        "city": "string",
        "country": "string",
        "latitude": "double",
        "longitude": "double",
        "weather_source": "string",
        "weather_data_kind": "string",
        "air_quality_source": "string",
        "air_quality_data_kind": "string",
    })

    return fields


def build_group_schemas() -> dict[str, dict[str, Any]]:
    """Return the two approved live Feature Group definitions."""
    return {
        "raw": {
            "name": RAW_GROUP_NAME,
            "version": FEATURE_GROUP_VERSION,
            "primary_key": RAW_PRIMARY_KEY,
            "event_time": RAW_EVENT_TIME,
            "fields": RAW_FIELDS.copy(),
            "description": (
                "AgentWeather raw Open-Meteo forecast variable records "
                "with request provenance, validation, units, and "
                "forecast-vintage metadata."
            ),
        },
        "forecasts": {
            "name": FORECAST_GROUP_NAME,
            "version": FEATURE_GROUP_VERSION,
            "primary_key": FORECAST_PRIMARY_KEY,
            "event_time": FORECAST_EVENT_TIME,
            "fields": build_forecast_fields(),
            "description": (
                "AgentWeather fused hourly Open-Meteo weather and "
                "air-quality forecast snapshots, preserving each "
                "ingestion run as a separate forecast vintage."
            ),
        },
    }


def validate_schema_definitions() -> None:
    """Fail closed if local live schemas violate their required structure."""
    schemas = build_group_schemas()

    if len(schemas["raw"]["fields"]) != 23:
        raise RuntimeError("Unexpected raw schema field count.")

    if len(schemas["forecasts"]["fields"]) != 31:
        raise RuntimeError("Unexpected forecast schema field count.")

    for key, schema in schemas.items():
        if schema["version"] != 1:
            raise RuntimeError(f"Unexpected {key} group version.")

        if schema["event_time"] not in schema["fields"]:
            raise RuntimeError(
                f"{key} event-time field is absent from its schema."
            )

        for primary_key in schema["primary_key"]:
            if primary_key not in schema["fields"]:
                raise RuntimeError(
                    f"{key} primary-key field is missing: {primary_key}"
                )

    if schemas["raw"]["primary_key"] != RAW_PRIMARY_KEY:
        raise RuntimeError("Unexpected raw primary key.")

    if schemas["forecasts"]["primary_key"] != FORECAST_PRIMARY_KEY:
        raise RuntimeError("Unexpected forecast primary key.")


def _convert_timestamps(
    dataframe: pd.DataFrame,
    columns: list[str],
) -> pd.DataFrame:
    """Convert populated timestamp fields to timezone-aware UTC values."""
    result = dataframe.copy()

    for column in columns:
        if column not in result.columns:
            raise ValueError(f"Missing timestamp column: {column}")

        result[column] = pd.to_datetime(
            result[column],
            utc=True,
            errors="raise",
        )

    return result


def _reject_duplicate_keys(
    dataframe: pd.DataFrame,
    primary_key: list[str],
    group_name: str,
) -> None:
    """Reject incomplete or duplicate primary keys within this batch."""
    if dataframe[primary_key].isna().any().any():
        raise ValueError(
            f"{group_name} batch contains missing primary-key values."
        )

    duplicate_mask = dataframe.duplicated(
        subset=primary_key,
        keep=False,
    )

    if duplicate_mask.any():
        examples = dataframe.loc[
            duplicate_mask,
            primary_key,
        ].head(5).to_dict(orient="records")

        raise ValueError(
            f"{group_name} batch contains duplicate primary keys: "
            f"{examples}"
        )


def prepare_raw_dataframe(
    raw_records: list[dict[str, object]],
) -> pd.DataFrame:
    """Validate and prepare raw provenance records for Hopsworks."""
    if not raw_records:
        raise ValueError("No raw provenance records were supplied.")

    dataframe = pd.DataFrame(raw_records)
    expected_columns = list(RAW_FIELDS)

    if set(dataframe.columns) != set(expected_columns):
        missing = sorted(set(expected_columns) - set(dataframe.columns))
        extra = sorted(set(dataframe.columns) - set(expected_columns))

        raise ValueError(
            f"Raw schema mismatch. Missing={missing}; extra={extra}"
        )

    dataframe = dataframe[expected_columns].copy()

    dataframe = _convert_timestamps(
        dataframe,
        RAW_TIMESTAMP_FIELDS,
    )

    for column in RAW_STRING_FIELDS:
        dataframe[column] = dataframe[column].map(
            lambda value: None if pd.isna(value) else str(value)
        )

    dataframe["value"] = pd.to_numeric(
        dataframe["value"],
        errors="raise",
    ).astype("float64")

    _reject_duplicate_keys(
        dataframe,
        RAW_PRIMARY_KEY,
        RAW_GROUP_NAME,
    )

    return dataframe


def prepare_forecast_dataframe(
    forecasts: pd.DataFrame,
) -> pd.DataFrame:
    """Validate and prepare fused forecast rows for Hopsworks."""
    if not isinstance(forecasts, pd.DataFrame):
        raise TypeError("Forecast input must be a pandas DataFrame.")

    if forecasts.empty:
        raise ValueError("Forecast DataFrame is empty.")

    expected_fields = build_forecast_fields()
    expected_columns = list(expected_fields)

    if set(forecasts.columns) != set(expected_columns):
        missing = sorted(set(expected_columns) - set(forecasts.columns))
        extra = sorted(set(forecasts.columns) - set(expected_columns))

        raise ValueError(
            "Forecast schema mismatch. "
            f"Missing={missing}; extra={extra}"
        )

    dataframe = forecasts[expected_columns].copy()

    dataframe = _convert_timestamps(
        dataframe,
        FORECAST_TIMESTAMP_FIELDS,
    )

    for column in FORECAST_STRING_FIELDS:
        dataframe[column] = dataframe[column].map(
            lambda value: None if pd.isna(value) else str(value)
        )

    numeric_fields = [
        name
        for name, feature_type in expected_fields.items()
        if feature_type == "double"
    ]

    for column in numeric_fields:
        dataframe[column] = pd.to_numeric(
            dataframe[column],
            errors="raise",
        ).astype("float64")

    if dataframe["run_id"].isna().any():
        raise ValueError("Forecast rows contain a missing run_id.")

    if dataframe["valid_time_utc"].isna().any():
        raise ValueError("Forecast rows contain a missing valid timestamp.")

    if dataframe["valid_time_london"].isna().any():
        raise ValueError("Forecast rows contain a missing London timestamp.")

    if not dataframe["weather_data_kind"].eq("forecast").all():
        raise ValueError("Unexpected weather_data_kind in live forecasts.")

    if not dataframe["air_quality_data_kind"].eq("forecast").all():
        raise ValueError(
            "Unexpected air_quality_data_kind in live forecasts."
        )

    _reject_duplicate_keys(
        dataframe,
        FORECAST_PRIMARY_KEY,
        FORECAST_GROUP_NAME,
    )

    return dataframe


def validate_run_linkage(
    prepared_forecasts: pd.DataFrame,
    provenance_run_id: str,
) -> str:
    """Verify that provenance and forecast batches belong to one run."""
    if not isinstance(provenance_run_id, str) or not provenance_run_id.strip():
        raise ValueError("Provenance run ID is empty or invalid.")

    run_ids = prepared_forecasts["run_id"].dropna().astype(str).unique()

    if len(run_ids) != 1:
        raise ValueError(
            "Expected exactly one forecast run ID; "
            f"found {len(run_ids)}."
        )

    forecast_run_id = run_ids[0]

    if forecast_run_id != provenance_run_id:
        raise ValueError(
            "Provenance run ID does not match forecast run ID."
        )

    return forecast_run_id


def connect_hopsworks():
    """Connect using local credentials without printing secrets."""
    import hopsworks

    config_path = Path.home() / ".hops.toml"

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Hopsworks credentials file not found: {config_path}"
        )

    config = tomllib.loads(
        config_path.read_text(encoding="utf-8")
    )

    credentials = config["default"]

    required = ("host", "project", "api_key")
    missing = [
        key for key in required
        if not credentials.get(key)
    ]

    if missing:
        raise RuntimeError(
            f"Missing Hopsworks credential fields: {missing}"
        )

    host = (
        credentials["host"]
        .replace("https://", "")
        .replace("http://", "")
        .rstrip("/")
    )

    return hopsworks.login(
        host=host,
        project=credentials["project"],
        api_key_value=credentials["api_key"],
        engine="python",
    )


def validate_project(project) -> None:
    """Reject connections to any project other than AgentWeather."""
    if project.name != EXPECTED_PROJECT_NAME:
        raise RuntimeError(
            f"Unexpected Hopsworks project: {project.name}"
        )

    if project.id != EXPECTED_PROJECT_ID:
        raise RuntimeError(
            f"Unexpected Hopsworks project ID: {project.id}"
        )


def validate_feature_group(group, schema: dict[str, Any]) -> None:
    """Validate all persisted Feature Group metadata."""
    if group is None:
        raise RuntimeError(
            f"Feature Group not found: {schema['name']}"
        )

    if group.name != schema["name"]:
        raise RuntimeError(
            f"Unexpected Feature Group name: {group.name}"
        )

    if group.version != schema["version"]:
        raise RuntimeError(
            f"Unexpected Feature Group version: {group.version}"
        )

    # Hopsworks may return primary-key columns in a different order.
    if set(group.primary_key) != set(schema["primary_key"]):
        raise RuntimeError(
            f"Primary-key mismatch for {schema['name']}: "
            f"expected {schema['primary_key']}, "
            f"actual {group.primary_key}"
        )

    if group.event_time != schema["event_time"]:
        raise RuntimeError(
            f"Event-time mismatch for {schema['name']}: "
            f"{group.event_time}"
        )

    if group.online_enabled:
        raise RuntimeError(
            f"{schema['name']} must remain offline-only."
        )

    actual_fields = {
        feature.name: feature.type
        for feature in group.features
    }

    if actual_fields != schema["fields"]:
        raise RuntimeError(
            f"Persisted schema mismatch for {schema['name']}.\n"
            f"Expected: {schema['fields']}\n"
            f"Actual: {actual_fields}"
        )

    if group.id is None:
        raise RuntimeError(
            f"{schema['name']} has no backend Feature Group ID."
        )


def ensure_feature_group(feature_store, schema: dict[str, Any]):
    """Retrieve or create a metadata-only offline Feature Group."""
    from hsfs.feature import Feature

    group = feature_store.get_feature_group(
        name=schema["name"],
        version=schema["version"],
    )

    if group is not None:
        validate_feature_group(group, schema)
        return group

    features = [
        Feature(
            name=name,
            type=feature_type,
            primary=name in schema["primary_key"],
            description=f"AgentWeather live field: {name}",
        )
        for name, feature_type in schema["fields"].items()
    ]

    group = feature_store.create_feature_group(
        name=schema["name"],
        version=schema["version"],
        description=schema["description"],
        online_enabled=False,
        time_travel_format="HUDI",
        primary_key=schema["primary_key"],
        event_time=schema["event_time"],
        features=features,
        statistics_config=False,
    )

    group.save()

    persisted = feature_store.get_feature_group(
        name=schema["name"],
        version=schema["version"],
    )

    validate_feature_group(persisted, schema)

    return persisted


def _key_tuples(
    dataframe: pd.DataFrame,
    primary_key: list[str],
) -> set[tuple]:
    """Convert composite key columns into comparable Python tuples."""
    return set(
        dataframe[primary_key].itertuples(
            index=False,
            name=None,
        )
    )


def reject_persisted_duplicate_keys(
    group,
    incoming: pd.DataFrame,
    primary_key: list[str],
    group_name: str,
) -> None:
    """Reject incoming keys already persisted in the incoming time window.

    A Feature Group with no Hudi commits has no committed records to query.
    For groups with commits, read failures deliberately propagate.
    """
    commits = group.commit_details()

    if not isinstance(commits, dict):
        raise TypeError(
            f"{group_name} commit history did not return a dictionary."
        )

    if not commits:
        print(
            f"{group_name} has no Hudi commits; "
            "duplicate-key read is unnecessary."
        )
        return

    event_times = pd.to_datetime(
        incoming["valid_time_utc"],
        utc=True,
        errors="raise",
    )

    if event_times.isna().any():
        raise ValueError(
            f"{group_name} has missing event-time values."
        )

    start_time = event_times.min().to_pydatetime()

    # Exclusive upper bound, one hour beyond the latest incoming event.
    end_time = (
        event_times.max() + pd.Timedelta(hours=1)
    ).to_pydatetime()

    existing = group.select(primary_key).read(
        online=False,
        dataframe_type="pandas",
        start_time=start_time,
        end_time=end_time,
    )

    if not isinstance(existing, pd.DataFrame):
        raise TypeError(
            f"{group_name} existing-key query did not return a DataFrame."
        )

    missing = set(primary_key) - set(existing.columns)

    if missing:
        raise RuntimeError(
            f"{group_name} existing-key query omitted columns: "
            f"{sorted(missing)}"
        )

    if existing.empty:
        return

    existing_keys = _key_tuples(existing, primary_key)
    incoming_keys = _key_tuples(incoming, primary_key)

    duplicates = existing_keys.intersection(incoming_keys)

    if duplicates:
        examples = list(duplicates)[:5]

        raise ValueError(
            f"{group_name} already contains "
            f"{len(duplicates)} incoming primary key(s). "
            f"Examples: {examples}"
        )


def write_live_snapshot(
    forecasts: pd.DataFrame,
    raw_records: list[dict[str, object]],
    provenance_run_id: str,
    project=None,
) -> dict[str, int]:
    """Append one validated ingestion snapshot to the two live groups.

    Both batches are validated and their run linkage checked before
    connecting to Hopsworks.

    Persisted keys are checked before either insert. This is a
    read-before-insert safeguard, not an atomic uniqueness transaction:
    concurrent writers can still race.

    If the raw insert succeeds and the forecast insert fails, the raised
    PartialLiveWriteError explicitly identifies the partial completion.
    """
    validate_schema_definitions()

    prepared_raw = prepare_raw_dataframe(raw_records)
    prepared_forecasts = prepare_forecast_dataframe(forecasts)

    validate_run_linkage(
        prepared_forecasts,
        provenance_run_id,
    )

    request_ids = set(
        prepared_raw["request_id"].dropna().astype(str)
    )

    if not request_ids:
        raise ValueError("Raw records contain no request IDs.")

    if project is None:
        project = connect_hopsworks()

    validate_project(project)

    feature_store = project.get_feature_store()
    schemas = build_group_schemas()

    raw_group = ensure_feature_group(
        feature_store,
        schemas["raw"],
    )

    forecast_group = ensure_feature_group(
        feature_store,
        schemas["forecasts"],
    )

    # Both duplicate checks must pass before either insert begins.
    reject_persisted_duplicate_keys(
        raw_group,
        prepared_raw,
        RAW_PRIMARY_KEY,
        RAW_GROUP_NAME,
    )

    reject_persisted_duplicate_keys(
        forecast_group,
        prepared_forecasts,
        FORECAST_PRIMARY_KEY,
        FORECAST_GROUP_NAME,
    )

    # Insert only. Never request overwrite or upsert behavior.
    raw_group.insert(
        prepared_raw,
        overwrite=False,
        operation="insert",
        wait=True,
    )

    try:
        forecast_group.insert(
            prepared_forecasts,
            overwrite=False,
            operation="insert",
            wait=True,
        )
    except Exception as exc:
        raise PartialLiveWriteError(
            "Raw Feature Group insertion completed successfully, but "
            "forecast Feature Group insertion failed. "
            "Raw records may already be persisted; inspect Hopsworks "
            "before retrying this run. Do not blindly rerun it."
        ) from exc

    return {
        "raw_records_inserted": len(prepared_raw),
        "forecast_records_inserted": len(prepared_forecasts),
    }
