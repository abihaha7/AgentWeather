import hashlib
import io
import os
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd

from scripts.build_historical_forecast_dataset import build_dataset, main
from scripts.download_nasa_power_uv import fetch_uv
from src.features.historical_dataset import (
    CAMS_VARIABLES,
    add_features_and_targets,
    merge_uv_reference,
    read_era5,
)


ROOT = Path(__file__).resolve().parents[1]
ERA5_PATH = ROOT / "data" / "historical" / "weather" / "london_era5_hourly_2023_2025.csv"
UV_PATH = ROOT / "data" / "historical" / "uv" / "london_nasa_power_uv_2023_2025.csv"
CANONICAL_DATASET_PATH = (
    ROOT / "data" / "historical" / "forecasting" / "london_historical_forecasting_2023_2025.csv"
)
DATASET_PATH = Path(os.environ.get(
    "AGENTWEATHER_TEST_DATASET",
    CANONICAL_DATASET_PATH,
))


class BuilderCliTests(unittest.TestCase):
    def test_explicit_output_choice_is_required(self) -> None:
        with patch("sys.argv", ["build_historical_forecast_dataset.py"]), \
             patch("sys.stderr", new_callable=io.StringIO), \
             patch("scripts.build_historical_forecast_dataset.build_dataset") as build:
            with self.assertRaises(SystemExit) as error:
                main()
            self.assertNotEqual(error.exception.code, 0)
            build.assert_not_called()

    def test_existing_candidate_directory_fails_before_build(self) -> None:
        with patch("sys.argv", ["build_historical_forecast_dataset.py", "--candidate-dir", str(ROOT)]), \
             patch("scripts.build_historical_forecast_dataset.build_dataset") as build:
            with self.assertRaises(FileExistsError):
                main()
            build.assert_not_called()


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

    def test_2025_cams_and_canonical_uv_are_missing(self) -> None:
        rows_2025 = self.frame[self.frame["timestamp_utc"].dt.year == 2025]
        for column in (
            "cams_pm25_ug_m3",
            "cams_pm10_ug_m3",
            "cams_o3_ug_m3",
            "cams_so2_ug_m3",
            "cams_no2_ug_m3",
        ):
            self.assertTrue(rows_2025[column].isna().all())
        canonical = pd.read_csv(
            CANONICAL_DATASET_PATH,
            usecols=["uv_index", "target_uv_index_t24", "uv_source_status"],
        )
        self.assertTrue(canonical["uv_index"].isna().all())
        self.assertTrue(canonical["target_uv_index_t24"].isna().all())
        self.assertTrue(
            (canonical["uv_source_status"]
             == "unavailable_pending_approved_historical_source").all()
        )

    def test_nasa_reference_merge_and_exact_target_alignment(self) -> None:
        times = pd.date_range("2023-01-01", periods=26304, freq="h", tz="UTC")
        uv = pd.DataFrame({"timestamp_utc": times, "uv_index": 0.0})
        uv.loc[24, "uv_index"] = 2.5
        uv.loc[25, "uv_index"] = np.nan
        uv.loc[48, "uv_index"] = 3.5
        with patch("src.features.historical_dataset.pd.read_csv", return_value=uv.copy()) as read:
            reference = merge_uv_reference(pd.DataFrame({"timestamp_utc": times}), UV_PATH)
        read.assert_called_once_with(UV_PATH)
        frame = reference.iloc[:49].copy()
        for column in ("temperature_2m", "precipitation", "relative_humidity_2m",
                       "wind_speed_10m", "wind_direction_10m"):
            frame[column] = 0.0
        for column, _ in CAMS_VARIABLES.values():
            frame[column] = np.nan
        candidate = add_features_and_targets(frame)
        pd.testing.assert_series_equal(candidate["uv_index"], uv["uv_index"].iloc[:49])
        pd.testing.assert_series_equal(
            candidate["target_uv_index_t24"],
            uv["uv_index"].iloc[:49].shift(-24),
            check_names=False,
        )
        self.assertEqual(candidate.loc[0, "target_uv_index_t24"], 2.5)
        self.assertTrue(pd.isna(candidate.loc[1, "target_uv_index_t24"]))
        self.assertEqual(candidate.loc[24, "target_uv_index_t24"], 3.5)
        self.assertTrue(candidate["target_uv_index_t24"].iloc[-24:].isna().all())
        self.assertTrue(
            (candidate["uv_source_status"] == "nasa_power_retrospective_reference_only").all()
        )

    def test_future_uv_changes_only_future_target_not_current_reference(self) -> None:
        frame = read_era5(ERA5_PATH).iloc[:48].copy()
        for column, _ in CAMS_VARIABLES.values():
            frame[column] = np.nan
        frame["uv_index"] = np.arange(len(frame), dtype=float)
        baseline = add_features_and_targets(frame)
        frame.loc[24, "uv_index"] = 999.0
        changed = add_features_and_targets(frame)
        self.assertEqual(baseline["uv_index"].iloc[0], changed["uv_index"].iloc[0])
        self.assertEqual(baseline["target_uv_index_t24"].iloc[0], 24.0)
        self.assertEqual(changed["target_uv_index_t24"].iloc[0], 999.0)
        feature_columns = [
            column for column in baseline.columns
            if not column.startswith("target_") and column != "uv_index"
        ]
        pd.testing.assert_series_equal(
            baseline.loc[0, feature_columns], changed.loc[0, feature_columns]
        )

    def test_future_weather_and_cams_do_not_change_past_features(self) -> None:
        frame = read_era5(ERA5_PATH).iloc[:192].copy()
        for column, _ in CAMS_VARIABLES.values():
            frame[column] = 10.0
        frame["uv_index"] = 1.0
        baseline = add_features_and_targets(frame)
        frame.loc[180, "temperature_2m"] += 50.0
        frame.loc[180, "cams_pm25_ug_m3"] = 800.0
        frame.loc[180, "uv_index"] = 12.0
        changed = add_features_and_targets(frame)
        feature_columns = [
            column for column in baseline.columns if not column.startswith("target_")
        ]
        pd.testing.assert_frame_equal(
            baseline.loc[:179, feature_columns], changed.loc[:179, feature_columns]
        )

    def test_official_cams_cell_provenance_and_no_aurn_columns(self) -> None:
        self.assertTrue((self.frame["cams_grid_row"] == 215).all())
        self.assertTrue((self.frame["cams_grid_column"] == 248).all())
        for forbidden in ("aurn", "cll2", "my1", "neighbour"):
            self.assertFalse(
                any(forbidden in column.lower() for column in self.frame.columns)
            )

    def test_sources_are_not_modified_by_builder(self) -> None:
        paths = (ERA5_PATH, UV_PATH)
        before = [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
        with patch(
            "scripts.build_historical_forecast_dataset.merge_cams_official_cell",
            side_effect=lambda frame, _: frame.copy(),
        ), patch(
            "scripts.build_historical_forecast_dataset.add_features_and_targets",
            side_effect=lambda frame: frame.copy(),
        ):
            frame, metadata = build_dataset()
        after = [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
        self.assertEqual(before, after)
        self.assertEqual(len(frame), 26304)
        self.assertEqual(metadata["sources"]["era5"]["sha256"], before[0])


class NasaPowerUvTests(unittest.TestCase):
    @staticmethod
    def response(*args, **kwargs):
        params = kwargs["params"]
        start = pd.Timestamp(params["start"], tz="UTC")
        end = pd.Timestamp(params["end"], tz="UTC") + pd.Timedelta(hours=23)
        values = {
            timestamp.strftime("%Y%m%d%H"): 0.0
            for timestamp in pd.date_range(start, end, freq="h")
        }
        if "2022123123" in values:
            values["2022123123"] = 1.5
        if "2023030508" in values:
            values["2023030508"] = -999.0
        response = Mock()
        response.json.return_value = {
            "header": {
                "time_standard": "UTC",
                "api": {"version": "test"},
                "sources": ["SYN1DEG"],
                "fill_value": -999.0,
            },
            "parameters": {"ALLSKY_SFC_UV_INDEX": {"units": "W m-2 x 40"}},
            "properties": {"parameter": {"ALLSKY_SFC_UV_INDEX": values}},
        }
        return response

    def test_hour_end_alignment_and_fill_value(self) -> None:
        with patch("scripts.download_nasa_power_uv.requests.get", side_effect=self.response):
            frame, metadata = fetch_uv()
        self.assertEqual(len(frame), 26304)
        self.assertEqual(frame["uv_index"].iloc[0], 1.5)
        missing = frame.loc[frame["uv_index"].isna(), "timestamp_utc"]
        self.assertEqual(missing.tolist(), [pd.Timestamp("2023-03-05 09:00", tz="UTC")])
        self.assertEqual(metadata["missing_values"], 1)

    def test_missing_source_timestamp_is_rejected(self) -> None:
        def incomplete(*args, **kwargs):
            response = self.response(*args, **kwargs)
            values = response.json.return_value["properties"]["parameter"]["ALLSKY_SFC_UV_INDEX"]
            values.pop("2023030508", None)
            return response

        with patch("scripts.download_nasa_power_uv.requests.get", side_effect=incomplete):
            with self.assertRaisesRegex(ValueError, "hourly timeline"):
                fetch_uv()


if __name__ == "__main__":
    unittest.main()
