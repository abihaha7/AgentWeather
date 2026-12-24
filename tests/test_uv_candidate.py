import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd

from scripts.build_uv_candidate import build_candidate
from scripts.download_nasa_power_uv import fetch_uv
from src.features.forecast_feature_policy import FEATURE_POLICIES, validate_feature_names
from src.features.uv_candidate import (
    UV_METHOD_VERSION,
    UV_SOURCE_COLUMN,
    UV_TARGETS,
    build_uv_candidate,
    inspect_uv_targets,
    plan_uv_split,
)


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "historical" / "uv" / "london_nasa_power_uv_2023_2025.csv"
SNAPSHOT_METADATA = SNAPSHOT.with_suffix(".metadata.json")
CANONICAL = ROOT / "data" / "historical" / "forecasting" / "london_historical_forecasting_2023_2025.csv"
AQI_CANDIDATE = ROOT / "data" / "historical" / "forecasting" / "aqi_candidate_v1" / "london_cams_aqi_2023_2024_v1.csv"
EXPECTED_MISSING = (
    pd.Timestamp("2023-12-12T13:00:00Z"),
    pd.Timestamp("2024-12-01T12:00:00Z"),
)


def source_metadata() -> dict[str, object]:
    return {
        "provider": "NASA POWER",
        "parameter": "ALLSKY_SFC_UV_INDEX",
        "source": "CERES SYN1DEG",
        "spatial_resolution": "1 degree latitude x 1 degree longitude",
        "units": "UV Index (dimensionless; erythemal W/m2 x 40)",
        "source_timestamp": "UTC start of hourly averaging interval",
        "timestamp_utc": "end of hourly averaging interval, source timestamp plus one hour",
        "classification": "satellite/model-derived gridded estimate, not station observation",
        "availability": "retrospective target/reference only; not a contemporaneous feature",
    }


def fixture() -> pd.DataFrame:
    times = pd.date_range("2023-01-01", "2025-01-01", inclusive="left", freq="h", tz="UTC")
    values = np.ones(len(times), dtype=float)
    for missing in EXPECTED_MISSING:
        values[times.get_loc(missing)] = np.nan
    return pd.DataFrame({"timestamp_utc": times, UV_SOURCE_COLUMN: values})


class UVCandidateTests(unittest.TestCase):
    def test_source_hour_shifted_once_before_candidate_construction(self) -> None:
        def fake_get(_url, *, params, timeout):
            first = pd.Timestamp(params["start"], tz="UTC")
            last = pd.Timestamp(params["end"], tz="UTC") + pd.Timedelta(hours=23)
            times = pd.date_range(first, last, freq="h")
            values = {time.strftime("%Y%m%d%H"): 0.0 for time in times}
            if "2022123123" in values:
                values["2022123123"] = 7.0
            payload = {
                "header": {
                    "time_standard": "UTC", "api": {"version": "test"},
                    "sources": ["SYN1DEG"], "fill_value": -999,
                },
                "parameters": {"ALLSKY_SFC_UV_INDEX": {"units": "W m-2 x 40"}},
                "properties": {"parameter": {"ALLSKY_SFC_UV_INDEX": values}},
            }
            response = Mock()
            response.json.return_value = payload
            return response

        with patch("scripts.download_nasa_power_uv.requests.get", side_effect=fake_get):
            snapshot, _ = fetch_uv()
        self.assertEqual(snapshot.loc[0, "timestamp_utc"], pd.Timestamp("2023-01-01T00:00Z"))
        self.assertEqual(snapshot.loc[0, "uv_index"], 7.0)
        self.assertEqual(snapshot.loc[1, "uv_index"], 0.0)

    def test_real_snapshot_hash_provenance_counts_and_protected_files(self) -> None:
        protected = (SNAPSHOT, SNAPSHOT_METADATA, CANONICAL, AQI_CANDIDATE)
        before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}
        candidate, metadata = build_candidate()
        qa = inspect_uv_targets(candidate)
        plan = plan_uv_split(candidate, FEATURE_POLICIES["uv"])
        after = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}

        self.assertEqual(before, after)
        self.assertEqual(metadata["method_version"], UV_METHOD_VERSION)
        self.assertEqual(metadata["source_provenance"]["parameter"], "ALLSKY_SFC_UV_INDEX")
        self.assertEqual(metadata["source_provenance"]["spatial_resolution"], "1 degree latitude x 1 degree longitude")
        self.assertFalse(metadata["timestamp_handling"]["additional_shift_applied"])
        self.assertFalse(metadata["timestamp_handling"]["physical_interval_boundaries_independently_verified"])
        self.assertEqual(qa.row_count, 17544)
        self.assertEqual(qa.valid_source_values, 17542)
        self.assertEqual(qa.missing_source_values, 2)
        self.assertEqual(qa.target_coverage[UV_TARGETS[-1]].present, 17518)
        self.assertEqual(plan.train_windows, 8712)
        self.assertEqual(plan.validation_windows, 8736)
        self.assertEqual(plan.embargoed_rows, 24)

    def test_saved_interval_end_timestamps_are_not_shifted_again(self) -> None:
        source = fixture()
        candidate = build_uv_candidate(source, source_metadata())
        index = source.index[source["timestamp_utc"].eq(pd.Timestamp("2023-12-12T12:00Z"))][0]
        self.assertEqual(candidate.loc[index, UV_SOURCE_COLUMN], 1.0)
        self.assertTrue(pd.isna(candidate.loc[index, UV_TARGETS[0]]))
        self.assertEqual(candidate.loc[index - 1, UV_TARGETS[0]], 1.0)
        self.assertEqual(candidate.loc[index, "timestamp_utc"], pd.Timestamp("2023-12-12T12:00Z"))

    def test_every_lead_is_exactly_aligned_and_preserves_missing_targets(self) -> None:
        candidate = build_uv_candidate(fixture(), source_metadata())
        source = candidate[UV_SOURCE_COLUMN]
        times = candidate["timestamp_utc"]
        for lead, column in enumerate(UV_TARGETS, 1):
            target_times = times + pd.Timedelta(hours=lead)
            expected = source.shift(-lead).where(target_times < pd.Timestamp("2025-01-01T00:00Z"))
            pd.testing.assert_series_equal(
                candidate[column], expected, check_names=False
            )
            self.assertTrue(candidate[column].tail(lead).isna().all())
            self.assertTrue(pd.notna(candidate[column].iloc[-lead - 1]))
        for missing in EXPECTED_MISSING:
            for lead, column in enumerate(UV_TARGETS, 1):
                origin = missing - pd.Timedelta(hours=lead)
                self.assertTrue(pd.isna(candidate.loc[candidate["timestamp_utc"].eq(origin), column].iloc[0]))

    def test_exact_t24_target_counts_and_year_boundary(self) -> None:
        candidate = build_uv_candidate(fixture(), source_metadata())
        qa = inspect_uv_targets(candidate)
        self.assertEqual(qa.target_coverage[UV_TARGETS[-1]].present, 17518)
        self.assertEqual(
            candidate.loc[candidate["timestamp_utc"].dt.year.eq(2023), UV_TARGETS[-1]].notna().sum(),
            8759,
        )
        self.assertEqual(
            candidate.loc[candidate["timestamp_utc"].dt.year.eq(2024), UV_TARGETS[-1]].notna().sum(),
            8759,
        )
        year_end = pd.Timestamp("2025-01-01T00:00Z")
        for lead, column in enumerate(UV_TARGETS, 1):
            last_valid_origin = year_end - pd.Timedelta(hours=lead + 1)
            first_invalid_origin = last_valid_origin + pd.Timedelta(hours=1)
            self.assertTrue(
                candidate.loc[
                    candidate["timestamp_utc"] >= first_invalid_origin, column
                ].isna().all()
            )
            self.assertTrue(
                pd.notna(
                    candidate.loc[
                        candidate["timestamp_utc"].eq(last_valid_origin), column
                    ].iloc[0]
                )
            )

    def test_complete_windows_and_embargo_boundaries(self) -> None:
        candidate = build_uv_candidate(fixture(), source_metadata())
        plan = plan_uv_split(candidate, ("hour", "day_of_week"))
        self.assertEqual(plan.train_windows, 8712)
        self.assertEqual(plan.validation_windows, 8736)
        self.assertEqual(plan.qa.complete_windows, 17472)
        self.assertEqual(plan.embargoed_rows, 24)
        self.assertEqual(plan.train_inputs["timestamp_utc"].iloc[-1], pd.Timestamp("2023-12-30T23:00Z"))
        self.assertEqual(plan.validation_inputs["timestamp_utc"].iloc[0], pd.Timestamp("2024-01-01T00:00Z"))
        self.assertEqual(plan.validation_inputs["timestamp_utc"].iloc[-1], pd.Timestamp("2024-12-30T23:00Z"))
        self.assertEqual(plan.train_inputs.columns.tolist(), ["timestamp_utc", "hour", "day_of_week"])

    def test_historical_and_provider_uv_are_rejected_as_model_features(self) -> None:
        self.assertEqual(FEATURE_POLICIES["uv"], FEATURE_POLICIES["weather"])
        for feature in (
            UV_SOURCE_COLUMN,
            "uv_index",
            "open_meteo_uv_index",
            "target_uv_index_t01",
            "target_uv_index_t24",
        ):
            with self.subTest(feature=feature), self.assertRaisesRegex(ValueError, "Unapproved"):
                validate_feature_names("uv", [feature])

    def test_invalid_values_and_bad_timestamp_layout_are_rejected(self) -> None:
        for bad in (-1.0, np.inf, "bad", True):
            frame = fixture()
            frame[UV_SOURCE_COLUMN] = frame[UV_SOURCE_COLUMN].astype(object)
            frame.loc[10, UV_SOURCE_COLUMN] = bad
            with self.subTest(value=bad), self.assertRaises(ValueError):
                build_uv_candidate(frame, source_metadata())
        frame = fixture()
        frame.loc[1, "timestamp_utc"] = frame.loc[0, "timestamp_utc"]
        with self.assertRaisesRegex(ValueError, "continuous"):
            build_uv_candidate(frame, source_metadata())
        frame = fixture()
        frame["timestamp_utc"] = frame["timestamp_utc"].dt.tz_localize(None)
        with self.assertRaisesRegex(ValueError, "timezone-aware UTC"):
            build_uv_candidate(frame, source_metadata())

    def test_target_qa_detects_alignment_changes(self) -> None:
        candidate = build_uv_candidate(fixture(), source_metadata())
        changed = candidate.copy()
        changed.loc[100, UV_TARGETS[0]] += 1
        with self.assertRaisesRegex(ValueError, "aligned"):
            inspect_uv_targets(changed)
        changed = candidate.copy()
        changed.loc[100, UV_TARGETS[0]] = np.nan
        with self.assertRaisesRegex(ValueError, "missing a source value"):
            inspect_uv_targets(changed)


if __name__ == "__main__":
    unittest.main()
