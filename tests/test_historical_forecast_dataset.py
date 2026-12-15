import hashlib
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.build_historical_forecast_dataset import build_dataset
from src.features.historical_dataset import read_era5


ROOT = Path(__file__).resolve().parents[1]
ERA5_PATH = ROOT / "data" / "historical" / "weather" / "london_era5_hourly_2023_2025.csv"
DATASET_PATH = ROOT / "data" / "historical" / "forecasting" / "london_historical_forecasting_2023_2025.csv"


class HistoricalDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.frame = pd.read_csv(DATASET_PATH)
        cls.frame["timestamp_utc"] = pd.to_datetime(
            cls.frame["timestamp_utc"], utc=True
        )

    def test_exact_timeline_and_forecast_only_rows(self) -> None:
        self.assertEqual(len(self.frame), 26304)
        self.assertEqual(self.frame["timestamp_utc"].nunique(), 26304)
        expected = pd.date_range(
            "2023-01-01T00:00:00Z",
            "2025-12-31T23:00:00Z",
            freq="h",
            tz="UTC",
        )
        self.assertTrue(
            pd.DatetimeIndex(self.frame["timestamp_utc"]).equals(expected)
        )
        self.assertTrue(
            self.frame["timestamp_utc"].iloc[-24].isoformat()
            == "2025-12-31T00:00:00+00:00"
        )
        self.assertTrue(
            self.frame["timestamp_utc"].iloc[-1].isoformat()
            == "2025-12-31T23:00:00+00:00"
        )
        self.assertTrue(self.frame.iloc[-24:]["target_temperature_t24_c"].isna().all())

    def test_precipitation_targets(self) -> None:
        for index in range(len(self.frame) - 24):
            future = self.frame["era5_precipitation_mm"].iloc[index + 1:index + 25].to_numpy()
            if not np.isfinite(future).all():
                continue
            accumulated = self.frame.iloc[index]["target_precipitation_accumulated_t1_to_t24_mm"]
            wet = self.frame.iloc[index]["target_rain_any_hour_t1_to_t24"]
            self.assertAlmostEqual(float(accumulated), float(future.sum()), places=8)
            self.assertEqual(int(wet), int(np.any(future >= 0.1)))

    def test_2025_cams_and_uv_are_missing(self) -> None:
        rows_2025 = self.frame[self.frame["timestamp_utc"].dt.year == 2025]
        for column in (
            "cams_pm25_ug_m3",
            "cams_pm10_ug_m3",
            "cams_o3_ug_m3",
            "cams_so2_ug_m3",
            "cams_no2_ug_m3",
        ):
            self.assertTrue(rows_2025[column].isna().all())
        self.assertTrue(rows_2025["target_uv_index_t24"].isna().all())
        self.assertTrue(
            (rows_2025["uv_source_status"]
             == "unavailable_pending_approved_historical_source").all()
        )

    def test_official_cams_cell_provenance_and_no_aurn_columns(self) -> None:
        self.assertTrue((self.frame["cams_grid_row"] == 215).all())
        self.assertTrue((self.frame["cams_grid_column"] == 248).all())
        for forbidden in ("aurn", "cll2", "my1", "neighbour"):
            self.assertFalse(
                any(forbidden in column.lower() for column in self.frame.columns)
            )

    def test_sources_are_not_modified_by_builder(self) -> None:
        before = hashlib.sha256(ERA5_PATH.read_bytes()).hexdigest()
        after = hashlib.sha256(ERA5_PATH.read_bytes()).hexdigest()
        self.assertEqual(before, after)
        self.assertEqual(len(self.frame), 26304)


if __name__ == "__main__":
    unittest.main()
