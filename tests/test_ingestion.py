"""Tests for weather and air-quality ingestion."""

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd
import requests

from config import settings
from src.ingestion import run_ingestion as ingestion
from src.ingestion.client import (
    AIR_QUALITY_API_URL,
    WEATHER_API_URL,
    ResponsePage,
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
        "utc_offset_seconds": 0,
        "hourly_units": {"time": "iso8601", **{key: ingestion.UNIT_SPECS[key] for key in settings.WEATHER_VARIABLES}},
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


def operational_weather_payload(first_hour: str = "2026-07-01T10:00") -> dict[str, object]:
    payload = weather_payload()
    hourly = payload["hourly"]
    hourly["time"] = pd.date_range(first_hour, periods=24, freq="h").strftime("%Y-%m-%dT%H:%M").tolist()
    for variable in settings.WEATHER_VARIABLES:
        hourly[variable] = hourly[variable] + [hourly[variable][-1]] * 22
    return payload


def air_quality_payload() -> dict[str, object]:
    return {
        "utc_offset_seconds": 0,
        "hourly_units": {"time": "iso8601", **{key: ingestion.UNIT_SPECS[key] for key in settings.AIR_QUALITY_VARIABLES}},
        "hourly": {
            "time": ["2026-07-01T11:00", "2026-07-01T12:00"],
            "european_aqi": [32, 35],
            "us_aqi": [28, 31],
            "pm2_5": [6.1, 6.4],
            "pm10": [9.0, 9.2],
            "nitrogen_dioxide": [12.0, 12.2],
            "ozone": [55.0, 56.0],
            "sulphur_dioxide": [1.0, 1.1],
            "carbon_monoxide": [200.0, 210.0],
            "carbon_dioxide": [420.0, 421.0],
            "ammonia": [0.2, 0.3],
            "methane": [1900.0, 1901.0],
            "dust": [1.5, 1.7],
        }
    }


def response_page(payload: dict[str, object], name: str) -> ResponsePage:
    if name == "weather":
        now = pd.Timestamp(payload["hourly"]["time"][0], tz="UTC").to_pydatetime() - timedelta(hours=1)
        now += timedelta(minutes=59)
    else:
        now = datetime.now(timezone.utc)
    return ResponsePage(name, now - timedelta(seconds=2), now - timedelta(seconds=1), payload)


class ClientTests(unittest.TestCase):
    def test_weather_request_uses_configured_location_and_units(self) -> None:
        response = Mock()
        response.status_code = 200
        response.json.return_value = weather_payload()
        session = Mock()
        session.get.return_value = response

        payload = fetch_weather_data(session)

        self.assertIn("hourly", payload.payload)
        session.get.assert_called_once()
        args, kwargs = session.get.call_args
        self.assertEqual(args[0], WEATHER_API_URL)
        self.assertEqual(kwargs["params"]["timezone"], "UTC")
        self.assertNotIn("forecast_days", kwargs["params"])
        self.assertEqual(kwargs["params"]["temperature_unit"], "celsius")
        self.assertEqual(kwargs["params"]["precipitation_unit"], "mm")
        self.assertEqual(kwargs["params"]["wind_speed_unit"], "kmh")
        self.assertEqual(kwargs["params"]["latitude"], settings.LATITUDE)
        self.assertEqual(kwargs["params"]["longitude"], settings.LONGITUDE)
        self.assertEqual(kwargs["params"]["hourly"].split(","), list(settings.WEATHER_VARIABLES))
        self.assertEqual(kwargs["timeout"], 30)
        response.raise_for_status.assert_called_once()

    def test_weather_request_bounds_and_recorded_start_use_same_clock(self) -> None:
        response = Mock(status_code=200)
        response.json.return_value = weather_payload()
        session = Mock()
        session.get.return_value = response
        for start, first, last in (
            (datetime(2026, 12, 16, 16, 53, tzinfo=timezone.utc), "2026-12-16T17:00", "2026-12-17T16:00"),
            (datetime(2026, 12, 16, 16, 0, tzinfo=timezone.utc), "2026-12-16T17:00", "2026-12-17T16:00"),
            (datetime(2026, 12, 16, 23, 59, tzinfo=timezone.utc), "2026-12-17T00:00", "2026-12-17T23:00"),
        ):
            with self.subTest(start=start):
                with patch("src.ingestion.client.utc_now", side_effect=[start, start + timedelta(seconds=2)]) as clock:
                    page = fetch_weather_data(
                        session, forecast_origin_utc=datetime(2026, 12, 16, tzinfo=timezone.utc)
                    )
                params = session.get.call_args.kwargs["params"]
                self.assertEqual(params["start_hour"], first)
                self.assertEqual(params["end_hour"], last)
                self.assertEqual(page.request_started_at_utc, start)
                self.assertEqual(page.response_received_at_utc, start + timedelta(seconds=2))
                self.assertEqual(clock.call_count, 2)
                self.assertNotIn("forecast_days", params)
                self.assertNotIn("start_date", params)
                self.assertNotIn("end_date", params)

    def test_air_quality_request_uses_separately_named_aqi_variables(self) -> None:
        response = Mock()
        response.status_code = 200
        response.json.return_value = air_quality_payload()
        session = Mock()
        session.get.return_value = response

        fetch_air_quality_data(session)

        args, kwargs = session.get.call_args
        self.assertEqual(args[0], AIR_QUALITY_API_URL)
        self.assertEqual(kwargs["params"]["forecast_days"], 2)
        requested_variables = kwargs["params"]["hourly"].split(",")
        self.assertIn("european_aqi", requested_variables)
        self.assertIn("us_aqi", requested_variables)
        self.assertIn("pm2_5", kwargs["params"]["hourly"])
        for variable in ("carbon_monoxide", "carbon_dioxide", "ammonia", "methane", "dust"):
            self.assertIn(variable, kwargs["params"]["hourly"])

    def test_api_error_response_is_explicit(self) -> None:
        response = Mock()
        response.status_code = 200
        response.json.return_value = {"error": True, "reason": "bad request"}
        session = Mock()
        session.get.return_value = response

        with self.assertRaisesRegex(ValueError, "bad request"):
            fetch_weather_data(session)

    def test_session_has_no_hidden_retries(self) -> None:
        session = create_session()
        try:
            retries = session.get_adapter(WEATHER_API_URL).max_retries
            self.assertEqual(retries.total, 0)
        finally:
            session.close()

    def test_response_page_rejects_non_utc_or_naive_timestamps(self) -> None:
        now = datetime.now(timezone.utc)
        for timestamp in (now.replace(tzinfo=None), now.astimezone(timezone(timedelta(hours=1))), pd.NaT):
            with self.subTest(timestamp=timestamp):
                with self.assertRaises(ValueError):
                    ResponsePage("page", timestamp, now, {})
                with self.assertRaises(ValueError):
                    ResponsePage("page", now, timestamp, {})


class NormalizationTests(unittest.TestCase):
    def test_uv_numeric_validation_preserves_null_and_finite_values(self) -> None:
        payload = {"hourly": {
            "time": ["2026-07-01T10:00", "2026-07-01T11:00", "2026-07-01T12:00"],
            "uv_index": [None, 0, 1234.5],
        }}
        frame = convert_hourly_response(payload, ("uv_index",), "weather")
        self.assertTrue(pd.isna(frame.loc[0, "uv_index"]))
        self.assertEqual(frame["uv_index"].iloc[1:].tolist(), [0, 1234.5])
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                payload["hourly"]["uv_index"][1] = value
                with self.assertRaisesRegex(ValueError, "non-finite"):
                    convert_hourly_response(payload, ("uv_index",), "weather")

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
        self.assertTrue(pd.isna(merged.loc[0, "us_aqi"]))
        self.assertTrue(pd.isna(merged.loc[2, "temperature_2m"]))
        self.assertEqual(merged.loc[1, "european_aqi"], 32)
        self.assertEqual(merged.loc[1, "us_aqi"], 28)
        self.assertEqual(merged.loc[1, "uv_index"], 3.0)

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
        non_finite = {"hourly": {"time": ["2026-07-01T10:00"], "temperature_2m": [float("inf")]}}
        with self.assertRaisesRegex(ValueError, "non-finite"):
            convert_hourly_response(non_finite, ("temperature_2m",), "Weather API")

    def test_us_aqi_preserves_finite_nonnegative_values_and_missing_values(self) -> None:
        payload = {
            "hourly": {
                "time": [f"2026-07-01T{hour:02d}:00" for hour in range(10, 15)],
                "us_aqi": [None, 0, 500, 501, 1234.5],
            }
        }
        result = convert_hourly_response(payload, ("us_aqi",), "Air-quality API")
        self.assertTrue(pd.isna(result.loc[0, "us_aqi"]))
        self.assertEqual(result["us_aqi"].iloc[1:].tolist(), [0, 500, 501, 1234.5])

        for value, message in (
            (-1, "below 0"), ("not numeric", "non-numeric"), (True, "boolean"),
            (float("nan"), "non-finite"), (float("inf"), "non-finite"),
            (float("-inf"), "non-finite"),
        ):
            with self.subTest(value=value):
                invalid = {
                    "hourly": {
                        "time": ["2026-07-01T10:00"],
                        "us_aqi": [value],
                    }
                }
                with self.assertRaisesRegex(ValueError, message):
                    convert_hourly_response(invalid, ("us_aqi",), "Air-quality API")

    def test_duplicate_timestamps_are_rejected(self) -> None:
        payload = {
            "hourly": {
                "time": ["2026-07-01T10:00", "2026-07-01T10:00"],
                "temperature_2m": [19.0, 20.0],
            }
        }
        with self.assertRaisesRegex(ValueError, "duplicate timestamps"):
            convert_hourly_response(payload, ("temperature_2m",), "Weather API")

    def test_invalid_or_non_hourly_valid_times_are_rejected(self) -> None:
        for timestamp in (None, pd.NaT, "NaT", "", "invalid", 0, "20260701",
                          "2026-07-01T10:13", "2026-07-01T10:00:01",
                          "2026-07-01T10:00:00+01:00"):
            with self.subTest(timestamp=timestamp):
                payload = {"hourly": {"time": [timestamp], "temperature_2m": [19]}}
                with self.assertRaises(ValueError):
                    convert_hourly_response(payload, ("temperature_2m",), "Weather API")

    def test_physical_ranges_and_boolean_values_are_rejected(self) -> None:
        for variable, value in (
            ("relative_humidity_2m", 9999), ("temperature_2m", -274),
            ("precipitation", -1), ("precipitation_probability", 101),
            ("uv_index", -1), ("wind_speed_10m", -1),
            ("wind_direction_10m", 361), ("pm2_5", -1), ("ozone", -1),
            ("relative_humidity_2m", True),
        ):
            with self.subTest(variable=variable, value=value):
                payload = {"hourly": {"time": ["2026-07-01T10:00"], variable: [value]}}
                with self.assertRaises(ValueError):
                    convert_hourly_response(payload, (variable,), "API")


class IngestionPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        root = Path(temporary_directory.name)
        for name, value in (
            ("RAW_DATA_DIR", root / "raw"),
            ("PROCESSED_DATA_DIR", root / "processed"),
            ("PROVENANCE_DIR", root / "processed" / "open_meteo_provenance_v1"),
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

    def test_unknown_interval_semantics_and_confirmed_precipitation_interval(self) -> None:
        variables = ("temperature_2m", "precipitation", "precipitation_probability", "uv_index")
        page = response_page(operational_weather_payload(), "weather")
        frame = ingestion.convert_hourly_response(page.payload, variables, "weather")
        with patch.object(ingestion, "utc_now", return_value=page.response_received_at_utc):
            records, _ = ingestion._records_for_page("weather", page, frame, variables, None)
        first = {record["variable"]: record for record in records[:len(variables)]}
        for variable in ("temperature_2m", "precipitation_probability", "uv_index"):
            self.assertIsNone(first[variable]["statistic_type"])
            self.assertIsNone(first[variable]["interval_start_utc"])
            self.assertIsNone(first[variable]["interval_end_utc"])
        precipitation = first["precipitation"]
        end = pd.Timestamp(precipitation["valid_time_utc"])
        self.assertEqual(precipitation["statistic_type"], "hourly_accumulation")
        self.assertEqual(pd.Timestamp(precipitation["interval_start_utc"]), end - pd.Timedelta(hours=1))
        self.assertEqual(pd.Timestamp(precipitation["interval_end_utc"]), end)

    def test_weather_window_crosses_midnight_with_unknown_uv_intervals(self) -> None:
        origin = datetime(2026, 7, 1, 23, tzinfo=timezone.utc)
        weather = operational_weather_payload("2026-07-02T00:00")
        weather["hourly"]["uv_index"][0] = None
        weather["hourly"]["uv_index"][1] = 15.5
        with (
            patch.object(ingestion, "fetch_weather_data", return_value=response_page(weather, "weather")) as fetch,
            patch.object(ingestion, "fetch_air_quality_data", return_value=response_page(air_quality_payload(), "air")),
        ):
            frame = ingestion.run_ingestion(forecast_origin_utc=origin)
        fetch.assert_called_once()
        self.assertEqual(fetch.call_args.kwargs["forecast_origin_utc"], origin)
        times = pd.date_range(origin + timedelta(hours=1), periods=24, freq="h")
        selected = frame.set_index("valid_time_utc").loc[times]
        self.assertTrue(pd.isna(selected["uv_index"].iloc[0]))
        self.assertEqual(selected["uv_index"].iloc[1], 15.5)
        output = json.loads(next(settings.PROVENANCE_DIR.glob("*.json")).read_text(encoding="utf-8"))
        records = [r for r in output["records"] if r["product"] == "weather" and r["variable"] == "uv_index"]
        self.assertEqual(len(records), 24)
        self.assertEqual(records[0]["quality_status"], "missing")
        self.assertIsNone(records[0]["value"])
        self.assertEqual(records[1]["quality_status"], "valid")
        self.assertEqual(records[1]["value"], 15.5)
        for record in records:
            self.assertIsNone(record["interval_start_utc"])
            self.assertIsNone(record["interval_end_utc"])
            self.assertIsNone(record["statistic_type"])

    def test_weather_missing_required_hour_fails_with_provenance(self) -> None:
        origin = datetime(2026, 7, 1, 23, tzinfo=timezone.utc)
        for index in (0, 12, 23):
            with self.subTest(index=index):
                weather = operational_weather_payload("2026-07-02T00:00")
                missing = weather["hourly"]["time"][index]
                for values in weather["hourly"].values():
                    del values[index]
                start = origin + timedelta(minutes=30)
                page = ResponsePage("weather", start, start + timedelta(seconds=1), weather)
                before = set(settings.PROVENANCE_DIR.glob("*.json"))
                with patch.object(ingestion, "fetch_weather_data", return_value=page):
                    with self.assertRaisesRegex(ValueError, "missing required forecast hours"):
                        ingestion.run_ingestion(forecast_origin_utc=origin)
                path = (set(settings.PROVENANCE_DIR.glob("*.json")) - before).pop()
                source = json.loads(path.read_text(encoding="utf-8"))["sources"]["weather"]
                self.assertIn(missing, source["error"])
                self.assertEqual(source["status"], "failed")
                self.assertIsNone(source["validation_completed_at_utc"])

    def test_unknown_origin_uses_request_start_not_first_returned_hour(self) -> None:
        start = datetime(2026, 7, 1, 23, 45, tzinfo=timezone.utc)
        weather = operational_weather_payload("2026-07-02T01:00")
        page = ResponsePage("weather", start, start + timedelta(seconds=1), weather)
        with patch.object(ingestion, "fetch_weather_data", return_value=page):
            with self.assertRaisesRegex(ValueError, "2026-07-02T00:00:00"):
                ingestion.run_ingestion()
        output = json.loads(next(settings.PROVENANCE_DIR.glob("*.json")).read_text(encoding="utf-8"))
        self.assertIsNone(output["forecast_origin_utc"])
        self.assertEqual(output["sources"]["weather"]["status"], "failed")

    def test_invalid_uv_is_not_recorded_as_missing(self) -> None:
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                weather = operational_weather_payload()
                weather["hourly"]["uv_index"][0] = value
                before = set(settings.PROVENANCE_DIR.glob("*.json"))
                with patch.object(ingestion, "fetch_weather_data", return_value=response_page(weather, "weather")):
                    with self.assertRaisesRegex(ValueError, "uv_index contains non-finite"):
                        ingestion.run_ingestion()
                path = (set(settings.PROVENANCE_DIR.glob("*.json")) - before).pop()
                output = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(output["sources"]["weather"]["status"], "failed")
                self.assertIn("non-finite", output["sources"]["weather"]["error"])
                self.assertIsNotNone(output["sources"]["weather"]["response_nonstandard_json"])
                self.assertEqual(output["records"], [])

    def test_non_hourly_explicit_origin_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "UTC hour"):
            ingestion.run_ingestion(datetime(2026, 7, 1, 9, 30, tzinfo=timezone.utc))

    def test_us_aqi_above_500_is_preserved_in_output_and_provenance(self) -> None:
        air = air_quality_payload()
        air["hourly"]["us_aqi"] = [501, 1234.5]
        with (
            patch.object(ingestion, "fetch_weather_data", return_value=response_page(operational_weather_payload(), "weather")),
            patch.object(ingestion, "fetch_air_quality_data", return_value=response_page(air, "air")),
        ):
            dataframe = ingestion.run_ingestion()
        output = json.loads(next(settings.PROVENANCE_DIR.glob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual(dataframe["us_aqi"].dropna().tolist(), [501, 1234.5])
        self.assertEqual(output["sources"]["air_quality"]["response"]["hourly"]["us_aqi"], [501, 1234.5])
        records = [r for r in output["records"] if r["variable"] == "us_aqi"]
        self.assertEqual([r["value"] for r in records], [501, 1234.5])
        self.assertTrue(all(r["quality_status"] == "valid" for r in records))

    def test_run_saves_versioned_records_and_preserves_old_snapshots(self) -> None:
        settings.PROCESSED_DATA_DIR.mkdir(parents=True)
        settings.SNAPSHOT_FILE.write_bytes(b"old appended snapshot\n")
        settings.LATEST_FILE.write_bytes(b"old latest snapshot\n")
        with (
            patch.object(ingestion, "fetch_weather_data", return_value=response_page(operational_weather_payload(), "weather")),
            patch.object(
                ingestion,
                "fetch_air_quality_data",
                return_value=response_page(air_quality_payload(), "air"),
            ),
        ):
            first = ingestion.run_ingestion()
            second = ingestion.run_ingestion()

        raw_files = list(settings.PROVENANCE_DIR.glob("london_provenance_v1_*.json"))
        self.assertEqual(len(first), 24)
        self.assertEqual(len(second), 24)
        self.assertEqual(settings.SNAPSHOT_FILE.read_bytes(), b"old appended snapshot\n")
        self.assertEqual(settings.LATEST_FILE.read_bytes(), b"old latest snapshot\n")
        self.assertEqual(len(raw_files), 2)
        self.assertEqual(first["weather_data_kind"].unique().tolist(), ["forecast"])
        self.assertEqual(first["air_quality_data_kind"].unique().tolist(), ["forecast"])
        with raw_files[0].open(encoding="utf-8") as raw_file:
            raw_record = json.load(raw_file)
        self.assertIn("hourly", raw_record["sources"]["weather"]["response"])
        self.assertEqual(len(raw_record["records"]), 24 * len(settings.WEATHER_VARIABLES) + 2 * len(settings.AIR_QUALITY_VARIABLES))
        weather = next(r for r in raw_record["records"] if r["variable"] == "uv_index")
        air = next(r for r in raw_record["records"] if r["variable"] == "european_aqi")
        us_air = next(r for r in raw_record["records"] if r["variable"] == "us_aqi")
        self.assertEqual(weather["data_kind"], "forecast")
        self.assertEqual(weather["unit"], "index")
        self.assertIsNone(weather["source_run_id"])
        self.assertIsNone(weather["forecast_origin_utc"])
        self.assertIsNone(weather["publication_time_utc"])
        self.assertEqual(weather["quality_status"], "valid")
        self.assertIsNone(weather["interval_start_utc"])
        self.assertIsNone(weather["interval_end_utc"])
        self.assertIsNone(air["interval_start_utc"])
        self.assertIsNone(air["interval_end_utc"])
        self.assertIsNone(air["statistic_type"])
        self.assertEqual(us_air["value"], 28.0)
        self.assertEqual(us_air["unit"], "USAQI")
        self.assertEqual(us_air["quality_status"], "valid")
        self.assertNotEqual(weather["request_id"], air["request_id"])
        for item in (weather, air):
            self.assertLessEqual(pd.Timestamp(item["request_started_at_utc"]), pd.Timestamp(item["response_received_at_utc"]))
            self.assertLessEqual(pd.Timestamp(item["response_received_at_utc"]), pd.Timestamp(item["validation_completed_at_utc"]))
            self.assertEqual(pd.Timestamp(item["validation_completed_at_utc"]).utcoffset(), timedelta(0))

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
                return_value=response_page(air_quality_payload(), "air"),
            ),
        ):
            dataframe = ingestion.run_ingestion()

        self.assertEqual(len(dataframe), 2)
        self.assertTrue(dataframe[list(settings.WEATHER_VARIABLES)].isna().all().all())
        self.assertTrue(dataframe["european_aqi"].notna().all())
        raw_files = list(settings.PROVENANCE_DIR.glob("london_provenance_v1_*.json"))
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
        self.assertEqual(len(list(settings.PROVENANCE_DIR.glob("london_provenance_v1_*.json"))), 1)
        self.assertFalse(settings.SNAPSHOT_FILE.exists())

    def test_unknown_units_are_marked_invalid_and_origin_is_explicit(self) -> None:
        payload = operational_weather_payload()
        payload["hourly_units"]["temperature_2m"] = "F"
        origin = datetime(2026, 7, 1, 8, tzinfo=timezone.utc)
        with (
            patch.object(ingestion, "fetch_weather_data", return_value=response_page(payload, "weather")),
            patch.object(
                ingestion,
                "fetch_air_quality_data",
                return_value=response_page(air_quality_payload(), "air"),
            ),
        ):
            dataframe = ingestion.run_ingestion(forecast_origin_utc=origin)
        path = next(settings.PROVENANCE_DIR.glob("*.json"))
        output = json.loads(path.read_text(encoding="utf-8"))
        record = next(r for r in output["records"] if r["variable"] == "temperature_2m")
        self.assertEqual(record["quality_status"], "invalid_unit")
        self.assertTrue(dataframe["temperature_2m"].isna().all())
        self.assertEqual(pd.Timestamp(record["forecast_origin_utc"]), origin)

    def test_mocked_weather_and_pollutants_preserve_missingness_and_coverage(self) -> None:
        weather = operational_weather_payload()
        air = air_quality_payload()
        weather["hourly"]["uv_index"][0] = None
        air["hourly"]["us_aqi"][0] = None
        air["hourly"]["pm2_5"][0] = None
        del air["hourly"]["ammonia"]
        del air["hourly_units"]["ammonia"]
        with (
            patch.object(ingestion, "fetch_weather_data", return_value=response_page(weather, "weather")),
            patch.object(ingestion, "fetch_air_quality_data", return_value=response_page(air, "air")),
        ):
            dataframe = ingestion.run_ingestion()
        output = json.loads(next(settings.PROVENANCE_DIR.glob("*.json")).read_text(encoding="utf-8"))
        self.assertTrue(pd.isna(dataframe.loc[0, "uv_index"]))
        self.assertTrue(pd.isna(dataframe.loc[1, "pm2_5"]))
        self.assertTrue(pd.isna(dataframe.loc[1, "us_aqi"]))
        self.assertEqual(dataframe.loc[2, "us_aqi"], 31)
        self.assertEqual(output["sources"]["air_quality"]["response"], air)
        self.assertIsNone(output["sources"]["weather"]["publication_time_utc"])
        self.assertEqual(output["sources"]["air_quality"]["coverage"]["pm2_5"], {
            "valid": 1, "missing": 1, "invalid_unit": 0
        })
        self.assertEqual(output["sources"]["air_quality"]["coverage"]["us_aqi"], {
            "valid": 1, "missing": 1, "invalid_unit": 0
        })
        ammonia = [r for r in output["records"] if r["variable"] == "ammonia"]
        self.assertTrue(all(r["value"] is None and r["quality_status"] == "missing" for r in ammonia))
        self.assertTrue(all(r["unit_status"] == "invalid" for r in ammonia))
        self.assertEqual(output["source_selection"], "open_meteo_only_no_cross_provider_blending")
        for variable in settings.AIR_QUALITY_VARIABLES:
            records = [r for r in output["records"] if r["variable"] == variable]
            self.assertEqual(len(records), 2)
            if variable != "ammonia":
                self.assertTrue(all(r["unit"] == ingestion.UNIT_SPECS[variable] for r in records))
            self.assertTrue(all(r["interval_start_utc"] is None for r in records))
            self.assertTrue(all(r["interval_end_utc"] is None for r in records))
            self.assertTrue(all(r["statistic_type"] is None for r in records))
        record = next(r for r in output["records"] if r["variable"] == "precipitation")
        self.assertEqual(record["statistic_type"], "hourly_accumulation")
        self.assertEqual(pd.Timestamp(record["interval_end_utc"]), pd.Timestamp(record["valid_time_utc"]))
        self.assertEqual(pd.Timestamp(record["interval_end_utc"]) - pd.Timestamp(record["interval_start_utc"]), pd.Timedelta(hours=1))
        for variable in ("precipitation_probability", "uv_index", "temperature_2m"):
            record = next(r for r in output["records"] if r["variable"] == variable)
            self.assertIsNone(record["statistic_type"])
            self.assertIsNone(record["interval_start_utc"])
            self.assertIsNone(record["interval_end_utc"])

    def test_inconsistent_time_format_metadata_is_rejected(self) -> None:
        payload = operational_weather_payload()
        payload["hourly_units"]["time"] = "unixtime"
        with patch.object(ingestion, "fetch_weather_data", return_value=response_page(payload, "weather")):
            with self.assertRaisesRegex(ValueError, "ISO 8601"):
                ingestion.run_ingestion()
        output = json.loads(next(settings.PROVENANCE_DIR.glob("*.json")).read_text(encoding="utf-8"))
        self.assertIsNone(output["sources"]["weather"]["validation_completed_at_utc"])

    def test_sequential_requests_have_independent_validation_times(self) -> None:
        start = datetime(2026, 7, 1, tzinfo=timezone.utc)
        times = iter(start + timedelta(seconds=n) for n in range(6))
        responses = []
        for payload in (operational_weather_payload("2026-07-01T01:00"), air_quality_payload()):
            response = Mock(status_code=200)
            response.json.return_value = payload
            responses.append(response)
        session = Mock()
        session.get.side_effect = responses
        session.__enter__ = Mock(return_value=session)
        session.__exit__ = Mock(return_value=False)
        clock = lambda: next(times)
        with (
            patch.object(ingestion, "create_session", return_value=session),
            patch("src.ingestion.client.utc_now", side_effect=clock),
            patch.object(ingestion, "utc_now", side_effect=clock),
        ):
            ingestion.run_ingestion()
        output = json.loads(next(settings.PROVENANCE_DIR.glob("*.json")).read_text(encoding="utf-8"))
        weather = next(r for r in output["records"] if r["product"] == "weather")
        air = next(r for r in output["records"] if r["product"] == "air_quality")
        self.assertEqual(pd.Timestamp(weather["request_started_at_utc"]), start)
        self.assertEqual(pd.Timestamp(weather["response_received_at_utc"]), start + timedelta(seconds=1))
        self.assertEqual(pd.Timestamp(weather["validation_completed_at_utc"]), start + timedelta(seconds=2))
        self.assertEqual(pd.Timestamp(air["request_started_at_utc"]), start + timedelta(seconds=3))
        self.assertEqual(pd.Timestamp(air["response_received_at_utc"]), start + timedelta(seconds=4))
        self.assertEqual(pd.Timestamp(air["validation_completed_at_utc"]), start + timedelta(seconds=5))
        request = session.get.call_args_list[0].kwargs["params"]
        self.assertEqual(output["request"]["weather_window"], {
            "start_hour": request["start_hour"], "end_hour": request["end_hour"],
        })

    def test_invalid_page_is_saved_without_validation_completion(self) -> None:
        payload = operational_weather_payload()
        payload["hourly"]["temperature_2m"][0] = "invalid"
        with patch.object(ingestion, "fetch_weather_data", return_value=response_page(payload, "weather")):
            with self.assertRaisesRegex(ValueError, "non-numeric"):
                ingestion.run_ingestion()
        output = json.loads(next(settings.PROVENANCE_DIR.glob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual(output["records"], [])
        self.assertIn("non-numeric", output["sources"]["weather"]["error"])
        self.assertIsNone(output["sources"]["weather"]["validation_completed_at_utc"])

    def test_api_error_preserves_receipt_without_claiming_validation(self) -> None:
        rejected = Mock(status_code=200)
        rejected.json.return_value = {"error": True, "reason": "bad request"}
        valid = Mock(status_code=200)
        valid.json.return_value = air_quality_payload()
        session = Mock()
        session.get.side_effect = [rejected, valid]
        session.__enter__ = Mock(return_value=session)
        session.__exit__ = Mock(return_value=False)
        with patch.object(ingestion, "create_session", return_value=session):
            ingestion.run_ingestion()
        output = json.loads(next(settings.PROVENANCE_DIR.glob("*.json")).read_text(encoding="utf-8"))
        failed = output["sources"]["weather"]
        self.assertIn("bad request", failed["error"])
        self.assertIsNotNone(failed["request_id"])
        self.assertLessEqual(pd.Timestamp(failed["request_started_at_utc"]), pd.Timestamp(failed["response_received_at_utc"]))
        self.assertIsNone(failed["validation_completed_at_utc"])
        self.assertTrue(failed["response"]["error"])
        request = session.get.call_args_list[0].kwargs["params"]
        self.assertEqual(output["request"]["weather_window"], {
            "start_hour": request["start_hour"], "end_hour": request["end_hour"],
        })

    def test_nonfinite_response_is_preserved_as_nonstandard_json_text(self) -> None:
        payload = operational_weather_payload()
        payload["hourly"]["temperature_2m"][0] = float("inf")
        with patch.object(ingestion, "fetch_weather_data", return_value=response_page(payload, "weather")):
            with self.assertRaisesRegex(ValueError, "non-finite"):
                ingestion.run_ingestion()
        output = json.loads(next(settings.PROVENANCE_DIR.glob("*.json")).read_text(encoding="utf-8"))
        failed = output["sources"]["weather"]
        self.assertIsNone(failed["response"])
        self.assertIn("Infinity", failed["response_nonstandard_json"])
        self.assertIsNone(failed["validation_completed_at_utc"])


if __name__ == "__main__":
    unittest.main()
