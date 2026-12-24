
"""Compare fixed-window Hopsworks data against local canonical DataFrames.

Read-only: this script never creates, inserts, overwrites, or deletes data.
"""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path

import hopsworks
import numpy as np
import pandas as pd
from pandas.api.types import is_numeric_dtype

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.features.training_adapter import load_training_sources
from scripts.prepare_hopsworks_feature_groups import prepare_feature_groups


EXPECTED_GROUPS = {
    "london_weather_historical": 80358,
    "london_aqi_historical": 80360,
    "london_uv_historical": 79416,
    "london_weather_targets": 79417,
    "london_aqi_targets": 79418,
    "london_uv_targets": 79419,
}

VERSION = 1
START_TIME = pd.Timestamp("2023-01-01T00:00:00Z")
END_TIME = pd.Timestamp("2023-01-03T00:00:00Z")
TIMESTAMP_COLUMN = "timestamp_utc"


def normalize_timestamps(series):
    """Convert timestamps to UTC."""
    return pd.to_datetime(series, utc=True)


def connect_hopsworks():
    """Connect using local credentials without printing the API key."""
    config_path = Path.home() / ".hops.toml"
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    credentials = config["default"]

    host = credentials["host"].replace("https://", "").replace("http://", "")

    project = hopsworks.login(
        host=host,
        project=credentials["project"],
        api_key_value=credentials["api_key"],
        engine="python",
    )

    print(f"Connected project: {project.name}")
    print(f"Project ID: {project.id}")

    return project.get_feature_store()


def normalize_missing(value):
    """Represent scalar missing values consistently."""
    if pd.isna(value):
        return None
    return value


def compare_column(name, local_series, remote_series):
    """Compare values while treating corresponding missing values as equal."""
    local_missing = int(local_series.isna().sum())
    remote_missing = int(remote_series.isna().sum())

    if local_missing != remote_missing:
        raise AssertionError(
            f"{name}: missing-value count differs "
            f"(local={local_missing}, Hopsworks={remote_missing})"
        )

    if is_numeric_dtype(local_series.dtype) and is_numeric_dtype(remote_series.dtype):
        local_values = pd.to_numeric(local_series).to_numpy(dtype=float)
        remote_values = pd.to_numeric(remote_series).to_numpy(dtype=float)

        if not np.allclose(
            local_values,
            remote_values,
            rtol=1e-9,
            atol=1e-12,
            equal_nan=True,
        ):
            differences = np.flatnonzero(
                ~np.isclose(
                    local_values,
                    remote_values,
                    rtol=1e-9,
                    atol=1e-12,
                    equal_nan=True,
                )
            )

            print(f"\nFirst differing positions in {name}:")
            for position in differences[:10]:
                print(
                    f"  Row {position}: "
                    f"local={local_values[position]!r}, "
                    f"Hopsworks={remote_values[position]!r}"
                )

            raise AssertionError(f"{name}: numeric values differ")

    else:
        local_values = [normalize_missing(value) for value in local_series]
        remote_values = [normalize_missing(value) for value in remote_series]

        if local_values != remote_values:
            differences = [
                index
                for index, (left, right) in enumerate(
                    zip(local_values, remote_values)
                )
                if left != right
            ]

            print(f"\nFirst differing positions in {name}:")
            for position in differences[:10]:
                print(
                    f"  Row {position}: "
                    f"local={local_values[position]!r}, "
                    f"Hopsworks={remote_values[position]!r}"
                )

            raise AssertionError(f"{name}: values differ")


def verify_group(feature_store, name, expected_id, local_dataframe):
    """Compare every column in the fixed timestamp window."""
    print("\n" + "=" * 72)
    print(f"VERIFYING: {name}")
    print("=" * 72)

    expected = local_dataframe.copy()
    expected[TIMESTAMP_COLUMN] = normalize_timestamps(
        expected[TIMESTAMP_COLUMN]
    )

    expected = expected.loc[
        (expected[TIMESTAMP_COLUMN] >= START_TIME)
        & (expected[TIMESTAMP_COLUMN] < END_TIME)
    ].copy()

    expected = expected.sort_values(TIMESTAMP_COLUMN).reset_index(drop=True)

    feature_group = feature_store.get_feature_group(
        name=name,
        version=VERSION,
    )

    if feature_group is None:
        raise RuntimeError(f"Feature Group not found: {name}")

    if feature_group.id != expected_id:
        raise RuntimeError(
            f"{name}: expected ID {expected_id}, got {feature_group.id}"
        )

    if feature_group.online_enabled:
        raise RuntimeError(f"{name}: online storage is unexpectedly enabled")

    remote = feature_group.read(
        start_time=START_TIME,
        end_time=END_TIME,
        dataframe_type="pandas",
    )

    if remote is None:
        raise RuntimeError(f"{name}: Hopsworks returned no DataFrame")

    remote[TIMESTAMP_COLUMN] = normalize_timestamps(
        remote[TIMESTAMP_COLUMN]
    )

    remote = remote.sort_values(TIMESTAMP_COLUMN).reset_index(drop=True)

    expected_columns = list(expected.columns)

    if set(remote.columns) != set(expected_columns):
        raise AssertionError(
            f"{name}: column mismatch. "
            f"Local-only: {sorted(set(expected_columns) - set(remote.columns))}; "
            f"Hopsworks-only: {sorted(set(remote.columns) - set(expected_columns))}"
        )

    if len(expected) != len(remote):
        raise AssertionError(
            f"{name}: row count differs "
            f"(local={len(expected)}, Hopsworks={len(remote)})"
        )

    if expected[TIMESTAMP_COLUMN].duplicated().any():
        raise AssertionError(f"{name}: duplicate local timestamps")

    if remote[TIMESTAMP_COLUMN].duplicated().any():
        raise AssertionError(f"{name}: duplicate Hopsworks timestamps")

    # Compare timestamp values rather than pandas Series dtypes.
    local_timestamps = expected[TIMESTAMP_COLUMN].tolist()
    remote_timestamps = remote[TIMESTAMP_COLUMN].tolist()

    if local_timestamps != remote_timestamps:
        print("\nTimestamp values differ.")
        print("Local timestamps:")
        print(expected[TIMESTAMP_COLUMN].head(10).to_string(index=False))
        print("Hopsworks timestamps:")
        print(remote[TIMESTAMP_COLUMN].head(10).to_string(index=False))
        raise AssertionError(f"{name}: timestamps differ")

    for column in expected_columns:
        if column == TIMESTAMP_COLUMN:
            continue

        compare_column(
            column,
            expected[column],
            remote[column],
        )

    print(f"Feature Group ID: {feature_group.id}")
    print(f"Timestamp window: {START_TIME} to {END_TIME}")
    print(f"Rows compared: {len(expected)}")
    print(f"Columns compared: {len(expected_columns)}")
    print("All values and missing-value counts match.")
    print("DATA-INTEGRITY CHECK PASSED")


def main():
    """Prepare local data and perform read-only comparisons."""
    print("Preparing local canonical DataFrames...")

    sources = load_training_sources()
    local_groups = prepare_feature_groups(sources)

    if set(local_groups) != set(EXPECTED_GROUPS):
        raise RuntimeError(
            "Local Feature Group names do not match expected inventory."
        )

    print(f"Comparison window: {START_TIME} to {END_TIME}")

    feature_store = connect_hopsworks()
    passed = []

    for name, expected_id in EXPECTED_GROUPS.items():
        verify_group(
            feature_store,
            name,
            expected_id,
            local_groups[name],
        )
        passed.append(name)

    print("\n" + "=" * 72)
    print("HOPSWORKS DATA-INTEGRITY SUMMARY")
    print("=" * 72)
    print(f"Groups passed: {len(passed)}/{len(EXPECTED_GROUPS)}")

    for name in passed:
        print(f"  PASSED: {name}")

    print("\nAll six groups match their local data in the selected window.")
    print("No Hopsworks data was modified.")


if __name__ == "__main__":
    main()
