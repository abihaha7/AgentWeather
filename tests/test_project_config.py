"""Consistency checks for the project configuration and setup files."""

import unittest
from pathlib import Path

import yaml
from dotenv import dotenv_values

from config import settings


class ProjectConfigTests(unittest.TestCase):
    def test_environment_example_matches_london_defaults(self) -> None:
        example = dotenv_values(settings.PROJECT_ROOT / ".env.example")
        self.assertEqual(example["CITY_NAME"], "London")
        self.assertEqual(example["COUNTRY"], "United Kingdom")
        self.assertEqual(float(example["LATITUDE"]), 51.5072)
        self.assertEqual(float(example["LONGITUDE"]), -0.1276)

    def test_threshold_file_is_a_valid_empty_threshold_map(self) -> None:
        self.assertTrue(settings.THRESHOLDS_FILE.is_file())
        with settings.THRESHOLDS_FILE.open(encoding="utf-8") as threshold_file:
            config = yaml.safe_load(threshold_file)
        self.assertEqual(config, {"thresholds": {}})

    def test_data_and_log_paths_are_inside_project_root(self) -> None:
        for path in (
            settings.RAW_DATA_DIR,
            settings.PROCESSED_DATA_DIR,
            settings.BACKFILL_DATA_DIR,
            settings.LOG_DIR,
            settings.SNAPSHOT_FILE,
            settings.LATEST_FILE,
        ):
            self.assertTrue(Path(path).is_relative_to(settings.PROJECT_ROOT))

    def test_required_step_two_dependencies_are_declared(self) -> None:
        requirements = (settings.PROJECT_ROOT / "requirements.txt").read_text(
            encoding="utf-8"
        )
        normalized = {
            line.split(">=")[0].strip().lower().replace("_", "-")
            for line in requirements.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        self.assertTrue(
            {
                "requests",
                "pandas",
                "numpy",
                "python-dotenv",
                "pyyaml",
            }.issubset(normalized)
        )

    def test_api_endpoints_are_https_and_outputs_match_location_slug(self) -> None:
        self.assertTrue(settings.WEATHER_API_URL.startswith("https://"))
        self.assertTrue(settings.AIR_QUALITY_API_URL.startswith("https://"))
        self.assertEqual(
            settings.SNAPSHOT_FILE.name,
            f"{settings.CITY_SLUG}_hourly_snapshots.csv",
        )
        self.assertEqual(
            settings.LATEST_FILE.name,
            f"latest_{settings.CITY_SLUG}_snapshot.csv",
        )


if __name__ == "__main__":
    unittest.main()
