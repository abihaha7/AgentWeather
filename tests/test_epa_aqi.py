import unittest

import numpy as np
import pandas as pd

from src.features.epa_aqi import (
    interpolate_subindex,
    pm25_nowcast,
    truncate,
    calculate_hourly_aqi,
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


if __name__ == "__main__":
    unittest.main()
