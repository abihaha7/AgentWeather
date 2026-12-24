import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from scripts import build_aqi_candidate as builder
from src.features.aqi_candidate import (
    AQI_METHOD_VERSION, AQI_TARGETS, POLLUTANTS, build_aqi_candidate,
)
from src.features.epa_aqi import calculate_hourly_aqi
from src.features.forecast_feature_policy import validate_feature_names
from src.features.historical_qa import inspect_aqi_targets, plan_aqi_split


def fixture() -> pd.DataFrame:
    times = pd.date_range("2023-12-29", "2024-01-04", freq="h", tz="UTC")
    frame = pd.DataFrame({"timestamp_utc": times})
    for source, _ in POLLUTANTS.values():
        frame[source] = 10.0
    return frame


class AQICandidateTests(unittest.TestCase):
    def test_revised_breakpoints_are_consistent_and_legacy_is_preserved(self) -> None:
        for date in ("2023-01-01", "2024-05-05"):
            frame = pd.DataFrame({
                "timestamp_utc": pd.date_range(date, periods=48, freq="h", tz="UTC"),
                "cams_pm25_ug_m3": 10.0,
                "cams_pm10_ug_m3": 504.0,
                "cams_no2_ug_m3": 1385 * 46.0055 / 24.45 + 0.000001,
            })
            revised = calculate_hourly_aqi(frame, breakpoint_policy="may_2024")
            self.assertEqual(revised["epa_pm25_subindex"].iloc[23], 53)
            self.assertEqual(revised["epa_pm10_subindex"].iloc[23], 389)
            self.assertEqual(revised["epa_no2_subindex"].iloc[23], 335)
            if date == "2023-01-01":
                legacy = calculate_hourly_aqi(frame)
                self.assertEqual(legacy["epa_pm25_subindex"].iloc[23], 42)

    def test_revised_so2_high_pathway_is_used_in_2023(self) -> None:
        frame = pd.DataFrame({
            "timestamp_utc": pd.date_range("2023-01-01", periods=24, freq="h", tz="UTC"),
            "cams_so2_ug_m3": 1204 * 64.066 / 24.45 + 0.001,
        })
        self.assertEqual(calculate_hourly_aqi(frame)["epa_so2_subindex"].iloc[-1], 599)
        revised = calculate_hourly_aqi(frame, breakpoint_policy="may_2024")
        self.assertEqual(revised["epa_so2_subindex"].iloc[-1], 600)

    def test_strict_warmup_and_all_leads_keep_source_values(self) -> None:
        source = fixture()
        original = source.copy(deep=True)
        candidate = build_aqi_candidate(source)
        pd.testing.assert_frame_equal(source, original)
        for column, _ in POLLUTANTS.values():
            pd.testing.assert_series_equal(source[column], candidate[column])
        self.assertFalse(candidate["epa_aqi_strict_eligible"].iloc[:17].any())
        self.assertTrue(candidate["epa_aqi_strict_eligible"].iloc[17:].all())
        self.assertTrue(candidate["epa_aqi_estimate"].iloc[:17].isna().all())
        for lead, column in enumerate(AQI_TARGETS, 1):
            pd.testing.assert_series_equal(
                candidate[column], candidate["epa_aqi_estimate"].shift(-lead),
                check_names=False,
            )
        self.assertEqual(candidate.loc[16, AQI_TARGETS[0]], candidate.loc[17, "epa_aqi_estimate"])
        self.assertTrue(candidate[list(AQI_TARGETS)].iloc[-1].isna().all())
        qa = inspect_aqi_targets(candidate)
        self.assertEqual(qa.eligible, len(candidate) - 17)
        self.assertEqual(qa.complete_windows, len(candidate) - 16 - 24)

    def test_missing_and_invalid_current_inputs_never_produce_a_label(self) -> None:
        for source_column, _ in POLLUTANTS.values():
            for bad in (np.nan, -1.0, np.inf, "invalid", True):
                source = fixture()
                source[source_column] = source[source_column].astype(object)
                source.loc[30, source_column] = bad
                with self.subTest(column=source_column, bad=bad):
                    candidate = build_aqi_candidate(source)
                    self.assertFalse(candidate.loc[30, "epa_aqi_strict_eligible"])
                    self.assertTrue(pd.isna(candidate.loc[30, "epa_aqi_estimate"]))
                    self.assertTrue(pd.isna(candidate.loc[29, AQI_TARGETS[0]]))
                    if pd.isna(bad):
                        self.assertTrue(pd.isna(candidate.loc[30, source_column]))
                    else:
                        self.assertEqual(candidate.loc[30, source_column], bad)
                    qa = inspect_aqi_targets(candidate)
                    self.assertEqual(qa.invalid_inputs[source_column], int(not pd.isna(bad)))

    def test_invalid_subindex_blocks_composite_even_with_all_inputs(self) -> None:
        source = fixture()
        source.loc[30, "cams_so2_ug_m3"] = 400 * 64.066 / 24.45
        candidate = build_aqi_candidate(source)
        self.assertEqual(candidate.loc[30, "epa_aqi_estimate_valid_input_count"], 5)
        self.assertLess(candidate.loc[30, "epa_aqi_available_subindices"], 5)
        self.assertFalse(candidate.loc[30, "epa_aqi_strict_eligible"])
        self.assertTrue(pd.isna(candidate.loc[30, "epa_aqi_estimate"]))

    def test_year_end_excludes_every_lead_outside_2024(self) -> None:
        source = fixture().iloc[:48].copy()
        source["timestamp_utc"] = pd.date_range("2024-12-30", periods=48, freq="h", tz="UTC")
        candidate = build_aqi_candidate(source)
        for lead, column in enumerate(AQI_TARGETS, 1):
            self.assertTrue(candidate[column].iloc[-lead:].isna().all())
            self.assertTrue(pd.notna(candidate[column].iloc[-lead - 1]))
        inspect_aqi_targets(candidate)

    def test_qa_rejects_misaligned_missing_or_ineligible_labels(self) -> None:
        candidate = build_aqi_candidate(fixture())
        for column, index, value in (
            (AQI_TARGETS[0], 20, -1.0),
            (AQI_TARGETS[23], 20, np.nan),
            ("epa_aqi_estimate", 0, 0.0),
            ("epa_aqi_strict_eligible", 20, False),
        ):
            changed = candidate.copy()
            changed.loc[index, column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                inspect_aqi_targets(changed)

    def test_timeline_rejects_gaps_duplicates_non_utc_and_2025(self) -> None:
        source = fixture()
        duplicate = source.copy()
        duplicate.loc[1, "timestamp_utc"] = duplicate.loc[0, "timestamp_utc"]
        naive = source.copy()
        naive["timestamp_utc"] = naive["timestamp_utc"].dt.tz_localize(None)
        outside = source.copy()
        outside["timestamp_utc"] += pd.Timedelta(days=731)
        for bad in (duplicate, source.drop(index=5), naive, outside):
            with self.subTest(first=bad["timestamp_utc"].iloc[0]), self.assertRaises(ValueError):
                build_aqi_candidate(bad)

    def test_split_uses_24_hour_embargo_and_only_calendar_features(self) -> None:
        candidate = build_aqi_candidate(fixture())
        plan = plan_aqi_split(candidate, AQI_TARGETS, ("hour", "day_of_week"))
        self.assertEqual(plan.embargoed_rows, 24)
        self.assertEqual(plan.train_inputs["timestamp_utc"].iloc[-1], pd.Timestamp("2023-12-30T23:00Z"))
        self.assertEqual(plan.validation_inputs["timestamp_utc"].iloc[0], pd.Timestamp("2024-01-01T00:00Z"))
        self.assertEqual(plan.train_inputs.columns.tolist(), ["timestamp_utc", "hour", "day_of_week"])
        for feature in ("cams_no2_ug_m3", "epa_aqi_estimate", "epa_aqi_strict_eligible", AQI_TARGETS[0]):
            with self.subTest(feature=feature), self.assertRaisesRegex(ValueError, "Unapproved"):
                validate_feature_names("aqi", [feature])
        with self.assertRaisesRegex(ValueError, "Unapproved"):
            plan_aqi_split(candidate, [AQI_TARGETS[0]], ["epa_aqi_estimate"])

    def test_candidate_output_cannot_replace_existing_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with patch("sys.argv", ["build_aqi_candidate.py", "--candidate-dir", temporary]), \
                 patch.object(builder, "build_candidate") as build:
                with self.assertRaises(FileExistsError):
                    builder.main()
                build.assert_not_called()

    def test_source_hash_is_checked_before_candidate_build(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "canonical.csv"
            metadata = Path(temporary) / "canonical.metadata.json"
            source.write_text("unchanged", encoding="utf-8")
            metadata.write_text(json.dumps({"dataset_sha256_csv": "not-the-source-hash"}), encoding="utf-8")
            before = hashlib.sha256(source.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                builder.build_candidate(source, metadata)
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), before)

    def test_output_metadata_records_version_and_written_file_hash(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "new-candidate"
            frame = pd.DataFrame({"timestamp_utc": ["2023-01-01T00:00:00Z"]})
            metadata = {"method_version": AQI_METHOD_VERSION, "source_dataset_sha256": "source"}
            with patch("sys.argv", ["build_aqi_candidate.py", "--candidate-dir", str(output)]), \
                 patch.object(builder, "build_candidate", return_value=(frame, metadata)):
                self.assertEqual(builder.main(), 0)
            csv_path = output / builder.DATASET_NAME
            recorded = json.loads(csv_path.with_suffix(".metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(recorded["method_version"], AQI_METHOD_VERSION)
            self.assertEqual(recorded["source_dataset_sha256"], "source")
            self.assertEqual(recorded["dataset_sha256_csv"], hashlib.sha256(csv_path.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
