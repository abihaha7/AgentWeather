import hashlib
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.features.aqi_candidate import AQI_TARGETS
from src.features.forecast_feature_policy import FEATURE_POLICIES
from src.features.historical_qa import inspect_multihorizon_weather_targets
from src.features.multihorizon_contract import (
    HORIZONS,
    HORIZON_TARGET_SPECS,
    METRIC_SPECS,
    available_horizon_targets,
    metric_target_specs,
)
from src.features.multihorizon_targets import (
    REUSED_TARGET_METRICS,
    build_weather_horizon_targets,
    inspect_reused_horizon_targets,
    inspect_weather_horizon_targets,
    validate_hourly_utc_timeline,
)
from src.features.uv_candidate import UV_TARGETS


ROOT = Path(__file__).resolve().parents[1]
CANONICAL = (
    ROOT
    / "data"
    / "historical"
    / "forecasting"
    / "london_historical_forecasting_2023_2025.csv"
)
AQI = CANONICAL.parent / "aqi_candidate_v1" / "london_cams_aqi_2023_2024_v1.csv"
UV = CANONICAL.parent / "uv_candidate_v1" / "london_nasa_power_uv_2023_2024_v1.csv"

LEGACY_T24 = {
    "aqi": "target_aqi_estimate_t24",
    "temperature": "target_temperature_t24_c",
    "precipitation": "target_precipitation_t24_mm",
    "rain_probability": "rain_event_t24",
    "humidity": "target_humidity_t24_pct",
    "uv": "target_uv_index_t24",
    "wind_speed": "target_wind_speed_t24_kmh",
    "wind_direction": "target_wind_direction_t24_deg",
}


def weather_fixture(periods: int = 72) -> pd.DataFrame:
    times = pd.date_range(
        "2024-01-01T00:00:00Z",
        periods=periods,
        freq="h",
        tz="UTC",
    )
    return pd.DataFrame({
        "timestamp_utc": times,
        "existing_derived_feature": np.arange(periods, dtype=float),
        "era5_temperature_2m_c": np.arange(periods, dtype=float) / 10,
        "era5_precipitation_mm": np.where(
            np.arange(periods) % 4 == 0,
            0.1,
            0.0,
        ),
        "era5_relative_humidity_2m_pct": np.arange(periods, dtype=float) % 100,
        "era5_wind_speed_10m_kmh": np.arange(periods, dtype=float) / 2,
        "era5_wind_direction_10m_deg": (np.arange(periods) * 7.0) % 360,
    })


class MultihorizonContractTests(unittest.TestCase):
    def test_contract_contains_all_eight_metrics_and_192_leads(self) -> None:
        self.assertEqual(len(METRIC_SPECS), 8)
        self.assertEqual(len(HORIZON_TARGET_SPECS), 192)
        self.assertEqual(len(available_horizon_targets()), 192)
        self.assertEqual(
            sum(len(metric_target_specs(metric)) for metric in METRIC_SPECS),
            192,
        )

    def test_legacy_t24_names_and_calendar_policy_are_preserved(self) -> None:
        for metric, expected in LEGACY_T24.items():
            with self.subTest(metric=metric):
                specs = metric_target_specs(metric)
                self.assertEqual(specs[-1].target_column, expected)
                self.assertEqual(specs[-1].lead, 24)
                self.assertEqual(
                    specs[-1].input_features,
                    tuple(FEATURE_POLICIES[specs[-1].feature_policy]),
                )

    def test_invalid_metric_or_lead_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown"):
            metric_target_specs("not_a_metric")
        with self.assertRaisesRegex(ValueError, "between 1 and 24"):
            METRIC_SPECS["temperature"].target_name(0)
        with self.assertRaisesRegex(ValueError, "between 1 and 24"):
            METRIC_SPECS["temperature"].target_name(25)


class WeatherHorizonTargetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.frame = weather_fixture()

    def test_every_generated_weather_label_uses_exact_origin_plus_lead(self) -> None:
        generated = build_weather_horizon_targets(self.frame)
        lookup = self.frame.set_index("timestamp_utc")
        for metric in (
            "temperature",
            "precipitation",
            "humidity",
            "wind_speed",
            "wind_direction",
        ):
            specs = metric_target_specs(metric)
            for spec in specs:
                with self.subTest(metric=metric, lead=spec.lead):
                    for position, origin in enumerate(generated["timestamp_utc"]):
                        target_time = origin + pd.Timedelta(hours=spec.lead)
                        actual = generated.at[position, spec.target_column]
                        expected = (
                            lookup.at[target_time, spec.source_column]
                            if target_time in lookup.index
                            else np.nan
                        )
                        if pd.isna(expected):
                            self.assertTrue(pd.isna(actual))
                        else:
                            self.assertEqual(actual, expected)

    def test_rain_targets_are_exact_hour_events_and_preserve_missing(self) -> None:
        frame = self.frame.copy()
        frame.loc[10, "era5_precipitation_mm"] = np.nan
        generated = build_weather_horizon_targets(frame)
        for lead in HORIZONS:
            target = generated[f"rain_event_t{lead:02d}"]
            expected = (
                frame["era5_precipitation_mm"]
                .shift(-lead)
                .ge(0.1)
                .where(frame["era5_precipitation_mm"].shift(-lead).notna())
            )
            pd.testing.assert_series_equal(
                target,
                expected,
                check_names=False,
                check_dtype=False,
            )
        self.assertEqual(generated.loc[7, "rain_event_t01"], 0.0 if frame.loc[8, "era5_precipitation_mm"] < 0.1 else 1.0)
        self.assertTrue(pd.isna(generated.loc[9, "rain_event_t01"]))

    def test_builder_preserves_input_and_existing_derived_columns(self) -> None:
        original = self.frame.copy(deep=True)
        generated = build_weather_horizon_targets(self.frame)
        pd.testing.assert_frame_equal(self.frame, original)
        pd.testing.assert_frame_equal(
            generated[self.frame.columns],
            self.frame,
        )
        self.assertIn("existing_derived_feature", generated)

    def test_existing_t24_targets_are_not_overwritten_and_must_match(self) -> None:
        frame = build_weather_horizon_targets(self.frame)
        before = frame.copy(deep=True)
        rebuilt = build_weather_horizon_targets(frame)
        pd.testing.assert_frame_equal(rebuilt, before)
        for metric in (
            "temperature",
            "precipitation",
            "rain_probability",
            "humidity",
            "wind_speed",
            "wind_direction",
        ):
            target = LEGACY_T24[metric]
            pd.testing.assert_series_equal(rebuilt[target], frame[target])

        corrupt = frame.copy()
        target = LEGACY_T24["temperature"]
        position = corrupt[target].first_valid_index()
        corrupt.at[position, target] += 1
        with self.assertRaisesRegex(ValueError, "origin timestamp"):
            build_weather_horizon_targets(corrupt)

    def test_timeline_rejects_naive_unsorted_duplicate_and_gapped_sources(self) -> None:
        invalid = []
        naive = self.frame.copy()
        naive["timestamp_utc"] = naive["timestamp_utc"].dt.tz_localize(None)
        invalid.append(naive)
        unsorted = self.frame.copy()
        unsorted.loc[[0, 1], "timestamp_utc"] = unsorted.loc[
            [1, 0], "timestamp_utc"
        ].to_numpy()
        invalid.append(unsorted)
        duplicate = self.frame.copy()
        duplicate.loc[1, "timestamp_utc"] = duplicate.loc[0, "timestamp_utc"]
        invalid.append(duplicate)
        invalid.append(self.frame.drop(index=10).reset_index(drop=True))
        for frame in invalid:
            with self.subTest(index=list(frame.index[:3])):
                with self.assertRaises(ValueError):
                    validate_hourly_utc_timeline(frame)

    def test_qa_is_available_through_existing_target_qa_module(self) -> None:
        generated = build_weather_horizon_targets(self.frame)
        direct = inspect_weather_horizon_targets(generated)
        wrapper = inspect_multihorizon_weather_targets(generated)
        self.assertEqual(wrapper, direct)
        self.assertEqual(direct.row_count, len(generated))
        self.assertEqual(len(direct.target_coverage), 144)

    def test_qa_detects_value_missingness_and_unneeded_labels(self) -> None:
        generated = build_weather_horizon_targets(self.frame)
        changed = generated.copy()
        target = "target_temperature_t01_c"
        valid_position = changed[target].first_valid_index()
        changed.at[valid_position, target] = np.nan
        with self.assertRaisesRegex(ValueError, "missing a value"):
            inspect_weather_horizon_targets(changed)

        extra = generated.copy()
        final = "target_temperature_t01_c"
        extra.at[len(extra) - 1, final] = 999.0
        with self.assertRaisesRegex(ValueError, "without an available"):
            inspect_weather_horizon_targets(extra)


class ExistingCandidateTests(unittest.TestCase):
    def test_real_weather_targets_validate_and_t24_matches(self) -> None:
        before = hashlib.sha256(CANONICAL.read_bytes()).hexdigest()
        frame = pd.read_csv(CANONICAL, engine="python")
        frame["timestamp_utc"] = pd.to_datetime(frame["timestamp_utc"], utc=True)
        generated = build_weather_horizon_targets(frame)
        qa = inspect_weather_horizon_targets(generated)
        self.assertEqual(qa.row_count, 26304)
        for metric in (
            "temperature",
            "precipitation",
            "humidity",
            "wind_speed",
            "wind_direction",
        ):
            target = LEGACY_T24[metric]
            pd.testing.assert_series_equal(
                generated[target],
                frame[target],
                check_names=False,
            )
        self.assertEqual(hashlib.sha256(CANONICAL.read_bytes()).hexdigest(), before)

    def test_real_aqi_and_uv_lead_targets_are_reused_without_changes(self) -> None:
        protected = (AQI, UV)
        before = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in protected
        }
        aqi = pd.read_csv(AQI, engine="python")
        uv = pd.read_csv(UV, engine="python")
        aqi["timestamp_utc"] = pd.to_datetime(aqi["timestamp_utc"], utc=True)
        uv["timestamp_utc"] = pd.to_datetime(uv["timestamp_utc"], utc=True)

        self.assertEqual(
            len(inspect_reused_horizon_targets(aqi, "aqi")),
            24,
        )
        self.assertEqual(
            len(inspect_reused_horizon_targets(uv, "uv")),
            24,
        )
        self.assertEqual(tuple(AQI_TARGETS), tuple(
            spec.target_column for spec in metric_target_specs("aqi")
        ))
        self.assertEqual(tuple(UV_TARGETS), tuple(
            spec.target_column for spec in metric_target_specs("uv")
        ))
        self.assertEqual(
            tuple(REUSED_TARGET_METRICS),
            ("aqi", "uv"),
        )
        self.assertEqual(
            {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in protected},
            before,
        )


if __name__ == "__main__":
    unittest.main()
