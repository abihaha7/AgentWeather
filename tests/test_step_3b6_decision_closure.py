"""Offline evidence checks for the Step 3B.6 decision-closure audit."""

import csv
import hashlib
import json
import unittest
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT_ROOT = ROOT / "reports" / "source_availability"
AUDIT_PATH = REPORT_ROOT / "step_3b6_decision_closure.json"
MARKDOWN_PATH = REPORT_ROOT / "step_3b6_decision_closure.md"
ERA5_PATH = ROOT / "data" / "historical" / "weather" / "london_era5_hourly_2023_2025.csv"
PREVIOUS_AURN_PATH = REPORT_ROOT / "aurn_full_period_validation.json"


class Step3B6DecisionClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
        cls.previous_aurn = json.loads(PREVIOUS_AURN_PATH.read_text(encoding="utf-8"))

    def test_report_structure_and_source_classifications(self) -> None:
        self.assertEqual(self.audit["project"]["period_start"], "2023-01-01")
        self.assertEqual(self.audit["project"]["period_end"], "2025-12-31")
        self.assertEqual(
            self.audit["aqi"]["daily_greater_london_daqi"]["records"],
            1096,
        )
        self.assertIn(
            "daily",
            self.audit["aqi"]["daily_greater_london_daqi"]["classification"].lower(),
        )
        self.assertLess(
            self.audit["aqi"]["bloomsbury_hourly_candidate"]["support_count"],
            self.audit["aqi"]["bloomsbury_hourly_candidate"]["expected_hourly_slots"],
        )
        self.assertFalse(self.audit["midas"]["actual_access_test"]["verified_coverage"])
        cams_decision = self.audit["uv_index"]["other_candidates"][2]["decision"].lower()
        self.assertIn("forecast reference", cams_decision)
        self.assertIn("not observed", cams_decision)
        self.assertIn(
            "are approved definitions",
            self.audit["precipitation_targets"]["evaluation_recommendations"][
                "approval_status"
            ].lower(),
        )
        approved = self.audit["precipitation_targets"]["approved_project_target_definitions"]
        self.assertEqual(approved["approval_status"], "Approved by the user on 2026-11-10 as project target definitions.")
        self.assertTrue(approved["separate_prediction_targets"])
        self.assertEqual(
            set(approved["targets"]),
            {"accumulated_amount_next_24h", "probability_any_wet_hour_next_24h"},
        )
        self.assertEqual(
            {
                decision["target_id"]
                for decision in self.audit["decisions_approved_by_user"]
            },
            {"accumulated_amount_next_24h", "probability_any_wet_hour_next_24h"},
        )
        unresolved = " ".join(self.audit["decisions_requiring_user_approval"]).lower()
        for area in ("aqi", "uv", "midas", "aurn"):
            with self.subTest(unresolved_area=area):
                self.assertIn(area, unresolved)
        for target in (
            "accumulated_amount_next_24h",
            "probability_any_wet_hour_next_24h",
        ):
            with self.subTest(approved_target=target):
                self.assertEqual(
                    self.audit["precipitation_targets"]["targets"][target][
                        "project_approval_status"
                    ],
                    "Approved project target definition.",
                )
        safeguards = approved["alignment_and_safeguards"]
        self.assertIn("t+1h", safeguards["target_timestamps"])
        self.assertIn("t+24h", safeguards["target_timestamps"])
        self.assertIn("row at t is excluded", safeguards["target_timestamps"])
        self.assertIn("do not sum only available values", safeguards["missing_data_handling"])
        self.assertEqual(
            self.audit["precipitation_targets"]["threshold"]["approved_wet_hour"],
            "precipitation >= 0.1 mm",
        )
        self.assertIn(
            "Approved",
            self.audit["precipitation_targets"]["threshold"]["approval_status"],
        )

        report = MARKDOWN_PATH.read_text(encoding="utf-8")
        for heading in ("## A. AQI", "## B. UV Index", "## C. MIDAS", "## D. AURN", "## E. Precipitation"):
            with self.subTest(heading=heading):
                self.assertIn(heading, report)

    def test_aurn_counts_reconcile_with_full_period_validation(self) -> None:
        audit_aurn = self.audit["aurn"]
        previous = self.previous_aurn["pollutants"]
        self.assertEqual(audit_aurn["expected_hourly_slots"], 26304)
        for pollutant, current in audit_aurn["pollutants"].items():
            earlier = previous[pollutant]
            with self.subTest(pollutant=pollutant):
                self.assertEqual(
                    current["numeric_total"],
                    earlier["actual_numeric_measurements"],
                )
                self.assertEqual(
                    current["missing_total"],
                    earlier["missing_measurements"],
                )
                self.assertEqual(
                    current["coverage_percent"],
                    round(100 * current["numeric_total"] / 26304, 2),
                )
                self.assertEqual(
                    sum(current["numeric_by_year"].values()),
                    current["numeric_total"],
                )
                self.assertEqual(
                    sum(current["expected_by_year"].values()),
                    26304,
                )

        previous_so2_15min = self.previous_aurn["so2_15min"]["yearly_audit"]
        for year, numeric_count in audit_aurn["so2_15min"]["numeric_by_year"].items():
            with self.subTest(so2_15min_year=year):
                self.assertEqual(
                    numeric_count,
                    previous_so2_15min[year]["numeric_measurements"],
                )

    def test_strict_aurn_hourly_index_support_recomputes(self) -> None:
        start = datetime(2023, 1, 1, 1, tzinfo=timezone.utc)
        timestamps = [start + timedelta(hours=index) for index in range(26304)]
        timestamp_index = {timestamp: index for index, timestamp in enumerate(timestamps)}
        hourly_columns = {
            "PM2.5": "PM<sub>2.5</sub> particulate matter (Hourly measured)",
            "PM10": "PM<sub>10</sub> particulate matter (Hourly measured)",
            "NO2": "Nitrogen dioxide",
            "O3": "Ozone",
        }
        hourly = {pollutant: [None] * len(timestamps) for pollutant in hourly_columns}
        negative_o3_indices: set[int] = set()

        def parse_endpoint(date_text: str, time_text: str) -> datetime:
            is_midnight_rollover = time_text == "24:00"
            normalized_time = "00:00" if is_midnight_rollover else time_text
            endpoint = datetime.strptime(
                f"{date_text} {normalized_time}",
                "%d-%m-%Y %H:%M",
            ).replace(tzinfo=timezone.utc)
            return endpoint + timedelta(days=1) if is_midnight_rollover else endpoint

        raw_root = ROOT / "data" / "raw" / "uk_air_historical"
        for year in (2023, 2024, 2025):
            path = raw_root / f"CLL2_{year}_hourly_site.csv"
            with path.open(newline="", encoding="utf-8-sig") as source:
                for _ in range(4):
                    next(source)
                for row in csv.DictReader(source):
                    date_text = (row.get("Date") or "").strip()
                    time_text = (row.get("time") or "").strip()
                    if not date_text or not time_text:
                        continue
                    index = timestamp_index[parse_endpoint(date_text, time_text)]
                    for pollutant, column in hourly_columns.items():
                        raw_value = (row.get(column) or "").strip()
                        if raw_value:
                            value = float(raw_value)
                            hourly[pollutant][index] = value
                            if pollutant == "O3" and value < 0:
                                negative_o3_indices.add(index)

        so2_15min = [None] * len(timestamps)
        for year in (2023, 2024, 2025):
            path = raw_root / f"CLL2_SO2_{year}_15min.csv"
            with path.open(newline="", encoding="utf-8-sig") as source:
                for _ in range(4):
                    next(source)
                rows = csv.reader(source)
                header = next(rows)
                times = [value.strip() for value in header[1:]]
                for row in rows:
                    if not row or not row[0].strip():
                        continue
                    date_text = row[0].strip().lstrip("#").strip()
                    for time_text, raw_value in zip(times, row[1:]):
                        raw_value = raw_value.strip()
                        if not raw_value:
                            continue
                        endpoint = parse_endpoint(date_text, time_text.strip())
                        index = timestamp_index.get(endpoint)
                        if index is not None and endpoint.minute == 0:
                            so2_15min[index] = float(raw_value)

        supported = 0
        for index in range(23, len(timestamps)):
            pm_windows = (
                hourly["PM2.5"][index - 23 : index + 1],
                hourly["PM10"][index - 23 : index + 1],
            )
            ozone_window = hourly["O3"][index - 7 : index + 1]
            has_negative_ozone = any(
                sample_index in negative_o3_indices
                for sample_index in range(index - 7, index + 1)
            )
            if (
                hourly["NO2"][index] is not None
                and so2_15min[index] is not None
                and all(value is not None for window in pm_windows for value in window)
                and all(value is not None for value in ozone_window)
                and not has_negative_ozone
            ):
                supported += 1

        candidate = self.audit["aqi"]["bloomsbury_hourly_candidate"]
        self.assertEqual(supported, candidate["support_count"])
        self.assertEqual(candidate["expected_hourly_slots"], len(timestamps))

    def test_rain_targets_recompute_from_approved_era5(self) -> None:
        rain = self.audit["precipitation_targets"]
        digest = hashlib.sha256(ERA5_PATH.read_bytes()).hexdigest()
        self.assertEqual(digest, rain["historical_source"]["sha256"])

        with ERA5_PATH.open(newline="", encoding="utf-8-sig") as source:
            rows = [
                (
                    datetime.fromisoformat(row["valid_time_utc"].replace("Z", "+00:00")),
                    float(row["precipitation"]),
                )
                for row in csv.DictReader(source)
            ]

        self.assertEqual(len(rows), 26304)
        self.assertEqual(sum(value > 0 for _, value in rows), 5049)
        self.assertEqual(sum(value >= 0.1 for _, value in rows), 5049)
        self.assertTrue(
            all(
                rows[index + 1][0] - rows[index][0] == timedelta(hours=1)
                for index in range(len(rows) - 1)
            )
        )
        self.assertTrue(all(value is not None for _, value in rows))
        origins = rows[:-24]
        self.assertEqual(len(origins), 26280)
        self.assertEqual(
            origins[0][0].isoformat(),
            rain["forecast_origins"]["first_origin_utc"],
        )
        self.assertEqual(
            origins[-1][0].isoformat(),
            rain["forecast_origins"]["last_origin_utc"],
        )
        self.assertEqual(origins[-1][0] + timedelta(hours=24), rows[-1][0])
        self.assertEqual(
            rows[-24][0].isoformat(),
            "2025-12-31T00:00:00+00:00",
        )

        outcomes = defaultdict(lambda: {"exact": 0, "any24": 0, "sum24_ge1": 0, "origins": 0})
        exact_amounts = []
        accumulated_amounts = []
        exact_wet = any_wet = accumulated_ge_1 = 0
        for index, (timestamp, _) in enumerate(origins):
            future = [value for _, value in rows[index + 1 : index + 25]]
            exact = future[-1]
            total = sum(future)
            wet_exact = exact >= 0.1
            wet_any = any(value >= 0.1 for value in future)
            exact_amounts.append(exact)
            accumulated_amounts.append(total)
            exact_wet += wet_exact
            any_wet += wet_any
            accumulated_ge_1 += total >= 1.0
            annual = outcomes[str(timestamp.year)]
            annual["origins"] += 1
            annual["exact"] += wet_exact
            annual["any24"] += wet_any
            annual["sum24_ge1"] += total >= 1.0

        targets = rain["targets"]
        self.assertEqual(
            targets["amount_exact_t_plus_24"]["nonzero_targets"],
            sum(value > 0 for value in exact_amounts),
        )
        self.assertEqual(
            round(targets["amount_exact_t_plus_24"]["target_sum_mm"], 1),
            round(sum(exact_amounts), 1),
        )
        self.assertEqual(
            targets["accumulated_amount_next_24h"]["positive_targets"],
            sum(value > 0 for value in accumulated_amounts),
        )
        self.assertEqual(
            round(targets["accumulated_amount_next_24h"]["target_sum_over_origins_mm"], 1),
            round(sum(accumulated_amounts), 1),
        )
        self.assertEqual(targets["probability_any_wet_hour_next_24h"]["positive"], any_wet)
        self.assertEqual(targets["probability_any_wet_hour_next_24h"]["negative"], 26280 - any_wet)
        self.assertEqual(targets["probability_wet_at_exact_t_plus_24"]["positive"], exact_wet)
        self.assertEqual(targets["probability_wet_at_exact_t_plus_24"]["negative"], 26280 - exact_wet)
        self.assertEqual(
            targets["accumulated_amount_next_24h"]["classification_at_ge_1_mm"]["positive"],
            accumulated_ge_1,
        )
        self.assertEqual(
            targets["accumulated_amount_next_24h"]["valid_samples"],
            len(origins),
        )
        self.assertEqual(
            targets["probability_any_wet_hour_next_24h"]["valid_samples"],
            len(origins),
        )
        self.assertEqual(
            targets["accumulated_amount_next_24h"]["definition"],
            "y(t) = sum of precipitation(t + h) for h = 1..24, in mm.",
        )
        self.assertEqual(
            targets["probability_any_wet_hour_next_24h"]["definition"],
            "z(t) = 1 if any precipitation(t + h) >= 0.1 mm for h = 1..24; otherwise 0.",
        )

        # A wet current hour is deliberately excluded from both approved targets.
        synthetic = [50.0] + [0.0] * 24
        self.assertEqual(sum(synthetic[1:25]), 0.0)
        self.assertFalse(any(value >= 0.1 for value in synthetic[1:25]))
        synthetic[1] = 0.1
        self.assertEqual(sum(synthetic[1:25]), 0.1)
        self.assertTrue(any(value >= 0.1 for value in synthetic[1:25]))

        for year, values in rain["annual_counts_by_forecast_origin_year"].items():
            computed = outcomes[year]
            with self.subTest(year=year):
                self.assertEqual(values["valid_origins"], computed["origins"])
                self.assertEqual(values["exact_t_plus_24_wet"], computed["exact"])
                self.assertEqual(values["any_wet_next_24h"], computed["any24"])
                self.assertEqual(values["accumulated_next_24h_ge_1mm"], computed["sum24_ge1"])

    def test_approved_source_checksums_are_unchanged(self) -> None:
        for relative_path, expected_digest in self.audit["preservation_checksums"].items():
            path = ROOT / Path(relative_path)
            with self.subTest(path=relative_path):
                self.assertTrue(path.is_file())
                actual_digest = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertEqual(actual_digest, expected_digest)


if __name__ == "__main__":
    unittest.main()
