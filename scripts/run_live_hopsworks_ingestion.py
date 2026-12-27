
"""Run live Open-Meteo ingestion with optional Hopsworks persistence.

Default behavior is a local dry run.
--create-groups creates or retrieves and validates metadata only.
--write explicitly persists the validated raw and forecast batches.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import pandas as pd

from config import settings
from src.ingestion.run_ingestion import run_ingestion
from src.storage.live_hopsworks_writer import (
    build_group_schemas,
    connect_hopsworks,
    ensure_feature_group,
    prepare_forecast_dataframe,
    prepare_raw_dataframe,
    validate_project,
    write_live_snapshot,
)


LOGGER = logging.getLogger("agentweather.live_hopsworks_ingestion")


def load_matching_provenance(run_id: str) -> tuple[Path, list[dict]]:
    """Load raw records from the provenance file for this exact run."""
    if not run_id:
        raise ValueError("Forecast run ID is empty.")

    path = (
        settings.PROVENANCE_DIR
        / f"{settings.CITY_SLUG}_provenance_v1_{run_id}.json"
    )

    if not path.is_file():
        raise FileNotFoundError(
            f"Matching provenance file does not exist: {path}"
        )

    data = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(data, dict):
        raise ValueError("Provenance file must contain a JSON object.")

    if data.get("run_id") != run_id:
        raise ValueError(
            "Provenance run ID does not match forecast run ID."
        )

    records = data.get("records")

    if not isinstance(records, list) or not records:
        raise ValueError(
            "Provenance file contains no raw source records."
        )

    if not all(isinstance(record, dict) for record in records):
        raise ValueError(
            "Provenance records must all be dictionaries."
        )

    return path, records


def prepare_live_batches(
    forecasts: pd.DataFrame,
    raw_records: list[dict],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate raw records and select the complete common forecast window."""
    if not isinstance(forecasts, pd.DataFrame):
        raise TypeError(
            "Forecast input must be a pandas DataFrame."
        )

    if forecasts.empty:
        raise ValueError(
            "Ingestion returned an empty forecast dataframe."
        )

    if "run_id" not in forecasts.columns:
        raise ValueError(
            "Forecast dataframe has no run_id column."
        )

    run_ids = forecasts["run_id"].dropna().astype(str).unique()

    if len(run_ids) != 1 or not run_ids[0].strip():
        raise ValueError(
            "Expected exactly one non-empty forecast run ID; "
            f"found {len(run_ids)}."
        )

    required_columns = (
        list(settings.WEATHER_VARIABLES)
        + list(settings.AIR_QUALITY_VARIABLES)
    )

    missing_columns = [
        column
        for column in required_columns
        if column not in forecasts.columns
    ]

    if missing_columns:
        raise ValueError(
            "Forecast dataframe is missing required variables: "
            f"{missing_columns}"
        )

    if "valid_time_utc" not in forecasts.columns:
        raise ValueError(
            "Forecast dataframe has no valid_time_utc column."
        )

    if not isinstance(raw_records, list) or not raw_records:
        raise ValueError(
            "No raw provenance records were supplied."
        )

    if not all(
        isinstance(record, dict)
        and record.get("data_kind") == "forecast"
        for record in raw_records
    ):
        raise ValueError(
            "Raw records contain a non-forecast data kind."
        )

    complete_mask = forecasts[required_columns].notna().all(axis=1)
    complete_forecasts = forecasts.loc[complete_mask].copy()

    if len(complete_forecasts) != 24:
        raise ValueError(
            "Expected exactly 24 complete combined forecast rows; "
            f"found {len(complete_forecasts)}."
        )

    complete_forecasts = complete_forecasts.sort_values(
        "valid_time_utc"
    ).reset_index(drop=True)

    timestamps = pd.to_datetime(
        complete_forecasts["valid_time_utc"],
        utc=True,
        errors="raise",
    )

    if timestamps.isna().any():
        raise ValueError(
            "Complete forecast contains missing timestamps."
        )

    if timestamps.duplicated().any():
        raise ValueError(
            "Complete forecast contains duplicate timestamps."
        )

    if not timestamps.diff().dropna().eq(
        pd.Timedelta(hours=1)
    ).all():
        raise ValueError(
            "Complete forecast timestamps are not consecutive hourly values."
        )

    prepared_raw = prepare_raw_dataframe(raw_records)
    prepared_forecasts = prepare_forecast_dataframe(
        complete_forecasts
    )

    return prepared_raw, prepared_forecasts


def create_live_feature_groups() -> dict[str, int]:
    """Create or retrieve and validate metadata without inserting records."""
    project = connect_hopsworks()
    validate_project(project)

    feature_store = project.get_feature_store()
    schemas = build_group_schemas()

    created_groups = {}

    for key in ("raw", "forecasts"):
        schema = schemas[key]
        group = ensure_feature_group(feature_store, schema)

        created_groups[schema["name"]] = group.id

    return created_groups


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run live ingestion with optional Hopsworks persistence."
        )
    )

    mode = parser.add_mutually_exclusive_group()

    mode.add_argument(
        "--create-groups",
        action="store_true",
        help=(
            "Create or retrieve and validate the two live Feature Groups "
            "without inserting data."
        ),
    )

    mode.add_argument(
        "--write",
        action="store_true",
        help="Explicitly write validated batches to Hopsworks.",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(message)s",
    )

    LOGGER.info("Starting live ingestion integration.")

    forecasts = run_ingestion()

    if not isinstance(forecasts, pd.DataFrame) or forecasts.empty:
        raise ValueError(
            "Live ingestion returned no forecast rows."
        )

    if "run_id" not in forecasts.columns:
        raise ValueError(
            "Live ingestion output has no run_id column."
        )

    run_ids = forecasts["run_id"].dropna().astype(str).unique()

    if len(run_ids) != 1 or not run_ids[0].strip():
        raise ValueError(
            "Live ingestion must return exactly one non-empty run ID."
        )

    run_id = run_ids[0]

    provenance_path, raw_records = load_matching_provenance(run_id)

    prepared_raw, prepared_forecasts = prepare_live_batches(
        forecasts,
        raw_records,
    )

    print("\nLive ingestion integration validation: PASSED")
    print("Run ID:", run_id)
    print("Provenance file:", provenance_path)
    print("Raw records:", len(prepared_raw))
    print("Raw columns:", len(prepared_raw.columns))
    print("Processed forecast rows:", len(prepared_forecasts))
    print("Processed forecast columns:", len(prepared_forecasts.columns))
    print(
        "Forecast window:",
        prepared_forecasts["valid_time_utc"].min(),
        "to",
        prepared_forecasts["valid_time_utc"].max(),
    )

    if args.create_groups:
        print("\nMetadata-only Feature Group creation requested.")

        created_groups = create_live_feature_groups()

        print("\nHopsworks Feature Groups verified:")
        for name, group_id in created_groups.items():
            print(f"{name}: ID {group_id}")

        print("No raw or forecast records were inserted.")
        return 0

    if not args.write:
        print("\nDRY RUN: Hopsworks was not contacted or modified.")
        print("Validation completed successfully.")
        return 0

    print("\nExplicit Hopsworks write requested.")

    result = write_live_snapshot(
        forecasts=prepared_forecasts,
        raw_records=raw_records,
        provenance_run_id=run_id,
    )

    print("\nHopsworks write result:")
    print("Raw records inserted:", result["raw_records_inserted"])
    print(
        "Processed forecast records inserted:",
        result["forecast_records_inserted"],
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
