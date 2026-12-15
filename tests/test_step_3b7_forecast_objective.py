"""Offline evidence checks for the Step 3B.7 forecast-objective amendment."""

import csv
import hashlib
import json
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT_ROOT = ROOT / "reports" / "source_availability"
ERA5_PATH = ROOT / "data" / "historical" / "weather" / "london_era5_hourly_2023_2025.csv"
ERA5_METADATA_PATH = ROOT / "data" / "historical" / "weather" / "london_era5_hourly_2023_2025.metadata.json"
AUDIT_PATH = REPORT_ROOT / "step_3b6_decision_closure.json"
MATRIX_PATH = REPORT_ROOT / "target_source_coverage_matrix.json"

VARIABLES = (
    "temperature_2m",
    "precipitation",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
)


class Step3B7ForecastObjectiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
        cls.matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
        cls.amendment = cls.audit["step_3b7_forecast_objective_amendment"]
        with ERA5_PATH.open(newline="", encoding="utf-8-sig") as source:
            cls.rows = []
            for record in csv.DictReader(source):
                timestamp = datetime.fromisoformat(
                    record["valid_time_utc"].replace("Z", "+00:00")
                )
                values = {
                    name: Decimal(record[name]) if record[name].strip() else None
                    for name in VARIABLES
                }
                cls.rows.append((timestamp, values))

    def test_canonical_utc_timeline_and_exact_lead_coverage(self) -> None:
        timestamps = [timestamp for timestamp, _ in self.rows]
        self.assertEqual(len(self.rows), 26304)
        self.assertEqual(len(set(timestamps)), len(timestamps))
        self.assertEqual(timestamps[0], datetime(2023, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(timestamps[-1], datetime(2025, 12, 31, 23, tzinfo=timezone.utc))
        self.assertTrue(
            all(
                timestamp.utcoffset() == timedelta(0)
                for timestamp in timestamps
            )
        )
        self.assertTrue(
            all(
                later - earlier == timedelta(hours=1)
                for earlier, later in zip(timestamps, timestamps[1:])
            )
        )
        for variable in VARIABLES:
            with self.subTest(raw_variable=variable):
                self.assertTrue(
                    all(
                        values[variable] is not None
                        and values[variable].is_finite()
                        for _, values in self.rows
                    )
                )
        coverage = self.amendment["canonical_era5_verification"]
        self.assertEqual(coverage["source_rows"], len(self.rows))
        self.assertEqual(coverage["labeled_origin_count"], 26280)
        self.assertEqual(coverage["target_alignment"], "origin row i -> target row i+24, exactly 24 UTC hours after origin")
        self.assertEqual(
            coverage["forecast_only_unlabeled_origins"]["count"],
            24,
        )
        self.assertEqual(timestamps[-24], datetime(2025, 12, 31, tzinfo=timezone.utc))

    def test_primary_target_statistics_recompute_from_canonical_csv(self) -> None:
        coverage = self.amendment["canonical_era5_verification"]
        observed_values = {name: [] for name in VARIABLES}
        missing_by_name = {name: 0 for name in VARIABLES}
        for _, values in self.rows[24:]:
            for name in VARIABLES:
                value = values[name]
                if value is None or not value.is_finite():
                    missing_by_name[name] += 1
                else:
                    observed_values[name].append(float(value))

        self.assertEqual(len(self.rows) - 24, 26280)
        self.assertTrue(all(count == 0 for count in missing_by_name.values()))
        target_stats = coverage["target_statistics"]
        target_names = {
            "temperature_2m": "temperature_at_t_plus_24h",
            "precipitation": "precipitation_amount_at_t_plus_24h",
            "relative_humidity_2m": "relative_humidity_at_t_plus_24h",
            "wind_speed_10m": "wind_speed_at_t_plus_24h",
            "wind_direction_10m": "wind_direction_at_t_plus_24h",
        }
        for variable, target_id in target_names.items():
            values = observed_values[variable]
            evidence = target_stats[target_id]
            with self.subTest(target=target_id):
                self.assertEqual(evidence["valid"], len(values))
                self.assertEqual(evidence["missing"], 0)
                self.assertAlmostEqual(evidence["min"], min(values), places=8)
                self.assertAlmostEqual(evidence["max"], max(values), places=8)

        rain_values = [values["precipitation"] for _, values in self.rows[24:]]
        rain_evidence = target_stats["precipitation_amount_at_t_plus_24h"]
        self.assertEqual(sum(value == 0 for value in rain_values), 21240)
        self.assertEqual(sum(value > 0 for value in rain_values), 5040)
        self.assertEqual(sum(value >= Decimal("0.1") for value in rain_values), 5040)
        self.assertAlmostEqual(
            float(sum(rain_values)),
            rain_evidence["sum"],
            places=8,
        )
        self.assertAlmostEqual(
            float(sum(rain_values) / Decimal(len(rain_values))),
            rain_evidence["mean"],
            places=8,
        )
        exact_event = coverage["exact_lead_rain_probability"]
        self.assertEqual(exact_event["positive"], 5040)
        self.assertEqual(exact_event["negative"], 21240)

    def test_additional_rain_targets_and_missing_boundary_rules(self) -> None:
        precipitation = [values["precipitation"] for _, values in self.rows]
        totals = []
        any_wet_count = 0
        for index in range(len(self.rows) - 24):
            future = precipitation[index + 1 : index + 25]
            self.assertEqual(len(future), 24)
            self.assertTrue(all(value is not None and value.is_finite() for value in future))
            totals.append(sum(future, Decimal(0)))
            any_wet_count += any(value >= Decimal("0.1") for value in future)

        self.assertEqual(len(totals), 26280)
        self.assertEqual(sum(total == 0 for total in totals), 10160)
        self.assertEqual(sum(total > 0 for total in totals), 16120)
        self.assertEqual(any_wet_count, 16120)
        additional = self.amendment["canonical_era5_verification"][
            "additional_approved_rainfall_targets"
        ]
        amount = additional["accumulated_amount_next_24h"]
        event = additional["probability_any_wet_hour_next_24h"]
        self.assertEqual(amount["valid_origins"], len(totals))
        self.assertEqual(amount["zero"], 10160)
        self.assertEqual(amount["positive"], 16120)
        self.assertEqual(float(sum(totals, Decimal(0))), amount["sum_mm_over_windows"])
        self.assertEqual(float(max(totals)), amount["maximum_mm"])
        self.assertAlmostEqual(
            float(sum(totals, Decimal(0)) / Decimal(len(totals))),
            amount["mean_mm"],
            places=8,
        )
        self.assertEqual(event["positive"], 16120)
        self.assertEqual(event["negative"], 10160)
        safeguards = self.amendment["canonical_era5_verification"][
            "target_alignment_and_safeguards"
        ]
        self.assertIn("final 24", safeguards["boundary_handling"])
        self.assertIn("Do not partially aggregate", safeguards["missing_data_handling"])

    def test_matrix_records_target_ids_approvals_and_unresolved_sources(self) -> None:
        targets = self.matrix["targets"]
        self.assertEqual(self.matrix["current_amendment"]["step"], "3B.7")
        self.assertEqual(self.matrix["current_amendment"]["date"], "2026-11-10")
        self.assertEqual(len(targets), 8)
        self.assertTrue(all(target.get("task_type") for target in targets.values()))
        expected = {
            "Temperature": "temperature_at_t_plus_24h",
            "Precipitation amount": "precipitation_amount_at_t_plus_24h",
            "Relative humidity": "relative_humidity_at_t_plus_24h",
            "Wind speed": "wind_speed_at_t_plus_24h",
            "Wind direction": "wind_direction_at_t_plus_24h",
        }
        for name, target_id in expected.items():
            self.assertEqual(targets[name]["target_id"] if name != "Precipitation amount" else targets[name]["primary_target_id"], target_id)
            self.assertEqual(targets[name]["forecast_horizon"], "Exactly t+24h; one primary target per origin" if name != "Precipitation amount" else "Primary exactly t+24h; additional accumulation window t+1h..t+24h")
        self.assertEqual(
            targets["Rain probability"]["primary_target_id"],
            "rain_probability_at_t_plus_24h",
        )
        self.assertEqual(
            targets["Rain probability"]["additional_target_id"],
            "probability_any_wet_hour_next_24h",
        )
        self.assertIn(
            "user approval required",
            targets["AQI"]["current_approval_status"].lower(),
        )
        self.assertIn(
            "insufficient evidence",
            targets["UV Index"]["current_approval_status"].lower(),
        )
        self.assertIn(
            "no hourly exact-t+24h target",
            targets["AQI"]["target_timestamp_alignment"].lower(),
        )
        self.assertIn(
            "no labeled origins",
            targets["UV Index"]["target_timestamp_alignment"].lower(),
        )
        self.assertIn("unverified", targets["Wind speed"]["independent_validation_source"].lower())
        self.assertIn(
            "aurn is not a complete independent aqi target",
            " ".join(self.amendment["unresolved_decisions_unchanged"]).lower(),
        )

    def test_json_markdown_and_source_checksums_are_consistent(self) -> None:
        digest = hashlib.sha256(ERA5_PATH.read_bytes()).hexdigest()
        metadata = json.loads(ERA5_METADATA_PATH.read_text(encoding="utf-8"))
        self.assertEqual(digest, metadata["checksum_sha256"])
        self.assertEqual(
            digest,
            self.amendment["canonical_era5_verification"]["sha256"],
        )
        self.assertEqual(
            self.amendment["canonical_era5_verification"]["sha256"],
            self.audit["preservation_checksums"][
                "data/historical/weather/london_era5_hourly_2023_2025.csv"
            ],
        )
        markdown = (REPORT_ROOT / "step_3b6_decision_closure.md").read_text(
            encoding="utf-8"
        )
        matrix_markdown = (REPORT_ROOT / "target_source_coverage_matrix.md").read_text(
            encoding="utf-8"
        )
        source_decision = (REPORT_ROOT / "source_decision.md").read_text(
            encoding="utf-8"
        )
        for content in (markdown, matrix_markdown, source_decision):
            self.assertIn("exactly `t+24h`", content)
            self.assertIn("accumulated_amount_next_24h", content)
            self.assertIn("probability_any_wet_hour_next_24h", content)
        self.assertEqual(
            self.matrix["forecast_horizon"]["objective_amendment"],
            "Step 3B.7 (2026-11-10): the primary supervised objective is features at UTC origin t -> observation exactly at t+24h. Do not treat t+1..t+24 as 24 mandatory primary outputs.",
        )


if __name__ == "__main__":
    unittest.main()
