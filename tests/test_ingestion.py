"""Tests for weather and air-quality ingestion."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd
import requests

from config import settings
from src.ingestion import run_ingestion as ingestion
from src.ingestion.client import (
    AIR_QUALITY_API_URL,
    WEATHER_API_URL,
    create_session,
    fetch_air_quality_data,
    fetch_weather_data,
)
from src.ingestion.normalize import (
    convert_hourly_response,
    merge_weather_and_air_quality,
)


def weather_payload() -> dict[str, object]:
    return {
        "hourly": {
            "time": ["2026-07-01T10:00", "2026-07-01T11:00"],
            "temperature_2m": [19.0, 20.0],
            "precipitation": [0.0, 0.2],
            "precipitation_probability": [0, 20],
            "relative_humidity_2m": [65, 66],
            "uv_index": [2.0, 3.0],
            "wind_speed_10m": [10.0, 12.0],
            "wind_direction_10m": [350, 5],
        }
    }


def air_quality_payload() -> dict[str, object]:
    return {
        "hourly": {
            "time": ["2026-07-01T11:00", "2026-07-01T12:00"],
            "european_aqi": [32, 35],
            "pm2_5": [6.1, 6.4],
            "pm10": [9.0, 9.2],
            "nitrogen_dioxide": [12.0, 12.2],
            "ozone": [55.0, 56.0],
            "sulphur_dioxide": [1.0, 1.1],
        }
    }


class ClientTests(unittest.TestCase):
    def test_weather_request_uses_configured_location_and_units(self) -> None:
        response = Mock()
        response.json.return_value = weather_payload()
        session = Mock()
        session.get.return_value = response

        payload = fetch_weather_data(session)

        self.assertIn("hourly", payload)
        session.get.assert_called_once()
        args, kwargs = session.get.call_args
        self.assertEqual(args[0], WEATHER_API_URL)
        self.assertEqual(kwargs["params"]["timezone"], "UTC")
        self.assertEqual(kwargs["params"]["forecast_days"], 2)
        self.assertEqual(kwargs["params"]["temperature_unit"], "celsius")
        self.assertEqual(kwargs["params"]["precipitation_unit"], "mm")
        self.assertEqual(kwargs["params"]["wind_speed_unit"], "kmh")
        self.assertEqual(kwargs["params"]["latitude"], settings.LATITUDE)
        self.assertEqual(kwargs["params"]["longitude"], settings.LONGITUDE)
        self.assertEqual(kwargs["timeout"], 30)
        response.raise_for_status.assert_called_once()

    def test_air_quality_request_uses_european_aqi_variables(self) -> None:
        response = Mock()
        response.json.return_value = air_quality_payload()
        session = Mock()
        session.get.return_value = response

        fetch_air_quality_data(session)

        args, kwargs = session.get.call_args
        self.assertEqual(args[0], AIR_QUALITY_API_URL)
        self.assertIn("european_aqi", kwargs["params"]["hourly"])
        self.assertIn("pm2_5", kwargs["params"]["hourly"])

    def test_api_error_response_is_explicit(self) -> None:
        response = Mock()
        response.json.return_value = {"error": True, "reason": "bad request"}
        session = Mock()
        session.get.return_value = response

        with self.assertRaisesRegex(ValueError, "bad request"):
            fetch_weather_data(session)

    def test_retry_adapter_is_configured_for_transient_failures(self) -> None:
        session = create_session()
        try:
            retries = session.get_adapter(WEATHER_API_URL).max_retries
            self.assertEqual(retries.total, 3)
            self.assertEqual(retries.backoff_factor, 1)
            self.assertIn(429, retries.status_forcelist)
        finally:
            session.close()


class NormalizationTests(unittest.TestCase):
    def test_outer_merge_preserves_all_times_and_converts_to_london(self) -> None:
        weather = convert_hourly_response(
            weather_payload(),
            settings.WEATHER_VARIABLES,
            "Weather API",
        )
        air_quality = convert_hourly_response(
            air_quality_payload(),
            settings.AIR_QUALITY_VARIABLES,
            "Air-quality API",
        )

        merged = merge_weather_and_air_quality(weather, air_quality)

        self.assertEqual(len(merged), 3)
        self.assertEqual(
            merged["valid_time_utc"].dt.strftime("%H:%M").tolist(),
            ["10:00", "11:00", "12:00"],
        )
        self.assertEqual(
            merged.loc[0, "valid_time_london"].utcoffset().total_seconds(),
            3600,
        )
        self.assertTrue(pd.isna(merged.loc[0, "european_aqi"]))
        self.assertTrue(pd.isna(merged.loc[2, "temperature_2m"]))
        self.assertEqual(merged.loc[1, "european_aqi"], 32)

    def test_null_values_are_preserved_and_absent_variables_reported(self) -> None:
        payload = {
            "hourly": {
                "time": ["2026-07-01T10:00"],
                "temperature_2m": [None],
            }
        }
        with self.assertLogs("src.ingestion.normalize", level="WARNING"):
            result = convert_hourly_response(
                payload,
                ("temperature_2m", "humidity"),
                "Weather API",
            )
        self.assertTrue(pd.isna(result.loc[0, "temperature_2m"]))
        self.assertTrue(pd.isna(result.loc[0, "humidity"]))

    def test_malformed_or_out_of_range_values_are_rejected(self) -> None:
        malformed = {
            "hourly": {
                "time": ["2026-07-01T10:00"],
                "precipitation_probability": ["not numeric"],
            }
        }
        with self.assertRaisesRegex(ValueError, "non-numeric"):
            convert_hourly_response(
                malformed,
                ("precipitation_probability",),
                "Weather API",
            )

        out_of_range = {
            "hourly": {
                "time": ["2026-07-01T10:00"],
                "relative_humidity_2m": [101],
            }
        }
        with self.assertRaisesRegex(ValueError, "above 100"):
            convert_hourly_response(
                out_of_range,
                ("relative_humidity_2m",),
                "Weather API",
            )

    def test_duplicate_timestamps_are_rejected(self) -> None:
        payload = {
            "hourly": {
                "time": ["2026-07-01T10:00", "2026-07-01T10:00"],
                "temperature_2m": [19.0, 20.0],
            }
        }
        with self.assertRaisesRegex(ValueError, "duplicate timestamps"):
            convert_hourly_response(payload, ("temperature_2m",), "Weather API")


class IngestionPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        root = Path(temporary_directory.name)
        for name, value in (
            ("RAW_DATA_DIR", root / "raw"),
            ("PROCESSED_DATA_DIR", root / "processed"),
            ("SNAPSHOT_FILE", root / "processed" / "london_hourly_snapshots.csv"),
            ("LATEST_FILE", root / "processed" / "latest_london_snapshot.csv"),
            ("LOG_DIR", root / "logs"),
            ("LOG_FILE", root / "logs" / "ingestion.log"),
        ):
            patcher = patch.object(settings, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(self._close_logger_handlers)

    @staticmethod
    def _close_logger_handlers() -> None:
        for handler in ingestion.LOGGER.handlers[:]:
            ingestion.LOGGER.removeHandler(handler)
            handler.close()

    def test_run_saves_raw_latest_and_appended_snapshots(self) -> None:
        with (
            patch.object(ingestion, "fetch_weather_data", return_value=weather_payload()),
            patch.object(
                ingestion,
                "fetch_air_quality_data",
                return_value=air_quality_payload(),
            ),
        ):
            first = ingestion.run_ingestion()
            second = ingestion.run_ingestion()

        snapshot = pd.read_csv(settings.SNAPSHOT_FILE)
        latest = pd.read_csv(settings.LATEST_FILE)
        raw_files = list(settings.RAW_DATA_DIR.glob("london_raw_*.json"))
        self.assertEqual(len(first), 3)
        self.assertEqual(len(second), 3)
        self.assertEqual(len(snapshot), 6)
        self.assertEqual(len(latest), 3)
        self.assertEqual(snapshot["run_id"].nunique(), 2)
        self.assertEqual(len(raw_files), 2)
        self.assertEqual(first["weather_data_kind"].unique().tolist(), ["forecast"])
        self.assertEqual(first["air_quality_data_kind"].unique().tolist(), ["forecast"])
        with raw_files[0].open(encoding="utf-8") as raw_file:
            raw_record = json.load(raw_file)
        self.assertIn("hourly", raw_record["sources"]["weather"]["response"])
        self.assertEqual(
            raw_record["sources"]["weather"]["data_kind"],
            "forecast",
        )

    def test_one_source_failure_keeps_successful_source_and_reports_missing(self) -> None:
        with (
            patch.object(
                ingestion,
                "fetch_weather_data",
                side_effect=requests.ConnectionError("weather offline"),
            ),
            patch.object(
                ingestion,
                "fetch_air_quality_data",
                return_value=air_quality_payload(),
            ),
        ):
            dataframe = ingestion.run_ingestion()

        self.assertEqual(len(dataframe), 2)
        self.assertTrue(dataframe[list(settings.WEATHER_VARIABLES)].isna().all().all())
        self.assertTrue(dataframe["european_aqi"].notna().all())
        raw_files = list(settings.RAW_DATA_DIR.glob("london_raw_*.json"))
        with raw_files[0].open(encoding="utf-8") as raw_file:
            raw_record = json.load(raw_file)
        self.assertEqual(
            raw_record["sources"]["weather"]["error"],
            "weather offline",
        )

    def test_both_source_failures_are_logged_and_raise(self) -> None:
        with (
            patch.object(
                ingestion,
                "fetch_weather_data",
                side_effect=requests.ConnectionError("weather offline"),
            ),
            patch.object(
                ingestion,
                "fetch_air_quality_data",
                side_effect=requests.Timeout("air quality timed out"),
            ),
        ):
            with self.assertRaises(ingestion.IngestionError):
                ingestion.run_ingestion()

        self.assertTrue(settings.LOG_FILE.exists())
        self.assertIn("both source requests failed", settings.LOG_FILE.read_text())
        self.assertEqual(len(list(settings.RAW_DATA_DIR.glob("london_raw_*.json"))), 1)
        self.assertFalse(settings.SNAPSHOT_FILE.exists())

    def test_existing_snapshot_with_different_schema_is_not_appended(self) -> None:
        settings.PROCESSED_DATA_DIR.mkdir(parents=True)
        settings.SNAPSHOT_FILE.write_text("unrelated_column\nkeep this data\n")
        with (
            patch.object(ingestion, "fetch_weather_data", return_value=weather_payload()),
            patch.object(
                ingestion,
                "fetch_air_quality_data",
                return_value=air_quality_payload(),
            ),
        ):
            with self.assertRaisesRegex(ValueError, "different schema"):
                ingestion.run_ingestion()

        self.assertEqual(
            settings.SNAPSHOT_FILE.read_text(),
            "unrelated_column\nkeep this data\n",
        )


if __name__ == "__main__":
    unittest.main()
