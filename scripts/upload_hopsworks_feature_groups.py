"""Safely prepare and upload AgentWeather Feature Groups to Hopsworks.

Default mode:
    Prepare and validate all six DataFrames without connecting to Hopsworks.

Upload mode:
    Verify existing groups and insert only new or confirmed-empty groups.
    Never overwrite or delete an existing Feature Group.
"""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

import hopsworks
import pandas as pd
import pyarrow as pa
from hsfs.feature import Feature


# Add the project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.features.training_adapter import load_training_sources
from scripts.prepare_hopsworks_feature_groups import (
    prepare_feature_groups,
    print_validation_report,
)


# Keep the Feature Group version fixed for this initial foundation.
FEATURE_GROUP_VERSION = 1

# Use timestamp_utc as the primary key and event-time column.
PRIMARY_KEY = ["timestamp_utc"]
EVENT_TIME = "timestamp_utc"

# Identify the one known metadata-only Feature Group.
# Its previous insert failed before any rows were written.
KNOWN_EMPTY_GROUPS = {
    "london_aqi_historical": 80360,
}


# Describe the purpose of each Feature Group.
GROUP_DESCRIPTIONS = {
    "london_weather_historical": (
        "AgentWeather London historical ERA5 weather observations "
        "and derived features. UTC hourly data. Offline historical "
        "Feature Group."
    ),
    "london_aqi_historical": (
        "AgentWeather London historical CAMS pollutant observations, "
        "EPA US AQI estimates, provenance, and derived features. "
        "UTC hourly data. Offline historical Feature Group."
    ),
    "london_uv_historical": (
        "AgentWeather London historical NASA POWER UV index "
        "observations. UTC hourly data. Offline historical "
        "Feature Group."
    ),
    "london_weather_targets": (
        "AgentWeather London historical weather forecasting targets, "
        "including exact t+24 targets and precipitation event labels. "
        "UTC hourly data. Offline Feature Group."
    ),
    "london_aqi_targets": (
        "AgentWeather London historical US AQI forecasting targets "
        "for horizons t+1 through t+24. UTC hourly data. "
        "Offline Feature Group."
    ),
    "london_uv_targets": (
        "AgentWeather London historical UV forecasting targets "
        "for horizons t+1 through t+24. UTC hourly data. "
        "Offline Feature Group."
    ),
}


# Convert Arrow types to Hopsworks-supported feature types.
def arrow_type_to_hopsworks(arrow_type):
    if pa.types.is_timestamp(arrow_type):
        return "timestamp"

    if pa.types.is_date(arrow_type):
        return "date"

    if pa.types.is_boolean(arrow_type):
        return "boolean"

    if pa.types.is_integer(arrow_type):
        return "bigint"

    if pa.types.is_floating(arrow_type):
        return "double"

    if pa.types.is_string(arrow_type) or pa.types.is_large_string(
        arrow_type
    ):
        return "string"

    if pa.types.is_decimal(arrow_type):
        return f"decimal({arrow_type.precision},{arrow_type.scale})"

    raise TypeError(
        f"Unsupported Arrow feature type: {arrow_type}"
    )


# Build the Hopsworks schema from the prepared pandas DataFrame.
def build_feature_schema(dataframe, group_name):
    try:
        arrow_schema = pa.Schema.from_pandas(
            dataframe,
            preserve_index=False,
        )
    except Exception as exc:
        raise RuntimeError(
            f"Could not derive Arrow schema for {group_name}: {exc}"
        ) from exc

    features = []

    for field in arrow_schema:
        feature_type = arrow_type_to_hopsworks(field.type)

        features.append(
            Feature(
                name=field.name,
                type=feature_type,
                description=(
                    "UTC event timestamp."
                    if field.name == EVENT_TIME
                    else f"AgentWeather {group_name} feature."
                ),
                primary=field.name in PRIMARY_KEY,
            )
        )

    return features


# Convert missing values in string/object columns to real Python None.
# Numeric floating-point NaNs are deliberately preserved.
def prepare_upload_dataframe(dataframe, group_name):
    upload_dataframe = dataframe.copy()

    for column in upload_dataframe.columns:
        column_dtype = upload_dataframe[column].dtype

        is_text_column = (
            pd.api.types.is_object_dtype(column_dtype)
            or pd.api.types.is_string_dtype(column_dtype)
        )

        if not is_text_column:
            continue

        upload_dataframe[column] = (
            upload_dataframe[column]
            .astype(object)
            .where(upload_dataframe[column].notna(), None)
        )

        # Confirm missing text values are represented as Python None.
        remaining_missing = upload_dataframe[column].isna()

        if remaining_missing.any():
            remaining_values = upload_dataframe.loc[
                remaining_missing, column
            ]

            if not all(value is None for value in remaining_values):
                raise RuntimeError(
                    f"{group_name}.{column}: missing text values "
                    "could not be converted to Python None."
                )

    return upload_dataframe


# Print the exact upload plan before any Hopsworks operation.
def print_upload_plan(groups):
    print("\n" + "=" * 75)
    print("HOPSWORKS UPLOAD PLAN")
    print("=" * 75)

    total_features = 0

    for group_name, dataframe in groups.items():
        feature_count = len(dataframe.columns)
        total_features += feature_count

        print(f"\n{group_name}")
        print(f"  Rows: {len(dataframe):,}")
        print(f"  Features: {feature_count}")
        print(f"  Primary key: {PRIMARY_KEY}")
        print(f"  Event time: {EVENT_TIME}")
        print("  Online storage: disabled")

    print("\n" + "-" * 75)
    print(f"Feature Groups: {len(groups)}")
    print(f"Total features: {total_features}")
    print("Existing groups will be verified before any insertion.")
    print("No overwrite or deletion operation is permitted.")
    print("=" * 75)


# Read Hopsworks credentials locally without printing the API key.
def load_credentials():
    config_path = Path.home() / ".hops.toml"

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Hopsworks credentials file not found: {config_path}"
        )

    config = tomllib.loads(
        config_path.read_text(encoding="utf-8")
    )

    if "default" not in config:
        raise RuntimeError(
            "The Hopsworks credentials file has no default profile."
        )

    credentials = config["default"]

    required = ("host", "project", "api_key")
    missing = [
        key for key in required
        if not credentials.get(key)
    ]

    if missing:
        raise RuntimeError(
            f"Hopsworks credentials are missing fields: {missing}"
        )

    return credentials


# Connect using the separate Hopsworks Python environment.
def connect_hopsworks():
    credentials = load_credentials()

    host = credentials["host"].replace(
        "https://", ""
    ).replace("http://", "").rstrip("/")

    project = hopsworks.login(
        host=host,
        project=credentials["project"],
        api_key_value=credentials["api_key"],
        engine="python",
    )

    print(f"\nConnected project: {project.name}")
    print(f"Project ID: {project.id}")

    feature_store = project.get_feature_store()

    print("Feature Store access: OK")

    return project, feature_store


# Retrieve cached statistics without triggering a new computation.
def get_cached_statistics(feature_group):
    return feature_group.get_statistics()


# Count actual NULL sentinels separately from floating-point NaN values.
def count_actual_nulls(series):
    def is_actual_null(value):
        return value is None or value is pd.NA or value is pd.NaT

    return int(series.map(is_actual_null).sum())


# Verify row coverage and materialized statistics.
def verify_materialized_statistics(
    feature_group,
    dataframe,
    group_name,
):
    statistics = get_cached_statistics(feature_group)

    if statistics is None:
        raise RuntimeError(
            f"{group_name}: no cached Feature Group statistics found."
        )

    # Verify the statistics belong to this Feature Group when available.
    statistics_group_id = getattr(
        statistics,
        "feature_group_id",
        None,
    )

    if (
        statistics_group_id is not None
        and feature_group.id is not None
        and statistics_group_id != feature_group.id
    ):
        raise RuntimeError(
            f"{group_name}: statistics belong to another Feature Group."
        )

    # Verify full row coverage.
    row_percentage = getattr(
        statistics,
        "row_percentage",
        None,
    )

    if row_percentage is None or abs(row_percentage - 1.0) > 1e-9:
        raise RuntimeError(
            f"{group_name}: expected 100% row coverage; "
            f"received {row_percentage}."
        )

    # Hopsworks statistics are available for non-primary features.
    descriptive_statistics = getattr(
        statistics,
        "feature_descriptive_statistics",
        None,
    )

    if descriptive_statistics is None:
        raise RuntimeError(
            f"{group_name}: feature descriptive statistics are missing."
        )

    expected_feature_names = (
        set(dataframe.columns) - set(PRIMARY_KEY)
    )

    actual_feature_names = {
        item.feature_name
        for item in descriptive_statistics
    }

    if expected_feature_names != actual_feature_names:
        raise RuntimeError(
            f"{group_name}: statistics feature names do not match. "
            f"Missing: "
            f"{sorted(expected_feature_names - actual_feature_names)}; "
            f"unexpected: "
            f"{sorted(actual_feature_names - expected_feature_names)}."
        )

    # Verify row counts and compare actual NULL counts.
    local_nan_total = 0
    local_null_total = 0

    for item in descriptive_statistics:
        feature_name = item.feature_name
        local_series = dataframe[feature_name]

        expected_count = len(dataframe)
        actual_count = item.count

        if actual_count != expected_count:
            raise RuntimeError(
                f"{group_name}.{feature_name}: expected "
                f"{expected_count} values in statistics, "
                f"received {actual_count}."
            )

        local_nulls = count_actual_nulls(local_series)
        local_null_total += local_nulls

        # IEEE NaN values are distinct from actual NULL sentinels.
        local_nans = int(local_series.isna().sum()) - local_nulls
        local_nan_total += local_nans

        reported_nulls = item.num_null_values

        if reported_nulls != local_nulls:
            raise RuntimeError(
                f"{group_name}.{feature_name}: local actual NULL "
                f"count {local_nulls} does not match Hopsworks "
                f"statistics {reported_nulls}."
            )

    print(
        f"Materialized statistics verified: "
        f"{len(dataframe):,} rows."
    )
    print(f"Local floating-point NaN values: {local_nan_total:,}")
    print(f"Local actual NULL values: {local_null_total:,}")
    print("Actual NULL statistics match the upload DataFrame.")

    return statistics


# Verify that an existing group has the expected metadata.
def verify_existing_schema(
    feature_group,
    dataframe,
    group_name,
):
    expected_columns = set(dataframe.columns)

    # SDK 5.2.5 exposes Feature objects in columns.
    actual_columns = {
        feature.name
        for feature in feature_group.columns
    }

    if expected_columns != actual_columns:
        raise RuntimeError(
            f"{group_name}: existing schema does not match. "
            f"Missing: {sorted(expected_columns - actual_columns)}; "
            f"unexpected: {sorted(actual_columns - expected_columns)}."
        )

    if set(feature_group.primary_key or []) != set(PRIMARY_KEY):
        raise RuntimeError(
            f"{group_name}: primary key does not match."
        )

    if feature_group.event_time != EVENT_TIME:
        raise RuntimeError(
            f"{group_name}: event-time column does not match."
        )

    if feature_group.online_enabled:
        raise RuntimeError(
            f"{group_name}: online storage is enabled unexpectedly."
        )

    print(
        f"Existing schema verified: {len(actual_columns)} features."
    )


# Create or retrieve a Feature Group without replacing existing data.
def create_or_get_group(
    feature_store,
    group_name,
    dataframe,
):
    feature_schema = build_feature_schema(
        dataframe,
        group_name,
    )

    return feature_store.get_or_create_feature_group(
        name=group_name,
        version=FEATURE_GROUP_VERSION,
        description=GROUP_DESCRIPTIONS[group_name],
        primary_key=PRIMARY_KEY,
        event_time=EVENT_TIME,
        online_enabled=False,
        time_travel_format="HUDI",
        features=feature_schema,
    )


# Confirm an existing Feature Group is empty before recovering its insert.
def verify_group_is_empty(feature_group, group_name):
    print(
        f"{group_name}: statistics are unavailable; "
        "checking whether the Feature Group contains any rows."
    )

    try:
        sample = feature_group.read(
            limit=1,
            dataframe_type="pandas",
        )

    except Exception as exc:
        error_message = str(exc)

        # Permit only the previously confirmed metadata-only AQI group.
        known_group_id = KNOWN_EMPTY_GROUPS.get(group_name)

        if (
            known_group_id is not None
            and feature_group.id == known_group_id
            and "No hudi properties found" in error_message
        ):
            print(
                "Confirmed known metadata-only AQI Feature Group: "
                "no Hudi data table was materialized. "
                "Safe to attempt the initial insert."
            )
            return

        raise RuntimeError(
            f"{group_name}: could not safely confirm that the "
            "Feature Group is empty. No insertion attempted. "
            f"Read error: {exc}"
        ) from exc

    if sample is None:
        raise RuntimeError(
            f"{group_name}: the read returned no result. "
            "Cannot confirm that the group is empty; insertion stopped."
        )

    if len(sample) > 0:
        raise RuntimeError(
            f"{group_name}: the Feature Group already contains rows "
            "but has no usable statistics. Insertion stopped to avoid "
            "duplicate data."
        )

    print(
        f"{group_name}: confirmed empty by a successful "
        "one-row read."
    )


# Insert data without overwriting any existing records.
def insert_and_verify(
    feature_store,
    feature_group,
    dataframe,
    group_name,
):
    upload_dataframe = prepare_upload_dataframe(
        dataframe,
        group_name,
    )

    print(
        f"Inserting {len(upload_dataframe):,} rows "
        f"and {len(upload_dataframe.columns)} features."
    )

    feature_group.insert(
        upload_dataframe,
        overwrite=False,
        operation="insert",
        wait=True,
    )

    # Re-fetch the persisted Feature Group after insertion.
    persisted_group = feature_store.get_feature_group(
        name=group_name,
        version=FEATURE_GROUP_VERSION,
    )

    if persisted_group is None or persisted_group.id is None:
        raise RuntimeError(
            f"{group_name}: Feature Group was not found "
            "after insertion."
        )

    print(
        f"Persisted Feature Group ID: {persisted_group.id}"
    )

    # Verify schema and metadata after materialization.
    verify_existing_schema(
        persisted_group,
        dataframe,
        group_name,
    )

    verify_materialized_statistics(
        persisted_group,
        upload_dataframe,
        group_name,
    )

    print("Feature Group uploaded and verified.")

    return persisted_group


# Verify existing groups and insert only new or confirmed-empty groups.
def upload_groups(feature_store, groups):
    uploaded = []
    skipped = []
    recovered = []

    for group_name, dataframe in groups.items():
        print("\n" + "=" * 75)
        print(f"PROCESSING: {group_name}")
        print("=" * 75)

        feature_group = create_or_get_group(
            feature_store,
            group_name,
            dataframe,
        )

        # Check whether the Feature Group already exists in Hopsworks.
        if feature_group.id is not None:
            print(
                f"Existing Feature Group found: ID {feature_group.id}"
            )

            verify_existing_schema(
                feature_group,
                dataframe,
                group_name,
            )

            statistics = get_cached_statistics(feature_group)

            if statistics is not None:
                verify_materialized_statistics(
                    feature_group,
                    dataframe,
                    group_name,
                )

                print("Existing Feature Group verified and skipped.")
                skipped.append(group_name)
                continue

            # Missing statistics do not prove that a group is empty.
            # The special AQI case is allowed only with its known ID.
            verify_group_is_empty(
                feature_group,
                group_name,
            )

            print(
                "Recovering confirmed-empty Feature Group "
                "without overwrite."
            )

            insert_and_verify(
                feature_store,
                feature_group,
                dataframe,
                group_name,
            )

            recovered.append(group_name)
            continue

        # A new lazy Feature Group has no persisted ID.
        print("No existing Feature Group found.")

        insert_and_verify(
            feature_store,
            feature_group,
            dataframe,
            group_name,
        )

        uploaded.append(group_name)

    # Print a final summary of completed operations.
    print("\n" + "=" * 75)
    print("HOPSWORKS UPLOAD SUMMARY")
    print("=" * 75)

    print(f"New groups uploaded: {len(uploaded)}")

    for name in uploaded:
        print(f"  UPLOADED: {name}")

    print(f"\nConfirmed-empty groups recovered: {len(recovered)}")

    for name in recovered:
        print(f"  RECOVERED: {name}")

    print(f"\nExisting groups verified and skipped: {len(skipped)}")

    for name in skipped:
        print(f"  SKIPPED: {name}")

    print("=" * 75)


# Parse command-line options and run the preparation or upload workflow.
def main():
    parser = argparse.ArgumentParser(
        description=(
            "Prepare and safely upload AgentWeather Feature Groups."
        )
    )

    parser.add_argument(
        "--upload",
        action="store_true",
        help="Explicitly upload Feature Groups.",
    )

    args = parser.parse_args()

    print("Loading canonical AgentWeather datasets...")

    sources = load_training_sources()
    groups = prepare_feature_groups(sources)

    print_validation_report(groups)
    print_upload_plan(groups)

    # Default mode is strictly read-only.
    if not args.upload:
        print("\nDRY-RUN COMPLETE.")
        print("No Hopsworks connection was opened.")
        print("No Feature Groups were created or modified.")
        print("Use --upload only after reviewing this report.")
        return

    print("\nExplicit upload mode selected.")

    # Connect only after all local validation has passed.
    _, feature_store = connect_hopsworks()

    upload_groups(feature_store, groups)


if __name__ == "__main__":
    main()