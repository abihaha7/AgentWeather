
"""Diagnose existing weather Feature View training-dataset versions."""

import sys
import tomllib
from pathlib import Path

# Add the AgentWeather project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import hopsworks
import numpy as np
import pandas as pd

from src.features.training_adapter import (
    assemble_training_data,
    load_training_sources,
)


def main():
    # Read existing Hopsworks credentials without displaying secrets.
    credentials_path = Path.home() / ".hops.toml"
    config = tomllib.loads(
        credentials_path.read_text(encoding="utf-8")
    )["default"]

    # Connect to the existing Hopsworks project.
    project = hopsworks.login(
        host=config["host"].replace("https://", "").replace("http://", ""),
        project=config["project"],
        api_key_value=config["api_key"],
        engine="python",
    )

    try:
        # Retrieve the existing weather Feature View.
        feature_store = project.get_feature_store()
        feature_view = feature_store.get_feature_view(
            "london_weather_training",
            version=1,
        )

        # Assemble the independently validated temperature splits.
        sources = load_training_sources()
        data = assemble_training_data(
            sources,
            "target_temperature_t24_c",
        )

        # Test existing dataset versions against both chronological splits.
        for split_name in ("train", "validation"):
            batch = getattr(data, split_name)

            # Recreate the timestamp spine used for this split.
            spine = pd.DataFrame({
                "timestamp_utc": batch.timestamp_utc.reset_index(drop=True),
                "hour": batch.X["hour"].reset_index(drop=True),
            })

            print(f"\nSPLIT: {split_name}")
            print("EXPECTED ROWS:", len(spine))

            for version in (1, 2, 3):
                try:
                    # Retrieve an existing version; do not create a dataset.
                    features, labels = feature_view.get_training_data(
                        training_dataset_version=version,
                        spine_df=spine,
                        event_time=True,
                        dataframe_type="pandas",
                    )

                    # Compare returned timestamps with expected timestamps.
                    if "timestamp_utc" in features.columns:
                        returned_times = pd.to_datetime(
                            features["timestamp_utc"],
                            utc=True,
                        ).reset_index(drop=True)

                        expected_times = (
                            batch.timestamp_utc.reset_index(drop=True)
                        )

                        timestamp_mismatches = int(
                            returned_times.ne(expected_times).sum()
                        )
                    else:
                        timestamp_mismatches = -1

                    # Compare all approved calendar features.
                    feature_columns = list(batch.X.columns)

                    if (
                        len(features) == len(batch.X)
                        and all(
                            column in features.columns
                            for column in feature_columns
                        )
                    ):
                        differences = np.abs(
                            features[feature_columns].to_numpy(dtype=float)
                            - batch.X[feature_columns].to_numpy(dtype=float)
                        )
                        feature_max_difference = float(differences.max())
                    else:
                        feature_max_difference = float("inf")

                    # Display the retrieval and comparison results.
                    print(
                        "VERSION:", version,
                        "ROWS:", len(features),
                        "LABEL COLUMNS:", list(labels.columns),
                        "TIMESTAMP MISMATCHES:", timestamp_mismatches,
                        "FEATURE MAX DIFF:", feature_max_difference,
                    )

                except Exception as error:
                    # Report an unsuccessful version/spine combination.
                    print(
                        "VERSION:", version,
                        "ERROR:", type(error).__name__,
                        str(error)[:300],
                    )

    finally:
        # Close the Hopsworks connection.
        project = None


if __name__ == "__main__":
    main()
