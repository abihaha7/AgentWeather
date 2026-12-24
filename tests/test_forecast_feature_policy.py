import csv
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

import pandas as pd

from src.features.calendar_pipeline import prepare_calendar_pipeline
from src.features.forecast_feature_policy import (
    FEATURE_POLICIES,
    GuardedForecastModel,
    prepare_forecast_features,
    validate_feature_names,
)
from src.features.historical_dataset import read_era5
from src.ingestion.normalize import convert_hourly_response, merge_weather_and_air_quality


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "historical" / "forecasting" / "london_historical_forecasting_2023_2025.csv"


class ForecastFeaturePolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.origins = pd.DataFrame({
            "timestamp_utc": ["2024-03-31T23:00:00Z", "2024-04-01T00:00:00Z"],
            "uv_index": [9.0, 3.0],
            "era5_temperature_2m_c": [10.0, 11.0],
            "target_temperature_t24_c": [18.0, 19.0],
        })

    def test_policies_exist_for_every_metric_and_only_approve_calendar(self) -> None:
        self.assertEqual(set(FEATURE_POLICIES), {"weather", "aqi", "uv"})
        for metric, features in FEATURE_POLICIES.items():
            self.assertTrue(features)
            self.assertEqual(validate_feature_names(metric, features), features)

    def test_all_historical_targets_and_retrospective_inputs_are_rejected(self) -> None:
        with DATASET.open(encoding="utf-8", newline="") as file:
            columns = next(csv.reader(file))
        denied = [
            column for column in columns
            if column.startswith(("target_", "era5_", "cams_", "epa_"))
            or column in {"uv_index", "uv_source_status", "wind_direction_sin", "wind_direction_cos"}
        ]
        self.assertTrue(any(column.startswith("target_") for column in denied))
        for metric in FEATURE_POLICIES:
            for name in denied + [
                "target_new_field", "future_temperature", "unknown",
                "temperature_2m", "wind_direction_10m", "european_aqi",
            ]:
                with self.subTest(metric=metric, name=name):
                    with self.assertRaisesRegex(ValueError, "Unapproved"):
                        validate_feature_names(metric, [name])

    def test_unknown_metric_empty_duplicate_or_string_features_fail(self) -> None:
        for metric, names in (
            ("other", ["hour"]),
            ("weather", []),
            ("weather", ["hour", "hour"]),
            ("weather", "hour"),
        ):
            with self.subTest(metric=metric, names=names):
                with self.assertRaises(ValueError):
                    validate_feature_names(metric, names)

    def test_features_are_recomputed_at_utc_origin_and_ignore_future_values(self) -> None:
        first = prepare_forecast_features(self.origins, "weather", ["hour", "day_of_week"])
        self.assertEqual(first.values.tolist(), [[23, 6], [0, 0]])
        changed = self.origins.copy()
        changed["hour"] = [5, 5]
        changed["uv_index"] = [1000, 1000]
        changed["target_temperature_t24_c"] = [1000, 1000]
        pd.testing.assert_frame_equal(
            first, prepare_forecast_features(changed, "weather", ["hour", "day_of_week"])
        )

    def test_calendar_features_match_historical_builder_across_utc_boundaries(self) -> None:
        historical = pd.read_csv(DATASET, nrows=200)
        expected = historical.loc[:, list(FEATURE_POLICIES["weather"])]
        actual = prepare_forecast_features(historical, "weather", FEATURE_POLICIES["weather"])
        pd.testing.assert_frame_equal(actual, expected, check_dtype=False, atol=1e-12)
        offset_origin = pd.DataFrame({"timestamp_utc": ["2024-04-01T01:00:00+01:00"]})
        self.assertEqual(prepare_forecast_features(offset_origin, "uv", ["hour"]).iloc[0, 0], 0)

    def test_naive_missing_and_non_hourly_origins_fail(self) -> None:
        for timestamp in ("2024-01-01 00:00:00", None, "2024-01-01T00:30:00Z"):
            with self.subTest(timestamp=timestamp):
                with self.assertRaises(ValueError):
                    prepare_forecast_features(
                        pd.DataFrame({"timestamp_utc": [timestamp]}), "uv", ["hour"]
                    )

    def test_guard_checks_fit_and_predict_inputs_before_model_is_called(self) -> None:
        estimator = Mock()
        model = GuardedForecastModel(estimator, "aqi", ["hour"])
        safe = pd.DataFrame({"timestamp_utc": ["2024-01-01T00:00:00Z"], "hour": [0]})
        model.fit(safe, [42])
        model.predict(safe)
        model.predict_proba(safe)
        self.assertEqual(estimator.fit.call_args.args[0].columns.tolist(), ["hour"])
        self.assertEqual(estimator.predict.call_args.args[0].columns.tolist(), ["hour"])
        self.assertEqual(estimator.predict_proba.call_args.args[0].columns.tolist(), ["hour"])
        estimator.reset_mock()
        for unsafe in (
            safe.assign(target_aqi_estimate_t24=1),
            safe.assign(uv_index=1),
            safe.assign(era5_temperature_2m_c=1),
            safe.assign(hour=23),
            safe.drop(columns="hour"),
        ):
            with self.subTest(columns=list(unsafe.columns)):
                with self.assertRaises(ValueError):
                    model.fit(unsafe, [42])
                with self.assertRaises(ValueError):
                    model.predict(unsafe)
                with self.assertRaises(ValueError):
                    model.predict_proba(unsafe)
        estimator.fit.assert_not_called()
        estimator.predict.assert_not_called()
        estimator.predict_proba.assert_not_called()


class CalendarPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.origin = datetime(2024, 3, 31, 23, tzinfo=timezone.utc)
        self.observations = pd.DataFrame({
            "timestamp_utc": pd.to_datetime(
                ["2024-03-31T22:00:00Z", "2024-03-31T23:00:00Z"], utc=True
            ),
            "uv_index": [None, 2.0],
            "source": ["NASA reference", "NASA reference"],
            "target_uv_index_t24": [None, 8.0],
        })
        self.forecasts = pd.DataFrame({
            "valid_time_utc": pd.to_datetime(
                ["2024-04-01T00:00:00Z", "2024-04-01T23:00:00Z"], utc=True
            ),
            "uv_index": [None, 3.0],
            "weather_source": ["Open-Meteo", "Open-Meteo"],
            "weather_data_kind": ["forecast", "forecast"],
        })
        self.forecasts["valid_time_london"] = self.forecasts["valid_time_utc"].dt.tz_convert(
            "Europe/London"
        )

    def transform(self, frame, kind, timestamp_column, origin=None, features=("hour", "day_of_week")):
        return prepare_calendar_pipeline(
            frame,
            origin_utc=self.origin if origin is None else origin,
            data_kind=kind,
            timestamp_column=timestamp_column,
            metric="uv",
            features=features,
        )

    def test_explicit_origin_must_be_utc_aware_and_hourly(self) -> None:
        invalid = (
            datetime(2024, 3, 31, 23),
            datetime(2024, 4, 1, 0, tzinfo=timezone(timedelta(hours=1))),
            datetime(2024, 1, 1, tzinfo=ZoneInfo("Europe/London")),
            datetime(2024, 3, 31, 23, 30, tzinfo=timezone.utc),
            pd.NaT,
        )
        for origin in invalid:
            with self.subTest(origin=origin), self.assertRaises(ValueError):
                self.transform(self.observations, "observation", "timestamp_utc", origin=origin)
        with self.assertRaises(TypeError):
            prepare_calendar_pipeline(
                self.observations, data_kind="observation", timestamp_column="timestamp_utc",
                metric="uv", features=["hour"],
            )

    def test_record_timestamps_must_be_utc_aware_and_hourly(self) -> None:
        for value in (
            None, "not-a-time", "2024-03-31T23:00:00",
            "2024-04-01T00:00:00+01:00", "2024-03-31T22:30:00Z",
        ):
            frame = self.observations.copy()
            frame["timestamp_utc"] = frame["timestamp_utc"].astype(object)
            frame.loc[0, "timestamp_utc"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.transform(frame, "observation", "timestamp_utc")
        with self.assertRaises(ValueError):
            self.transform(self.observations, "observation", "missing_timestamp")

    def test_temporal_boundaries_are_inclusive_and_outside_rows_fail(self) -> None:
        self.transform(self.observations, "observation", "timestamp_utc")
        self.transform(self.forecasts, "forecast", "valid_time_utc")
        for kind, field, times in (
            ("observation", "timestamp_utc", ["2024-04-01T00:00:00Z"]),
            ("forecast", "valid_time_utc", ["2024-03-31T22:00:00Z"]),
            ("forecast", "valid_time_utc", ["2024-03-31T23:00:00Z"]),
            ("forecast", "valid_time_utc", ["2024-04-02T00:00:00Z"]),
        ):
            with self.subTest(kind=kind, times=times), self.assertRaises(ValueError):
                self.transform(pd.DataFrame({field: times}), kind, field)

    def test_calendar_parity_and_preservation_of_source_records(self) -> None:
        observation = self.transform(self.observations, "observation", "timestamp_utc")
        forecast = self.transform(self.forecasts, "forecast", "valid_time_utc")
        pd.testing.assert_frame_equal(observation.model_input, forecast.model_input)
        self.assertEqual(observation.model_input.loc[0, "timestamp_utc"], pd.Timestamp(self.origin))
        self.assertEqual(observation.model_input.loc[0, ["hour", "day_of_week"]].tolist(), [23, 6])
        pd.testing.assert_frame_equal(observation.records, self.observations)
        pd.testing.assert_frame_equal(forecast.records, self.forecasts)
        self.assertTrue(pd.isna(observation.records.loc[0, "uv_index"]))
        self.assertTrue(pd.isna(forecast.records.loc[0, "uv_index"]))
        self.assertEqual(observation.data_kind, "observation")
        self.assertEqual(forecast.data_kind, "forecast")
        self.assertEqual(str(forecast.records["valid_time_london"].dt.tz), "Europe/London")

    def test_existing_normalizer_and_historical_reader_feed_the_same_pipeline(self) -> None:
        weather = convert_hourly_response(
            {"hourly": {"time": ["2024-04-01T00:00"], "uv_index": [None]}},
            ["uv_index"], "weather",
        )
        air = convert_hourly_response(
            {"hourly": {"time": ["2024-04-01T00:00"], "us_aqi": [30]}},
            ["us_aqi"], "air quality",
        )
        operational = merge_weather_and_air_quality(weather, air)
        era5 = pd.DataFrame({
            "valid_time_utc": ["2024-03-31T23:00:00Z"],
            "temperature_2m": [None],
            "precipitation": [0.0],
            "relative_humidity_2m": [60.0],
            "wind_speed_10m": [10.0],
            "wind_direction_10m": [180.0],
        })
        with patch("src.features.historical_dataset.pd.read_csv", return_value=era5):
            historical = read_era5(Path("unused.csv"))
        online = self.transform(operational, "forecast", "valid_time_utc")
        offline = self.transform(historical, "observation", "timestamp_utc")
        pd.testing.assert_frame_equal(online.model_input, offline.model_input)
        pd.testing.assert_frame_equal(online.records, operational)
        pd.testing.assert_frame_equal(offline.records, historical)
        self.assertTrue(pd.isna(online.records.loc[0, "uv_index"]))
        self.assertTrue(pd.isna(offline.records.loc[0, "temperature_2m"]))

    def test_source_values_and_targets_cannot_leak_into_model_input(self) -> None:
        result = self.transform(self.observations, "observation", "timestamp_utc")
        changed = self.observations.copy()
        changed["uv_index"] = 999.0
        changed["target_uv_index_t24"] = 999.0
        pd.testing.assert_frame_equal(
            result.model_input,
            self.transform(changed, "observation", "timestamp_utc").model_input,
        )
        self.assertEqual(result.model_input.columns.tolist(), ["timestamp_utc", "hour", "day_of_week"])
        for name in ("target_uv_index_t24", "uv_index", "era5_temperature_2m_c"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Unapproved"):
                self.transform(self.observations, "observation", "timestamp_utc", features=[name])
        estimator = Mock()
        GuardedForecastModel(estimator, "uv", ["hour", "day_of_week"]).predict(result.model_input)
        self.assertEqual(estimator.predict.call_args.args[0].columns.tolist(), ["hour", "day_of_week"])

    def test_conflicting_declared_source_kind_is_rejected(self) -> None:
        bad = self.forecasts.copy()
        bad.loc[0, "weather_data_kind"] = "observation"
        with self.assertRaisesRegex(ValueError, "conflicts"):
            self.transform(bad, "forecast", "valid_time_utc")
        with self.assertRaisesRegex(ValueError, "data_kind"):
            self.transform(self.forecasts, "other", "valid_time_utc")


if __name__ == "__main__":
    unittest.main()
