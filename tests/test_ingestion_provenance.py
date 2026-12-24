import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

from src.ingestion.client import fetch_response_page
from src.ingestion.provenance import require_eligible_baseline_record, require_eligible_record


UTC = timezone.utc
ORIGIN = datetime(2026, 7, 1, 10, tzinfo=UTC)


class ProvenanceTests(unittest.TestCase):
    def test_each_page_records_receipt_after_request_before_parsing(self) -> None:
        events = []
        times = iter(ORIGIN + timedelta(seconds=n) for n in range(4))

        def clock():
            events.append("clock")
            return next(times)

        response = Mock()
        response.status_code = 200
        response.raise_for_status.side_effect = lambda: events.append("status")
        response.json.side_effect = lambda: events.append("json") or {"hourly": {}}
        session = Mock()
        session.get.side_effect = lambda *a, **k: events.append("response") or response
        with patch("src.ingestion.client.utc_now", side_effect=clock):
            first = fetch_response_page(session, "https://example.test", {})
            second = fetch_response_page(session, "https://example.test", {})
        self.assertEqual(events, ["clock", "response", "clock", "status", "json"] * 2)
        self.assertEqual(first.request_started_at_utc, ORIGIN)
        self.assertEqual(first.response_received_at_utc, ORIGIN + timedelta(seconds=1))
        self.assertEqual(second.request_started_at_utc, ORIGIN + timedelta(seconds=2))
        self.assertEqual(second.response_received_at_utc, ORIGIN + timedelta(seconds=3))
        self.assertNotEqual(first.request_id, second.request_id)
        self.assertEqual(first.response_received_at_utc.utcoffset(), timedelta(0))

    def test_as_of_guard_rejects_late_invalid_and_wrong_semantics(self) -> None:
        record = {
            "source": "Open-Meteo", "product": "weather", "variable": "relative_humidity_2m",
            "unit": "%", "quality_status": "valid", "data_kind": "forecast",
            "provider_unit": "%", "unit_status": "valid",
            "request_started_at_utc": ORIGIN - timedelta(minutes=3),
            "publication_time_utc": ORIGIN - timedelta(minutes=3),
            "response_received_at_utc": ORIGIN - timedelta(minutes=2),
            "validation_completed_at_utc": ORIGIN - timedelta(minutes=1),
            "available_at_utc": ORIGIN,
            "statistic_type": "instantaneous",
            "valid_time_utc": ORIGIN,
            "interval_start_utc": ORIGIN,
            "interval_end_utc": ORIGIN,
            "value": 4.0,
        }
        approval = {("Open-Meteo", "weather", "relative_humidity_2m"): ("%", "instant", "forecast")}
        with patch("src.ingestion.provenance.APPROVED_OPERATIONAL_INPUTS", approval):
            require_eligible_record(record, ORIGIN, ORIGIN)
            for changes in (
                {"response_received_at_utc": ORIGIN + timedelta(seconds=1)},
                {"validation_completed_at_utc": ORIGIN + timedelta(seconds=1)},
                {"response_received_at_utc": None},
                {"source": "unapproved"},
                {"unit": "wrong"},
                {"quality_status": "missing"},
                {"provider_unit": "kelvin"},
                {"unit_status": "invalid"},
                {"value": float("nan")},
                {"value": 9999},
                {"value": True},
                {"request_started_at_utc": (ORIGIN - timedelta(minutes=3)).astimezone(timezone(timedelta(hours=1)))},
                {"valid_time_utc": ORIGIN + timedelta(hours=23)},
                {"interval_end_utc": ORIGIN + timedelta(hours=25)},
                {"request_started_at_utc": ORIGIN.replace(tzinfo=None)},
                {"data_kind": "observation"},
            ):
                with self.subTest(changes=changes):
                    with self.assertRaises(ValueError):
                        require_eligible_record(
                            {**record, **changes}, ORIGIN, ORIGIN
                        )
        with self.assertRaisesRegex(ValueError, "approved"):
            require_eligible_record(record, ORIGIN, ORIGIN)

    def test_observation_ending_after_origin_is_rejected(self) -> None:
        record = {
            "source": "test", "product": "test", "variable": "precipitation",
            "unit": "mm", "quality_status": "valid", "data_kind": "observation",
            "request_started_at_utc": ORIGIN - timedelta(minutes=3),
            "publication_time_utc": ORIGIN - timedelta(minutes=3),
            "response_received_at_utc": ORIGIN - timedelta(minutes=2),
            "validation_completed_at_utc": ORIGIN - timedelta(minutes=1),
            "available_at_utc": ORIGIN, "statistic_type": "hourly_accumulation",
            "valid_time_utc": ORIGIN + timedelta(hours=1),
            "interval_start_utc": ORIGIN,
            "interval_end_utc": ORIGIN + timedelta(hours=1), "value": 1.0,
        }
        with patch("src.ingestion.provenance.APPROVED_OPERATIONAL_INPUTS",
                   {("test", "test", "precipitation"): ("mm", "preceding_hour", "observation")}):
            with self.assertRaisesRegex(ValueError, "Observation"):
                require_eligible_record(record, ORIGIN, ORIGIN + timedelta(hours=1))

    def test_guard_rejects_non_hourly_valid_time_and_wrong_approved_unit(self) -> None:
        timestamp = ORIGIN + timedelta(minutes=30)
        record = {
            "source": "test", "product": "test", "variable": "relative_humidity_2m",
            "unit": "%", "quality_status": "valid", "data_kind": "forecast",
            "request_started_at_utc": ORIGIN - timedelta(minutes=2),
            "publication_time_utc": ORIGIN - timedelta(minutes=2),
            "response_received_at_utc": ORIGIN - timedelta(minutes=1),
            "validation_completed_at_utc": ORIGIN, "valid_time_utc": timestamp,
            "available_at_utc": ORIGIN, "statistic_type": "instantaneous",
            "interval_start_utc": timestamp, "interval_end_utc": timestamp, "value": 50,
        }
        with patch("src.ingestion.provenance.APPROVED_OPERATIONAL_INPUTS",
                   {("test", "test", "relative_humidity_2m"): ("%", "instant", "forecast")}):
            with self.assertRaises(ValueError):
                require_eligible_record(record, ORIGIN, timestamp)
        record.update(unit="kelvin", valid_time_utc=ORIGIN, interval_start_utc=ORIGIN, interval_end_utc=ORIGIN)
        with patch("src.ingestion.provenance.APPROVED_OPERATIONAL_INPUTS",
                   {("test", "test", "relative_humidity_2m"): ("kelvin", "instant", "forecast")}):
            with self.assertRaises(ValueError):
                require_eligible_record(record, ORIGIN, ORIGIN)

    def test_guard_does_not_conflate_uv_products(self) -> None:
        record = {
            "source": "Open-Meteo", "product": "air_quality", "variable": "uv_index",
            "unit": "index", "provider_unit": "", "unit_status": "valid",
            "quality_status": "valid", "data_kind": "forecast", "value": 2.0,
            "request_started_at_utc": ORIGIN - timedelta(minutes=2),
            "publication_time_utc": ORIGIN - timedelta(minutes=2),
            "response_received_at_utc": ORIGIN - timedelta(minutes=1),
            "validation_completed_at_utc": ORIGIN, "valid_time_utc": ORIGIN,
            "available_at_utc": ORIGIN, "statistic_type": "instantaneous",
            "interval_start_utc": ORIGIN, "interval_end_utc": ORIGIN,
        }
        with patch("src.ingestion.provenance.APPROVED_OPERATIONAL_INPUTS",
                   {("Open-Meteo", "air_quality", "uv_index"): ("index", "instant", "forecast")}):
            with self.assertRaises(ValueError):
                require_eligible_record(record, ORIGIN, ORIGIN)
        record["product"] = "weather"
        with patch("src.ingestion.provenance.APPROVED_OPERATIONAL_INPUTS",
                   {("Open-Meteo", "weather", "uv_index"): ("index", "instant", "forecast")}):
            with self.assertRaises(ValueError):
                require_eligible_record(record, ORIGIN, ORIGIN)

    def test_completed_precipitation_baseline_requires_as_of_evidence(self) -> None:
        end = ORIGIN - timedelta(hours=1)
        record = {
            "source": "test", "product": "sensor", "variable": "precipitation",
            "unit": "mm", "quality_status": "valid", "data_kind": "observation",
            "value": 0.1, "statistic_type": "hourly_accumulation",
            "valid_time_utc": end, "interval_start_utc": end - timedelta(hours=1),
            "interval_end_utc": end, "publication_time_utc": end + timedelta(minutes=1),
            "request_started_at_utc": end + timedelta(minutes=2),
            "response_received_at_utc": end + timedelta(minutes=3),
            "validation_completed_at_utc": end + timedelta(minutes=4),
            "available_at_utc": end + timedelta(minutes=5),
            "source_vintage_utc": None,
        }
        inputs = {("test", "sensor", "precipitation"): ("mm", "preceding_hour", "observation")}
        baselines = {("weather", "era5_precipitation_mm", "test", "sensor", "precipitation"): "hourly_accumulation"}
        with patch("src.ingestion.provenance.APPROVED_OPERATIONAL_INPUTS", inputs), \
             patch("src.ingestion.provenance.APPROVED_OPERATIONAL_BASELINES", baselines):
            def check(value):
                require_eligible_baseline_record(
                    value, ORIGIN, end,
                    source_dataset="weather", source_column="era5_precipitation_mm",
                )
            check(record)
            for changes in (
                {"interval_start_utc": end - timedelta(minutes=30)},
                {"interval_end_utc": ORIGIN + timedelta(hours=1)},
                {"publication_time_utc": None},
                {"publication_time_utc": ORIGIN + timedelta(seconds=1)},
                {"available_at_utc": None},
                {"interval_start_utc": None},
                {"interval_end_utc": None},
                {"statistic_type": None},
                {"statistic_type": "hourly_mean"},
                {"source_vintage_utc": ORIGIN + timedelta(seconds=1)},
                {"response_received_at_utc": ORIGIN + timedelta(seconds=1)},
                {"validation_completed_at_utc": ORIGIN + timedelta(seconds=1)},
                {"available_at_utc": ORIGIN + timedelta(seconds=1)},
            ):
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    check({**record, **changes})
