"""Offline tests for the ERA5 promotion and validation workflow."""

import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.promote_era5_historical_weather import (
    EXPECTED_TOTAL_ROWS,
    YEAR_COUNTS,
    compute_sha256,
    promote_era5_dataset,
    validate_validation_extract,
)


class Era5PromotionTests(unittest.TestCase):
    def test_validation_extract_has_expected_rows_and_year_counts(self) -> None:
        summary = validate_validation_extract()
        self.assertEqual(summary["actual_total_rows"], EXPECTED_TOTAL_ROWS)
        self.assertEqual(summary["actual_year_counts"], YEAR_COUNTS)
        self.assertEqual(summary["missing_timestamp_count"], 0)
        self.assertEqual(summary["duplicate_timestamps"], [])

    def test_missing_timestamp_detection(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "source.csv"
            dataframe = pd.read_csv(Path(ROOT) / "data" / "validation" / "era5_full_period" / "era5_full_period_hourly.csv")
            dataframe = dataframe.iloc[:-1].copy()
            source.write_text(dataframe.to_csv(index=False), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Missing hourly timestamps"):
                validate_validation_extract(source)

    def test_duplicate_timestamp_detection(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "duplicate.csv"
            dataframe = pd.read_csv(Path(ROOT) / "data" / "validation" / "era5_full_period" / "era5_full_period_hourly.csv")
            dataframe.loc[0, "valid_time_utc"] = dataframe.loc[1, "valid_time_utc"]
            source.write_text(dataframe.to_csv(index=False), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate timestamps"):
                validate_validation_extract(source)

    def test_missing_values_and_invalid_numeric_values_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "invalid.csv"
            dataframe = pd.read_csv(Path(ROOT) / "data" / "validation" / "era5_full_period" / "era5_full_period_hourly.csv")
            dataframe.loc[0, "temperature_2m"] = float("nan")
            dataframe.loc[1, "precipitation"] = float("inf")
            source.write_text(dataframe.to_csv(index=False), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Missing values|Invalid or infinite"):
                validate_validation_extract(source)

    def test_metadata_generation_and_sha256_match_promoted_csv(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.csv"
            target = root / "promoted.csv"
            metadata = root / "promoted.metadata.json"
            original = Path(ROOT) / "data" / "validation" / "era5_full_period" / "era5_full_period_hourly.csv"
            source.write_bytes(original.read_bytes())

            promoted_csv, promoted_metadata, checksum = promote_era5_dataset(source, target, metadata)
            self.assertTrue(promoted_csv.exists())
            self.assertTrue(promoted_metadata.exists())
            self.assertEqual(checksum, compute_sha256(promoted_csv))
            data = json.loads(promoted_metadata.read_text(encoding="utf-8"))
            self.assertEqual(data["checksum_sha256"], checksum)
            self.assertEqual(data["row_count"], EXPECTED_TOTAL_ROWS)
            self.assertEqual(data["per_year_row_counts"], YEAR_COUNTS)
            self.assertTrue(data["source"]["model_selection"], "era5")
            self.assertEqual(pd.read_csv(original).equals(pd.read_csv(promoted_csv)), True)

    def test_invalid_source_file_fails_gracefully(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            invalid_file = Path(temp_dir) / "bad.csv"
            invalid_file.write_text("valid_time_utc,temperature_2m\n2023-01-01T00:00:00Z,1\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_validation_extract(invalid_file)


if __name__ == "__main__":
    unittest.main()
