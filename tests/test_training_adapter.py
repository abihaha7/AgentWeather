import hashlib
import unittest
from pathlib import Path

import pandas as pd

from src.features.forecast_feature_policy import FEATURE_POLICIES
from src.features.multihorizon_contract import (
    HORIZONS,
    HORIZON_TARGET_SPECS,
    METRIC_SPECS,
)
from src.features.multihorizon_targets import build_weather_horizon_targets
from src.features.training_adapter import (
    AQI_DATASET,
    CANONICAL_DATASET,
    TARGET_SPECS,
    UV_DATASET,
    assemble_horizon_training_data,
    assemble_training_data,
    available_horizon_targets,
    available_targets,
    build_horizon_split_masks,
    load_training_sources,
    load_training_sources_with_hashes,
)


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_COUNTS = {
    "target_aqi_estimate_t24": (8736, 8760),
    "target_temperature_t24_c": (8736, 8760),
    "target_precipitation_t24_mm": (8736, 8760),
    "rain_event_t24": (8736, 8760),
    "target_humidity_t24_pct": (8736, 8760),
    "target_uv_index_t24": (8735, 8759),
    "target_wind_speed_t24_kmh": (8736, 8760),
    "target_wind_direction_t24_deg": (8736, 8760),
}
PROTECTED = (CANONICAL_DATASET, AQI_DATASET, UV_DATASET)


class TrainingAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.hashes = {
            path: hashlib.sha256(path.read_bytes()).hexdigest() for path in PROTECTED
        }
        cls.sources = load_training_sources()

    def test_exposes_exactly_the_eight_required_targets(self) -> None:
        self.assertEqual(available_targets(), tuple(EXPECTED_COUNTS))
        self.assertEqual(set(TARGET_SPECS), set(EXPECTED_COUNTS))

    def test_hashed_loader_preserves_validated_source_contents(self) -> None:
        sources, hashes = load_training_sources_with_hashes()
        for expected, actual in zip(self.sources, sources):
            pd.testing.assert_frame_equal(expected, actual)
        self.assertEqual(
            hashes,
            {
                "weather": self.hashes[CANONICAL_DATASET],
                "aqi": self.hashes[AQI_DATASET],
                "uv": self.hashes[UV_DATASET],
            },
        )

    def test_reconciled_training_validation_and_embargo_counts(self) -> None:
        for name, (training, validation) in EXPECTED_COUNTS.items():
            with self.subTest(target=name):
                assembled = assemble_training_data(self.sources, name, ("hour",))
                self.assertEqual(len(assembled.train.X), training)
                self.assertEqual(len(assembled.validation.X), validation)
                self.assertEqual(assembled.counts.embargo_rows, 24)
                self.assertEqual(assembled.counts.targets_entering_2025, 24)
                self.assertEqual(
                    assembled.train.timestamp_utc.iloc[-1],
                    pd.Timestamp("2023-12-30T23:00Z"),
                )
                self.assertEqual(
                    assembled.validation.timestamp_utc.iloc[0],
                    pd.Timestamp("2024-01-01T00:00Z"),
                )
                self.assertEqual(
                    assembled.validation.timestamp_utc.iloc[-1],
                    pd.Timestamp("2024-12-30T23:00Z"),
                )

    def test_aqi_uv_and_weather_missingness_is_metric_specific(self) -> None:
        aqi = assemble_training_data(
            self.sources, "target_aqi_estimate_t24", ("hour",)
        )
        uv = assemble_training_data(
            self.sources, "target_uv_index_t24", ("hour",)
        )
        temperature = assemble_training_data(
            self.sources, "target_temperature_t24_c", ("hour",)
        )
        self.assertEqual(aqi.counts.eligible_t24_targets, 17520)
        self.assertEqual(aqi.counts.training_missing_targets, 0)
        self.assertEqual(aqi.counts.validation_missing_targets, 0)
        self.assertEqual(uv.counts.eligible_t24_targets, 17518)
        self.assertEqual(uv.counts.training_missing_targets, 1)
        self.assertEqual(uv.counts.validation_missing_targets, 1)
        self.assertEqual(temperature.counts.eligible_t24_targets, 17520)

    def test_source_and_target_alignment_is_exact_at_t24(self) -> None:
        checks = (
            ("target_aqi_estimate_t24", self.sources.aqi, "epa_aqi_estimate"),
            (
                "target_uv_index_t24",
                self.sources.uv,
                "nasa_power_uv_index",
            ),
            (
                "target_temperature_t24_c",
                self.sources.weather,
                "era5_temperature_2m_c",
            ),
        )
        for target, frame, source in checks:
            with self.subTest(target=target):
                assembled = assemble_training_data(
                    self.sources, target, ("hour",)
                )
                combined_times = pd.concat(
                    [
                        assembled.train.timestamp_utc,
                        assembled.validation.timestamp_utc,
                    ],
                    ignore_index=True,
                )
                combined_y = pd.concat(
                    [assembled.train.y, assembled.validation.y], ignore_index=True
                )
                expected = frame.set_index("timestamp_utc")[source].reindex(
                    combined_times + pd.Timedelta(hours=24)
                ).reset_index(drop=True)
                pd.testing.assert_series_equal(
                    combined_y, expected, check_names=False, check_dtype=False
                )

    def test_rain_event_is_exact_threshold_binary_and_not_window_target(self) -> None:
        assembled = assemble_training_data(
            self.sources, "rain_event_t24", ("hour",)
        )
        y = pd.concat([assembled.train.y, assembled.validation.y], ignore_index=True)
        self.assertTrue(y.isin((0, 1)).all())
        self.assertEqual(assembled.spec.task, "classification")
        times = pd.concat(
            [assembled.train.timestamp_utc, assembled.validation.timestamp_utc],
            ignore_index=True,
        )
        weather = self.sources.weather.set_index("timestamp_utc")
        exact = weather.loc[
            times, "target_precipitation_t24_mm"
        ].ge(0.1).astype("int64").reset_index(drop=True)
        window = weather.loc[
            times, "target_rain_any_hour_t1_to_t24"
        ].astype("int64").reset_index(drop=True)
        pd.testing.assert_series_equal(y, exact, check_names=False, check_dtype=False)
        self.assertGreater(int(y.ne(window).sum()), 0)

    def test_only_approved_calendar_features_are_in_x(self) -> None:
        for name, spec in TARGET_SPECS.items():
            with self.subTest(target=name):
                assembled = assemble_training_data(self.sources, name)
                self.assertEqual(
                    assembled.train.X.columns.tolist(),
                    list(("hour", "day", "day_of_week", "month", "weekend",
                          "hour_sin", "hour_cos", "day_of_week_sin",
                          "day_of_week_cos", "month_sin", "month_cos")),
                )
                self.assertNotIn("timestamp_utc", assembled.train.X.columns)
                self.assertNotIn(spec.target_column, assembled.train.X.columns)
                self.assertNotIn(spec.source_column, assembled.train.X.columns)

    def test_unapproved_source_and_target_columns_are_rejected(self) -> None:
        for features in (
            ("target_temperature_t24_c",),
            ("era5_temperature_2m_c",),
            ("nasa_power_uv_index",),
            ("timestamp_utc",),
        ):
            with self.subTest(features=features), self.assertRaisesRegex(
                ValueError, "Unapproved"
            ):
                assemble_training_data(
                    self.sources, "target_temperature_t24_c", features
                )

    def test_wind_direction_preserves_degrees_and_circular_metadata(self) -> None:
        assembled = assemble_training_data(
            self.sources, "target_wind_direction_t24_deg", ("hour",)
        )
        self.assertTrue(assembled.spec.circular)
        self.assertTrue(
            assembled.train.y.between(1.0, 360.0).all()
            and assembled.validation.y.between(1.0, 360.0).all()
        )
        self.assertNotIn("wind_direction_sin", assembled.train.X.columns)
        self.assertNotIn("wind_direction_cos", assembled.train.X.columns)

    def test_source_files_are_not_modified(self) -> None:
        after = {
            path: hashlib.sha256(path.read_bytes()).hexdigest() for path in PROTECTED
        }
        self.assertEqual(after, self.hashes)

    def test_exposes_all_192_horizon_targets_without_changing_legacy_targets(self) -> None:
        self.assertEqual(len(available_horizon_targets()), 192)
        self.assertEqual(
            set(available_horizon_targets()),
            set(HORIZON_TARGET_SPECS),
        )
        self.assertEqual(available_targets(), tuple(EXPECTED_COUNTS))
        self.assertEqual(set(TARGET_SPECS), set(EXPECTED_COUNTS))
        for metric, definition in METRIC_SPECS.items():
            self.assertEqual(
                {
                    HORIZON_TARGET_SPECS[definition.target_name(lead)].lead
                    for lead in HORIZONS
                },
                set(HORIZONS),
            )

    def test_horizon_adapter_preserves_common_origins_and_11_features(self) -> None:
        horizon_sources = self.sources._replace(
            weather=build_weather_horizon_targets(self.sources.weather)
        )
        for target in available_horizon_targets():
            spec = HORIZON_TARGET_SPECS[target]
            metric = spec.metric
            with self.subTest(metric=metric, lead=spec.lead, target=target):
                assembled = assemble_horizon_training_data(
                    horizon_sources,
                    target,
                )
                self.assertEqual(
                    assembled.train.X.columns.tolist(),
                    list(FEATURE_POLICIES[assembled.spec.feature_policy]),
                )
                self.assertEqual(
                    assembled.validation.X.columns.tolist(),
                    list(FEATURE_POLICIES[assembled.spec.feature_policy]),
                )
                self.assertEqual(len(assembled.train.X.columns), 11)
                self.assertEqual(
                    assembled.train.timestamp_utc.iloc[-1],
                    pd.Timestamp("2023-12-30T23:00Z"),
                )
                self.assertEqual(
                    assembled.validation.timestamp_utc.iloc[0],
                    pd.Timestamp("2024-01-01T00:00Z"),
                )
                self.assertEqual(
                    assembled.validation.timestamp_utc.iloc[-1],
                    pd.Timestamp("2024-12-30T23:00Z"),
                )
                pd.testing.assert_series_equal(
                    assembled.train.target_timestamp_utc,
                    assembled.train.timestamp_utc
                    + pd.Timedelta(hours=spec.lead),
                    check_names=False,
                )
                pd.testing.assert_series_equal(
                    assembled.validation.target_timestamp_utc,
                    assembled.validation.timestamp_utc
                    + pd.Timedelta(hours=spec.lead),
                    check_names=False,
                )

    def test_horizon_t24_matches_legacy_training_and_validation_exactly(self) -> None:
        for target in TARGET_SPECS:
            with self.subTest(target=target):
                legacy = assemble_training_data(self.sources, target)
                horizon = assemble_horizon_training_data(
                    self.sources,
                    target,
                )
                pd.testing.assert_series_equal(
                    legacy.train.timestamp_utc,
                    horizon.train.timestamp_utc,
                )
                pd.testing.assert_series_equal(
                    legacy.validation.timestamp_utc,
                    horizon.validation.timestamp_utc,
                )
                pd.testing.assert_frame_equal(
                    legacy.train.X,
                    horizon.train.X,
                )
                pd.testing.assert_frame_equal(
                    legacy.validation.X,
                    horizon.validation.X,
                )
                pd.testing.assert_series_equal(
                    legacy.train.y,
                    horizon.train.y,
                    check_dtype=False,
                )
                pd.testing.assert_series_equal(
                    legacy.validation.y,
                    horizon.validation.y,
                    check_dtype=False,
                )
                self.assertEqual(legacy.counts, horizon.counts)

    def test_horizon_adapter_preserves_missing_labels_without_imputation(self) -> None:
        uv_t24 = assemble_horizon_training_data(
            self.sources,
            "target_uv_index_t24",
        )
        self.assertEqual(uv_t24.counts.training_rows, 8735)
        self.assertEqual(uv_t24.counts.validation_rows, 8759)
        self.assertEqual(uv_t24.counts.training_missing_targets, 1)
        self.assertEqual(uv_t24.counts.validation_missing_targets, 1)
        self.assertTrue(uv_t24.train.y.notna().all())
        self.assertTrue(uv_t24.validation.y.notna().all())

    def test_horizon_split_masks_preserve_common_origin_ranges(self) -> None:
        times = pd.date_range(
            "2023-12-30T00:00:00Z",
            "2025-01-01T01:00:00Z",
            freq="h",
            tz="UTC",
        )
        present = pd.Series(True, index=range(len(times)))
        for lead in (1, 23, 24):
            masks = build_horizon_split_masks(times, present, lead)
            self.assertEqual(
                times[masks.training][-1],
                pd.Timestamp("2023-12-30T23:00:00Z"),
            )
            self.assertEqual(
                times[masks.validation][0],
                pd.Timestamp("2024-01-01T00:00:00Z"),
            )
            self.assertEqual(
                times[masks.validation][-1],
                pd.Timestamp("2024-12-30T23:00:00Z"),
            )
            self.assertFalse(
                (
                    times[masks.validation]
                    >= pd.Timestamp("2024-12-31T00:00:00Z")
                ).any()
            )
            self.assertFalse(
                (times[masks.validation] + pd.Timedelta(hours=lead)
                 >= pd.Timestamp("2025-01-01T00:00:00Z")).any()
            )


if __name__ == "__main__":
    unittest.main()
