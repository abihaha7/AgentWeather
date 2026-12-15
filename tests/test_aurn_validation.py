"""Offline tests for parsing and validating UK-AIR AURN data."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_aurn_full_period import (
    _longest_missing_gap,
    audit_so2_15min_year,
    audit_pollutant_year,
    expected_hourly_index,
    parse_hour_ending_timestamps,
)


class AurnValidationTests(unittest.TestCase):
    def test_hour_ending_parser_handles_24_hour_label_in_utc(self) -> None:
        timestamps = parse_hour_ending_timestamps(
            ["31-12-2023", "31-12-2023"],
            ["23:00", "24:00"],
        )
        self.assertEqual(timestamps[0].isoformat(), "2023-12-31T23:00:00+00:00")
        self.assertEqual(timestamps[1].isoformat(), "2024-01-01T00:00:00+00:00")

    def test_expected_hourly_count_uses_gmt_hour_ending_axis(self) -> None:
        self.assertEqual(len(expected_hourly_index(2023)), 8760)
        self.assertEqual(len(expected_hourly_index(2024)), 8784)
        self.assertEqual(len(expected_hourly_index(2025)), 8760)
        self.assertEqual(
            expected_hourly_index(2023)[0].isoformat(),
            "2023-01-01T01:00:00+00:00",
        )

    def test_pollutant_audit_counts_missing_invalid_negative_and_quality_flags(self) -> None:
        frame = pd.DataFrame(
            {
                "_timestamp_utc": pd.date_range(
                    "2023-01-01T01:00:00Z", periods=4, freq="h"
                ),
                "PM<sub>2.5</sub> particulate matter (Hourly measured)": [
                    "1.2",
                    "",
                    "bad",
                    "-0.1",
                ],
                "status.5": ["R", "", "P", "R"],
                "unit.5": ["ugm-3 (Ref.eq)", "", "ugm-3 (Ref.eq)", "ugm-3 (Ref.eq)"],
            }
        )
        summary = audit_pollutant_year(frame, "PM2.5", 2023)
        self.assertEqual(summary["actual_numeric_measurements"], 2)
        self.assertEqual(summary["missing_measurements"], 1)
        self.assertEqual(summary["invalid_non_numeric_or_non_finite_measurements"], 1)
        self.assertEqual(summary["negative_suspicious_measurements"], 1)
        self.assertEqual(summary["quality_flag_counts_for_numeric_measurements"], {"R": 2})
        self.assertEqual(summary["units_as_provided_for_numeric_measurements"], {"ugm-3 (Ref.eq)": 2})

    def test_pollutant_audit_reports_duplicate_and_missing_timestamps(self) -> None:
        timestamp = pd.Timestamp("2023-01-01T01:00:00Z")
        frame = pd.DataFrame(
            {
                "_timestamp_utc": [timestamp, timestamp],
                "Nitrogen dioxide": ["10.0", "11.0"],
                "status.2": ["R", "R"],
                "unit.2": ["ugm-3", "ugm-3"],
            }
        )
        summary = audit_pollutant_year(frame, "NO2", 2023)
        self.assertEqual(summary["duplicate_timestamps_utc"], [timestamp.isoformat()])
        self.assertEqual(summary["missing_timestamp_count"], 8759)

    def test_so2_15min_audit_preserves_native_resolution(self) -> None:
        time_columns = []
        for quarter in range(1, 97):
            if quarter == 96:
                time_columns.append("24:00")
            else:
                minutes_after_midnight = quarter * 15
                hour, minute = divmod(minutes_after_midnight, 60)
                time_columns.append(f"{hour:02d}:{minute:02d}")
        dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")
        rows = [["" for _ in range(97)] for _ in dates]
        for index, date in enumerate(dates):
            rows[index][0] = date.strftime("%d-%m-%Y")
        rows[dates.get_loc(pd.Timestamp("2025-06-15"))][1] = "1.25"
        frame = pd.DataFrame(rows, columns=["Date"] + time_columns)

        summary = audit_so2_15min_year(frame, 2025)

        self.assertEqual(summary["resolution"], "15 minutes (not converted to hourly)")
        self.assertEqual(summary["actual_timestamp_slots"], 365 * 96)
        self.assertEqual(summary["numeric_measurements"], 1)
        self.assertEqual(summary["sample_day_2025_06_15_count"], 1)

    def test_missing_and_duplicate_timestamps_are_detectable(self) -> None:
        expected = pd.date_range("2023-01-01T01:00:00Z", periods=3, freq="h")
        missing_summary = _longest_missing_gap(
            pd.DatetimeIndex([expected[0], expected[2]]),
            np.asarray([False, False]),
            expected,
            "hour",
        )
        self.assertEqual(missing_summary["count"], 1)
        duplicate_times = pd.DatetimeIndex([expected[0], expected[0]])
        duplicate_summary = _longest_missing_gap(
            duplicate_times,
            np.asarray([False, False]),
            expected,
            "hour",
        )
        self.assertIsNone(duplicate_summary)

    def test_nan_and_infinity_are_not_treated_as_valid_measurements(self) -> None:
        frame = pd.DataFrame(
            {
                "_timestamp_utc": pd.date_range(
                    "2023-01-01T01:00:00Z", periods=3, freq="h"
                ),
                "PM<sub>10</sub> particulate matter (Hourly measured)": [
                    "1.0",
                    "inf",
                    "",
                ],
                "status": ["R", "R", ""],
                "unit": ["ugm-3 (FIDAS)", "ugm-3 (FIDAS)", ""],
            }
        )
        summary = audit_pollutant_year(frame, "PM10", 2023)
        self.assertEqual(summary["actual_numeric_measurements"], 1)
        self.assertEqual(summary["missing_measurements"], 1)
        self.assertEqual(summary["invalid_non_numeric_or_non_finite_measurements"], 1)


if __name__ == "__main__":
    unittest.main()
