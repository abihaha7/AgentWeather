import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.features.forecast_feature_policy import GuardedForecastModel
from src.features.historical_qa import inspect_era5_targets, plan_era5_split


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "historical" / "forecasting" / "london_historical_forecasting_2023_2025.csv"
EXACT = {
    "target_temperature_t24_c": "era5_temperature_2m_c",
    "target_precipitation_t24_mm": "era5_precipitation_mm",
    "target_humidity_t24_pct": "era5_relative_humidity_2m_pct",
    "target_wind_speed_t24_kmh": "era5_wind_speed_10m_kmh",
    "target_wind_direction_t24_deg": "era5_wind_direction_10m_deg",
}
TOTAL = "target_precipitation_accumulated_t1_to_t24_mm"
WET = "target_rain_any_hour_t1_to_t24"


def fixture() -> pd.DataFrame:
    times = pd.date_range("2023-12-29", "2024-01-04", freq="h", tz="UTC")
    frame = pd.DataFrame({
        "timestamp_utc": times,
        "era5_temperature_2m_c": np.arange(len(times), dtype=float) / 10,
        "era5_precipitation_mm": np.where(np.arange(len(times)) % 30 == 0, 0.1, 0.0),
        "era5_relative_humidity_2m_pct": 70.0,
        "era5_wind_speed_10m_kmh": 10.0,
        "era5_wind_direction_10m_deg": 180.0,
    })
    for target, source in EXACT.items():
        frame[target] = frame[source].shift(-24)
    precipitation = frame["era5_precipitation_mm"]
    frame[TOTAL] = [
        precipitation.iloc[i + 1:i + 25].sum() if i + 24 < len(frame) else np.nan
        for i in range(len(frame))
    ]
    frame[WET] = [
        float((precipitation.iloc[i + 1:i + 25] >= 0.1).any())
        if i + 24 < len(frame) else np.nan
        for i in range(len(frame))
    ]
    return frame


class HistoricalQATests(unittest.TestCase):
    def setUp(self) -> None:
        self.frame = fixture()

    def test_quality_and_split_exclude_embargo_and_forecast_only(self) -> None:
        before = self.frame.copy()
        plan = plan_era5_split(self.frame, TOTAL, ("hour", "day_of_week"))
        self.assertEqual(plan.qa.forecast_only_rows, 24)
        self.assertEqual(plan.qa.target_coverage[TOTAL].missing, 24)
        self.assertEqual(plan.embargoed_rows, 24)
        self.assertEqual(plan.train_inputs["timestamp_utc"].iloc[-1], pd.Timestamp("2023-12-30T23:00Z"))
        self.assertEqual(plan.validation_inputs["timestamp_utc"].iloc[0], pd.Timestamp("2024-01-01T00:00Z"))
        self.assertEqual(plan.validation_inputs["timestamp_utc"].iloc[-1], pd.Timestamp("2024-01-03T00:00Z"))
        self.assertEqual(plan.train_inputs.columns.tolist(), ["timestamp_utc", "hour", "day_of_week"])
        pd.testing.assert_frame_equal(self.frame, before)

    def test_timestamp_duplicates_gaps_and_non_utc_fail(self) -> None:
        duplicate = self.frame.copy()
        duplicate.loc[1, "timestamp_utc"] = duplicate.loc[0, "timestamp_utc"]
        missing_hour = self.frame.drop(index=10)
        naive = self.frame.copy()
        naive["timestamp_utc"] = naive["timestamp_utc"].dt.tz_localize(None)
        for bad in (duplicate, missing_hour, naive):
            with self.subTest(rows=len(bad), dtype=bad["timestamp_utc"].dtype):
                with self.assertRaises(ValueError):
                    inspect_era5_targets(bad)

    def test_microsecond_utc_timestamps_are_valid(self) -> None:
        frame = self.frame.copy()
        frame["timestamp_utc"] = frame["timestamp_utc"].dt.as_unit("us")

        inspect_era5_targets(frame)

    def test_missing_hour_fails_continuity_validation(self) -> None:
        frame = self.frame.drop(index=10).reset_index(drop=True)

        with self.assertRaisesRegex(ValueError, "ordered and continuous hourly"):
            inspect_era5_targets(frame)

    def test_invalid_source_target_and_incorrect_alignment_fail(self) -> None:
        for column, value in (
            ("era5_precipitation_mm", -1.0),
            ("era5_temperature_2m_c", float("inf")),
            ("target_humidity_t24_pct", 101.0),
            (WET, 0.5),
            ("target_temperature_t24_c", 99.0),
            (TOTAL, 99.0),
            (WET, 1.0 - self.frame.loc[0, WET]),
        ):
            bad = self.frame.copy()
            bad.loc[0, column] = value
            with self.subTest(column=column, value=value), self.assertRaises(ValueError):
                inspect_era5_targets(bad)
        bad = self.frame.copy()
        bad.loc[len(bad) - 1, "target_temperature_t24_c"] = 1.0
        with self.assertRaisesRegex(ValueError, "without a complete source"):
            inspect_era5_targets(bad)

    def test_missing_values_are_reported_not_filled(self) -> None:
        frame = self.frame.copy()
        frame.loc[25, "era5_temperature_2m_c"] = np.nan
        frame.loc[1, "target_temperature_t24_c"] = np.nan
        frame.loc[2, "target_temperature_t24_c"] = np.nan
        qa = inspect_era5_targets(frame)
        self.assertEqual(qa.source_missing["era5_temperature_2m_c"], 1)
        self.assertEqual(qa.target_coverage["target_temperature_t24_c"].missing, 26)
        self.assertEqual(
            qa.target_coverage["target_temperature_t24_c"].missing_with_source_available, 1
        )
        self.assertTrue(pd.isna(frame.loc[2, "target_temperature_t24_c"]))
        plan = plan_era5_split(frame, "target_temperature_t24_c", ("hour",))
        self.assertNotIn(frame.loc[2, "timestamp_utc"], set(plan.train_inputs["timestamp_utc"]))
        frame.loc[1, "target_temperature_t24_c"] = 3.0
        with self.assertRaisesRegex(ValueError, "without a complete source"):
            inspect_era5_targets(frame)

    def test_rain_event_uses_per_hour_threshold_not_any_positive_amount(self) -> None:
        frame = self.frame.copy()
        frame.loc[31, "era5_precipitation_mm"] = 0.05
        frame.loc[7, "target_precipitation_t24_mm"] = 0.05
        frame.loc[7:30, TOTAL] += 0.05
        self.assertEqual(frame.loc[30, WET], 0.0)
        inspect_era5_targets(frame)
        frame.loc[30, WET] = 1.0
        with self.assertRaisesRegex(ValueError, "target time or window"):
            inspect_era5_targets(frame)

    def test_missing_window_is_not_treated_as_dry_or_zero(self) -> None:
        frame = self.frame.copy()
        frame.loc[25, "era5_precipitation_mm"] = np.nan
        frame.loc[1, "target_precipitation_t24_mm"] = np.nan
        frame.loc[1:24, [TOTAL, WET]] = np.nan
        qa = inspect_era5_targets(frame)
        self.assertEqual(qa.target_coverage[TOTAL].missing, 48)
        self.assertEqual(qa.target_coverage[WET].missing, 48)
        frame.loc[1, WET] = 0.0
        with self.assertRaisesRegex(ValueError, "without a complete source"):
            inspect_era5_targets(frame)

    def test_unapproved_targets_and_features_are_rejected(self) -> None:
        for target in ("target_aqi_estimate_t24", "target_uv_index_t24", "unknown"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                plan_era5_split(self.frame, target, ("hour",))
        with self.assertRaisesRegex(ValueError, "Unapproved"):
            plan_era5_split(self.frame, TOTAL, ("era5_precipitation_mm",))

    def test_calendar_inputs_satisfy_model_guard_without_target_leakage(self) -> None:
        from unittest.mock import Mock

        plan = plan_era5_split(self.frame, WET, ("hour",))
        estimator = Mock()
        GuardedForecastModel(estimator, "weather", ("hour",)).predict(plan.train_inputs)
        self.assertEqual(estimator.predict.call_args.args[0].columns.tolist(), ["hour"])

    def test_canonical_data_produces_the_selected_split(self) -> None:
        columns = ["timestamp_utc", *EXACT, *EXACT.values(), TOTAL, WET]
        frame = pd.read_csv(DATASET, usecols=columns)
        plan = plan_era5_split(frame, TOTAL, ("hour",))
        self.assertEqual(plan.qa.row_count, 26304)
        self.assertEqual(plan.qa.target_coverage[TOTAL].present, 26280)
        self.assertEqual(plan.qa.target_coverage[WET].present, 26280)
        self.assertEqual(plan.qa.forecast_only_rows, 24)
        self.assertEqual(len(plan.train_inputs), 8736)
        self.assertEqual(len(plan.validation_inputs), 8760)
        self.assertEqual(plan.embargoed_rows, 48)
        self.assertEqual(plan.reserved_rows, 8760)
        self.assertEqual(plan.train_inputs["timestamp_utc"].iloc[-1], pd.Timestamp("2023-12-30T23:00Z"))
        self.assertEqual(plan.validation_inputs["timestamp_utc"].iloc[-1], pd.Timestamp("2024-12-30T23:00Z"))


if __name__ == "__main__":
    unittest.main()
