"""Offline validation tests for the ERA5 history checks."""

import unittest
from pathlib import Path

import pandas as pd

import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_era5_full_period import (
    build_expected_hourly_index,
    payload_to_dataframe,
    validate_year_dataframe,
)


class Era5ValidationTests(unittest.TestCase):
    def test_build_expected_hourly_index_matches_calendar_hours(self) -> None:
        self.assertEqual(len(build_expected_hourly_index("2023-01-01", "2023-01-01")), 24)
        self.assertEqual(len(build_expected_hourly_index("2023-01-01", "2023-12-31")), 8760)
        self.assertEqual(len(build_expected_hourly_index("2024-01-01", "2024-12-31")), 8784)
        self.assertEqual(len(build_expected_hourly_index("2025-01-01", "2025-12-31")), 8760)
        self.assertEqual(
            build_expected_hourly_index("2023-01-01", "2023-01-01")[0].isoformat(),
            "2023-01-01T00:00:00+00:00",
        )

    def test_payload_to_dataframe_rejects_missing_or_non_finite_values(self) -> None:
        payload = {
            "hourly": {
                "time": ["2023-01-01T00:00", "2023-01-01T01:00"],
                "temperature_2m": [19.0, float("inf")],
            }
        }
        with self.assertRaisesRegex(ValueError, "infinite or invalid"):
            payload_to_dataframe(payload, ("temperature_2m",))

        missing_payload = {
            "hourly": {
                "time": ["2023-01-01T00:00", "2023-01-01T01:00"],
                "temperature_2m": [19.0, None],
            }
        }
        with self.assertRaisesRegex(ValueError, "missing values"):
            payload_to_dataframe(missing_payload, ("temperature_2m",))

    def test_validate_year_dataframe_reports_timestamps_and_missing_values(self) -> None:
        dataframe = pd.DataFrame(
            {
                "valid_time_utc": pd.to_datetime(
                    [
                        "2023-01-01T00:00:00Z",
                        "2023-01-01T01:00:00Z",
                        "2023-01-01T03:00:00Z",
                    ],
                    utc=True,
                ),
                "temperature_2m": [10.0, float("nan"), 12.0],
                "precipitation": [0.0, 0.1, None],
            }
        )

        summary = validate_year_dataframe(
            dataframe,
            "2023-01-01",
            "2023-01-01",
            variables=("temperature_2m", "precipitation"),
        )

        self.assertEqual(summary["expected_rows"], 24)
        self.assertEqual(summary["actual_rows"], 3)
        self.assertGreater(summary["missing_timestamp_count"], 0)
        self.assertFalse(summary["timestamp_continuity"])
        self.assertEqual(summary["variables"]["temperature_2m"]["missing_values"], 1)
        self.assertEqual(summary["variables"]["precipitation"]["missing_values"], 1)


if __name__ == "__main__":
    unittest.main()
