"""Offline consistency tests for the Step 3B.5 audit deliverables."""

import csv
import hashlib
import json
import unittest
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = ROOT / "reports" / "source_availability" / "comprehensive_gap_closure_audit.json"
MATRIX_PATH = ROOT / "reports" / "source_availability" / "target_source_coverage_matrix.json"
ERA5_PATH = ROOT / "data" / "historical" / "weather" / "london_era5_hourly_2023_2025.csv"


class ComprehensiveGapClosureAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
        cls.matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))

    def test_json_reports_parse_and_matrix_covers_all_required_targets(self) -> None:
        expected_targets = {
            "AQI",
            "Temperature",
            "Precipitation amount",
            "Rain probability",
            "Relative humidity",
            "UV Index",
            "Wind speed",
            "Wind direction",
        }
        self.assertEqual(set(self.matrix["targets"]), expected_targets)

        required_fields = {
            "exact_target_definition",
            "units",
            "temporal_resolution",
            "forecast_horizon",
            "primary_historical_source",
            "independent_validation_source",
            "full_period_availability",
            "missingness",
            "known_limitations",
            "recommended_evaluation_metrics",
            "current_approval_status",
        }
        for target, details in self.matrix["targets"].items():
            with self.subTest(target=target):
                self.assertTrue(required_fields.issubset(details))
                self.assertTrue(details["known_limitations"])
                self.assertTrue(details["recommended_evaluation_metrics"])

    def test_greater_london_daqi_export_counts_reconcile(self) -> None:
        daqi = self.audit["aqi_and_air_quality"]["greater_london_daily_daqi"]
        self.assertEqual(daqi["record_count"], 1096)
        self.assertEqual(sum(daqi["year_counts"].values()), 1096)
        self.assertEqual(sum(daqi["band_counts"].values()), 1096)
        self.assertEqual(daqi["missing_dates"], 0)
        self.assertEqual(daqi["duplicate_dates"], 0)
        self.assertEqual(daqi["first_date"], "2023-01-01")
        self.assertEqual(daqi["last_date"], "2025-12-31")
        self.assertEqual(len(daqi["sha256"]), 64)

    def test_aurn_coverage_percentages_match_record_counts(self) -> None:
        stations = self.audit["aqi_and_air_quality"]["station_audits"]
        for station in stations[:3]:
            for pollutant, coverage in station.get("coverage", {}).items():
                with self.subTest(station=station["site_code"], pollutant=pollutant):
                    computed = round(100 * coverage["numeric"] / coverage["expected"], 2)
                    self.assertEqual(coverage["percent"], computed)

            annual_key = (
                "annual_hourly_coverage"
                if station["site_code"] == "KC1"
                else "annual_coverage"
            )
            annual = station[annual_key]
            aggregate = station.get("hourly_coverage", station.get("coverage"))
            for pollutant, coverage in aggregate.items():
                with self.subTest(station=station["site_code"], pollutant=pollutant):
                    yearly_count = sum(annual[year][pollutant]["numeric"] for year in annual)
                    self.assertEqual(yearly_count, coverage["numeric"])
                    for year, values in annual.items():
                        self.assertEqual(
                            values[pollutant]["percent"],
                            round(100 * values[pollutant]["numeric"] / values["expected"], 2),
                        )

    def test_rain_event_calculations_match_the_approved_era5_file(self) -> None:
        source_bytes = ERA5_PATH.read_bytes()
        self.assertEqual(
            hashlib.sha256(source_bytes).hexdigest(),
            self.audit["rain_probability"]["historical_source"]["sha256"],
        )

        with ERA5_PATH.open(newline="", encoding="utf-8-sig") as source:
            rows = [
                (
                    datetime.fromisoformat(row["valid_time_utc"].replace("Z", "+00:00")),
                    float(row["precipitation"]),
                )
                for row in csv.DictReader(source)
            ]

        rain = self.audit["rain_probability"]
        self.assertEqual(len(rows), rain["historical_source"]["row_count"])
        self.assertEqual(len(rows), 26304)
        self.assertEqual(sum(value > 0 for _, value in rows), 5049)
        self.assertEqual(sum(value >= 0.1 for _, value in rows), 5049)

        hourly = rain["hourly_event_thresholds"]
        self.assertEqual(hourly[">0_mm"]["events"], sum(value > 0 for _, value in rows))
        self.assertEqual(hourly[">=0.1_mm"]["events"], sum(value >= 0.1 for _, value in rows))

        origins = rows[:-24]
        expected_origin_count = rain["candidate_forecast_labels"]["any_wet_hour_next_24h"][
            "origins"
        ]
        self.assertEqual(len(origins), expected_origin_count)

        positives = {
            "exact_24_hour_lead": [],
            "any_wet_hour_next_24h": [],
            "accumulated_next_24h_ge_1mm": [],
        }
        for index, _ in enumerate(origins):
            future = [value for _, value in rows[index + 1 : index + 25]]
            positives["exact_24_hour_lead"].append(future[-1] >= 0.1)
            positives["any_wet_hour_next_24h"].append(any(value >= 0.1 for value in future))
            positives["accumulated_next_24h_ge_1mm"].append(sum(future) >= 1.0)

        report_keys = {
            "exact_24_hour_lead": "exact_24_hour_lead",
            "any_wet_hour_next_24h": "any_wet_hour_next_24h",
            "accumulated_next_24h_ge_1mm": "accumulated_precipitation_next_24h_ge_1mm",
        }
        for name, labels in positives.items():
            reported = rain["candidate_forecast_labels"][report_keys[name]]
            count = sum(labels)
            with self.subTest(target=name):
                self.assertEqual(reported["origins"], len(labels))
                self.assertEqual(reported["positive"], count)
                self.assertEqual(reported["frequency_percent"], round(100 * count / len(labels), 4))

        for year, expected in rain["forecast_origin_year_counts"].items():
            year_labels = {
                name: [
                    positives[name][index]
                    for index, (timestamp, _) in enumerate(origins)
                    if timestamp.year == int(year)
                ]
                for name in positives
            }
            self.assertEqual(len(year_labels["exact_24_hour_lead"]), expected["valid_origins"])
            self.assertEqual(
                sum(year_labels["exact_24_hour_lead"]),
                expected["exact_24_hour_lead_positive"],
            )
            self.assertEqual(
                sum(year_labels["any_wet_hour_next_24h"]),
                expected["any_wet_hour_next_24h_positive"],
            )
            self.assertEqual(
                sum(year_labels["accumulated_next_24h_ge_1mm"]),
                expected["accumulated_next_24h_ge_1mm_positive"],
            )

    def test_uv_evidence_is_not_misrepresented_as_full_period_coverage(self) -> None:
        uv = self.audit["uv_index"]
        self.assertIn("insufficient evidence", uv["best_local_candidate"]["decision"])
        reading = uv["reading_observation"]
        samples = {sample["date"]: sample for sample in reading["tested_dates"]}
        self.assertEqual(samples["2025-06-15"]["records"], 0)
        self.assertEqual(samples["2023-06-15"]["status"], "Ratified")
        self.assertEqual(samples["2024-06-15"]["status"], "Ratified")
        self.assertEqual(samples["2025-07-15"]["status"], "Ratified")
        satellite = uv["satellite_retrieval_candidate"]
        self.assertEqual(len(satellite["granule_metadata_probes"]), 3)
        self.assertTrue(
            all(
                sample["http_status"] == 200
                for sample in satellite["granule_metadata_probes"]
            )
        )


if __name__ == "__main__":
    unittest.main()
