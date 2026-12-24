import math
import unittest

import numpy as np
import pandas as pd

from src.features.epa_aqi import (
    NO2_1H_BREAKPOINTS,
    O3_1H_BREAKPOINTS,
    PM10_BREAKPOINTS,
    PM25_BREAKPOINTS,
    PM25_BREAKPOINTS_PRE_2024,
    SO2_24H_BREAKPOINTS,
    interpolate_subindex,
    pm25_nowcast,
    truncate,
    calculate_hourly_aqi,
    gas_subindex_ppb,
)


class EpaAqiTests(unittest.TestCase):
    def test_pm25_nowcast_missing_positions_are_not_compressed(self) -> None:
        window = [10.0, np.nan, 10.0, 10.0, 10.0, 10.0,
                  10.0, 10.0, 10.0, 10.0, 10.0, 10.0]
        self.assertIsNotNone(pm25_nowcast(window))
        self.assertEqual(pm25_nowcast([1.0] * 12), 1.0)
        self.assertEqual(pm25_nowcast([0.0] * 12), 0.0)
        self.assertIsNone(pm25_nowcast([10.0] * 8 + [np.nan] * 4))

    def test_truncation_and_exact_breakpoints(self) -> None:
        from src.features.epa_aqi import PM25_BREAKPOINTS
        self.assertEqual(truncate(9.09, 1), 9.0)
        self.assertEqual(interpolate_subindex(9.0, PM25_BREAKPOINTS), 50)
        self.assertEqual(interpolate_subindex(9.1, PM25_BREAKPOINTS), 51)
        self.assertEqual(interpolate_subindex(35.4, PM25_BREAKPOINTS), 100)

    def test_composite_and_missing_values_never_become_zero(self) -> None:
        frame = pd.DataFrame({
            "timestamp_utc": pd.date_range(
                "2024-01-01", periods=24, freq="h", tz="UTC"
            ),
            "cams_pm25_ug_m3": [np.nan] * 24,
            "cams_pm10_ug_m3": [10.0] * 24,
            "cams_o3_ug_m3": [np.nan] * 24,
            "cams_so2_ug_m3": [np.nan] * 24,
            "cams_no2_ug_m3": [np.nan] * 24,
        })
        result = calculate_hourly_aqi(frame)
        self.assertTrue(result["epa_pm25_subindex"].isna().all())
        self.assertTrue(result["epa_aqi_estimate"].notna().any())
        self.assertIn("PM2.5", result["epa_aqi_estimate_missing_inputs"].iloc[-1])

        empty = frame.copy()
        empty.loc[:, "cams_pm10_ug_m3"] = np.nan
        result = calculate_hourly_aqi(empty)
        self.assertTrue(result["epa_aqi_estimate"].isna().all())

    def test_nowcast_requires_recent_values_and_preserves_ages(self) -> None:
        self.assertIsNone(pm25_nowcast([10.0] * 9 + [np.nan] * 3))
        window = [1.0, np.nan, 2.0, 3.0, 4.0, 5.0,
                  np.nan, 6.0, 7.0, 8.0, 9.0, np.nan]
        self.assertEqual(pm25_nowcast(window), 8.1)
        self.assertEqual(pm25_nowcast([0.0] * 12), 0.0)
        self.assertEqual(pm25_nowcast([10.0] * 12), 10.0)
        self.assertEqual(pm25_nowcast([9.1] * 12), 9.1)
        self.assertEqual(pm25_nowcast([35.4] * 12), 35.4)

    def test_historical_pm25_breakpoints_apply_at_origin(self) -> None:
        frame = pd.DataFrame({
            "timestamp_utc": pd.date_range(
                "2024-05-05 12:00", periods=24, freq="h", tz="UTC"
            ),
            "cams_pm25_ug_m3": [10.0] * 24,
        })
        result = calculate_hourly_aqi(frame)
        self.assertEqual(result["epa_pm25_subindex"].iloc[11], 42)
        self.assertEqual(result["epa_pm25_subindex"].iloc[12], 53)
        self.assertEqual(interpolate_subindex(150.4, PM25_BREAKPOINTS_PRE_2024), 200)

    def test_historical_pm10_and_no2_breakpoints_follow_timestamp(self) -> None:
        for start in ("2023-01-01", "2024-05-05"):
            frame = pd.DataFrame({
                "timestamp_utc": pd.date_range(start, periods=48, freq="h", tz="UTC"),
                "cams_pm10_ug_m3": [504.0] * 48,
                "cams_no2_ug_m3": [1385 * 46.0055 / 24.45 + 0.000001] * 48,
            })
            result = calculate_hourly_aqi(frame)
            self.assertEqual(result["epa_pm10_subindex"].iloc[23], 400)
            self.assertEqual(result["epa_no2_subindex"].iloc[23], 334)
            if start == "2024-05-05":
                self.assertEqual(result["epa_pm10_subindex"].iloc[24], 389)
                self.assertEqual(result["epa_no2_subindex"].iloc[24], 335)

    def test_historical_ozone_and_so2_hazardous_pathways(self) -> None:
        for date, expected_so2 in (("2023-01-01", 599), ("2024-05-06", 600)):
            frame = pd.DataFrame({
                "timestamp_utc": pd.date_range(date, periods=24, freq="h", tz="UTC"),
                "cams_o3_ug_m3": [0.504 * 48000 / 24.45 + 0.001] * 24,
                "cams_so2_ug_m3": [1204 * 64.066 / 24.45 + 0.001] * 24,
            })
            result = calculate_hourly_aqi(frame)
            self.assertEqual(result["epa_o3_subindex"].iloc[-1], 400)
            self.assertEqual(result["epa_so2_subindex"].iloc[-1], expected_so2)

    def test_gas_conversion_truncates_without_crossing_boundaries(self) -> None:
        from src.features.epa_aqi import truncate_gas_concentration

        for boundary, places in ((5.0, 0), (0.125, 3)):
            for value, expected in (
                (math.nextafter(boundary, 0.0), boundary - 10 ** -places),
                (boundary, boundary),
                (math.nextafter(boundary, math.inf), boundary),
            ):
                with self.subTest(value=value, places=places):
                    self.assertEqual(
                        truncate_gas_concentration(value, 24.45, places), expected
                    )

        frame = pd.DataFrame({
            "timestamp_utc": pd.date_range("2024-01-01", periods=1, tz="UTC"),
            "cams_no2_ug_m3": [9.408077709611451],
            "cams_so2_ug_m3": [13.101431492842535],
        })
        result = calculate_hourly_aqi(frame)
        self.assertEqual(result["epa_no2_subindex"].iloc[0], 4)
        self.assertEqual(result["epa_so2_subindex"].iloc[0], 6)

    def test_ozone_conversion_preserves_hourly_and_rolling_boundaries(self) -> None:
        frame = pd.DataFrame({
            "timestamp_utc": pd.date_range("2024-01-01", periods=8, freq="h", tz="UTC"),
            "cams_o3_ug_m3": [113.86503067484662] * 7 + [247.36196319018404],
        })
        result = calculate_hourly_aqi(frame)
        self.assertEqual(result["epa_o3_subindex"].iloc[5], 58)
        self.assertEqual(result["epa_o3_subindex"].iloc[7], 101)

    def test_above_500_extends_last_real_breakpoint(self) -> None:
        cases = (
            (400.0, PM25_BREAKPOINTS, 649),
            (650.0, PM10_BREAKPOINTS, 551),
            (0.704, O3_1H_BREAKPOINTS, 600),
            (1104.0, SO2_24H_BREAKPOINTS, 550),
            (2149.0, NO2_1H_BREAKPOINTS, 525),
        )
        for value, breakpoints, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(interpolate_subindex(value, breakpoints), expected)

    def test_so2_high_rule_waits_for_completed_day(self) -> None:
        high_ug = 400 * 64.066 / 24.45
        frame = pd.DataFrame({
            "timestamp_utc": pd.date_range(
                "2024-01-01", periods=24, freq="h", tz="UTC"
            ),
            "cams_so2_ug_m3": [high_ug] + [0.0] * 23,
        })
        result = calculate_hourly_aqi(frame)
        self.assertTrue(pd.isna(result["epa_so2_subindex"].iloc[0]))
        self.assertEqual(result["epa_so2_subindex"].iloc[22], 0)
        self.assertEqual(result["epa_so2_subindex"].iloc[23], 200)
        modified = frame.copy()
        modified.loc[23, "cams_so2_ug_m3"] = high_ug
        changed = calculate_hourly_aqi(modified)
        pd.testing.assert_series_equal(
            result["epa_so2_subindex"].iloc[:23],
            changed["epa_so2_subindex"].iloc[:23],
        )

    def test_so2_daily_completeness_and_day_boundary(self) -> None:
        high_ug = 410 * 64.066 / 24.45
        frame = pd.DataFrame({
            "timestamp_utc": pd.date_range(
                "2024-01-01", periods=48, freq="h", tz="UTC"
            ),
            "cams_so2_ug_m3": [high_ug] * 23 + [np.nan] + [0.0] * 24,
        })
        result = calculate_hourly_aqi(frame)
        self.assertGreater(result["epa_so2_subindex"].iloc[23], 200)
        self.assertEqual(result["epa_so2_subindex"].iloc[24], 0)
        self.assertEqual(result["epa_so2_subindex"].iloc[47], 0)
        frame.loc[:6, "cams_so2_ug_m3"] = np.nan
        result = calculate_hourly_aqi(frame)
        self.assertTrue(pd.isna(result["epa_so2_subindex"].iloc[23]))

    def test_ozone_six_of_eight_and_current_one_hour_path(self) -> None:
        frame = pd.DataFrame({
            "timestamp_utc": pd.date_range(
                "2024-01-01", periods=8, freq="h", tz="UTC"
            ),
            "cams_o3_ug_m3": [np.nan] * 2 + [100.0] * 6,
        })
        result = calculate_hourly_aqi(frame)
        self.assertTrue(pd.isna(result["epa_o3_subindex"].iloc[4]))
        self.assertEqual(result["epa_o3_subindex"].iloc[7], 46)
        frame.loc[7, "cams_o3_ug_m3"] = 0.150 * 48.0 * 1000 / 24.45
        result = calculate_hourly_aqi(frame)
        self.assertGreaterEqual(result["epa_o3_subindex"].iloc[7], 101)

    def test_invalid_missing_and_conversions(self) -> None:
        self.assertEqual(truncate(1.001, 3), 1.001)
        self.assertAlmostEqual(gas_subindex_ppb(46.0055, 46.0055), 24.45)
        frame = pd.DataFrame({
            "timestamp_utc": pd.date_range("2024-01-01", periods=1, tz="UTC"),
        })
        result = calculate_hourly_aqi(frame)
        self.assertTrue(pd.isna(result["epa_aqi_estimate"].iloc[0]))
        self.assertEqual(result["epa_aqi_estimate_valid_input_count"].iloc[0], 0)
        for invalid in (-1.0, np.inf, -np.inf):
            with self.subTest(invalid=invalid):
                frame["cams_no2_ug_m3"] = invalid
                with self.assertRaises(ValueError):
                    calculate_hourly_aqi(frame)

    def test_composite_tie_order(self) -> None:
        frame = pd.DataFrame({
            "timestamp_utc": pd.date_range(
                "2024-01-01", periods=12, freq="h", tz="UTC"
            ),
            "cams_pm25_ug_m3": [0.0] * 12,
            "cams_no2_ug_m3": [0.0] * 12,
        })
        result = calculate_hourly_aqi(frame)
        self.assertEqual(result["epa_aqi_estimate"].iloc[-1], 0)
        self.assertEqual(result["epa_aqi_estimate_driving_pollutant"].iloc[-1], "PM2.5")


if __name__ == "__main__":
    unittest.main()
