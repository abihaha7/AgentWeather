
import calendar
from pathlib import Path

import pandas as pd

import validate_cams_aurn_no2_month2024 as validator


YEAR = 2024
VARIABLE = "no2"
VALUE_COL = 8
STATUS_COL = 9

REPORT_DIR = Path("reports")
OUTPUT_DIR = Path("data/processed")

CONFLICT_FILE = OUTPUT_DIR / "no2_2024_conflicted_timestamps.csv"
DAILY_FILE = OUTPUT_DIR / "no2_2024_conflicted_dates_daily.csv"
MONTHLY_FILE = OUTPUT_DIR / "no2_2024_conflicted_dates_monthly.csv"
REPORT_FILE = REPORT_DIR / "no2_2024_conflicted_dates_audit.md"


def main():
    all_conflicts = []
    daily_rows = []
    monthly_rows = []

    print("=" * 76)
    print("NO2 2024 CONFLICTED-DATE AND TIMESTAMP AUDIT")
    print("Official alignment: exact UTC hour-start timestamps")
    print("=" * 76)

    for month in range(1, 13):
        month_name = calendar.month_name[month]
        cams_path = Path(
            f"data/raw/cams_test/cams_no2_2024_{month:02d}_ranged.nc"
        )

        print(f"\n[{month:02d}/12] {month_name}", flush=True)

        cams = validator.open_cams(cams_path, VARIABLE, month)
        aurn = validator.prepare_aurn(month, VALUE_COL, STATUS_COL)

        if cams["timestamp"].duplicated().any():
            raise ValueError(f"Duplicate CAMS timestamps in {month_name}")

        if aurn["timestamp"].duplicated().any():
            raise ValueError(f"Duplicate AURN timestamps in {month_name}")

        cams_times = set(cams["timestamp"])
        aurn_times = set(aurn["timestamp"])
        exact_times = cams_times & aurn_times

        cams_only = sorted(cams_times - aurn_times)
        aurn_only = sorted(aurn_times - cams_times)

        cams_values = cams.set_index("timestamp")["CAMS"]
        aurn_values = aurn.set_index("timestamp")["AURN"]

        cams_missing_values = int(cams["CAMS"].isna().sum())

        # CAMS timestamps without an exact ratified AURN match.
        for timestamp in cams_only:
            previous_aurn = timestamp - pd.Timedelta(hours=1)
            next_aurn = timestamp + pd.Timedelta(hours=1)

            has_previous = previous_aurn in aurn_times
            has_next = next_aurn in aurn_times

            if has_previous and has_next:
                classification = "AURN exists at both adjacent hours"
            elif has_previous:
                classification = "AURN exists one hour earlier"
            elif has_next:
                classification = "AURN exists one hour later"
            else:
                classification = "No adjacent-hour AURN match"

            all_conflicts.append({
                "month": month_name,
                "timestamp_utc": timestamp,
                "issue": "CAMS timestamp has no exact ratified AURN match",
                "CAMS_value": cams_values.get(timestamp),
                "AURN_value": None,
                "AURN_at_minus_1h": aurn_values.get(previous_aurn),
                "AURN_at_plus_1h": aurn_values.get(next_aurn),
                "adjacent_hour_check": classification,
            })

        # Ratified AURN timestamps without a CAMS timestamp.
        for timestamp in aurn_only:
            previous_cams = timestamp - pd.Timedelta(hours=1)
            next_cams = timestamp + pd.Timedelta(hours=1)

            has_previous = previous_cams in cams_times
            has_next = next_cams in cams_times

            if has_previous and has_next:
                classification = "CAMS exists at both adjacent hours"
            elif has_previous:
                classification = "CAMS exists one hour earlier"
            elif has_next:
                classification = "CAMS exists one hour later"
            else:
                classification = "No adjacent-hour CAMS timestamp"

            all_conflicts.append({
                "month": month_name,
                "timestamp_utc": timestamp,
                "issue": "Ratified AURN timestamp has no exact CAMS match",
                "CAMS_value": None,
                "AURN_value": aurn_values.get(timestamp),
                "AURN_at_minus_1h": None,
                "AURN_at_plus_1h": None,
                "adjacent_hour_check": classification,
            })

        # Daily coverage summary.
        cams_daily = cams.assign(
            date=cams["timestamp"].dt.strftime("%Y-%m-%d")
        ).groupby("date").agg(
            CAMS_hours=("timestamp", "count"),
            CAMS_missing_values=("CAMS", lambda s: int(s.isna().sum())),
        )

        aurn_daily = aurn.assign(
            date=aurn["timestamp"].dt.strftime("%Y-%m-%d")
        ).groupby("date").agg(
            ratified_AURN_hours=("timestamp", "count")
        )

        exact_frame = pd.DataFrame({"timestamp": sorted(exact_times)})
        if not exact_frame.empty:
            exact_frame["date"] = exact_frame["timestamp"].dt.strftime("%Y-%m-%d")
            exact_daily = exact_frame.groupby("date").size()
        else:
            exact_daily = pd.Series(dtype="int64")

        month_start = pd.Timestamp(YEAR, month, 1, tz="UTC")
        month_end = month_start + pd.offsets.MonthBegin(1)
        all_dates = pd.date_range(
            month_start.normalize(),
            (month_end - pd.Timedelta(days=1)).normalize(),
            freq="D",
        )

        for day in all_dates:
            date_key = day.strftime("%Y-%m-%d")
            cams_count = int(cams_daily["CAMS_hours"].get(date_key, 0))
            aurn_count = int(aurn_daily["ratified_AURN_hours"].get(date_key, 0))
            exact_count = int(exact_daily.get(date_key, 0))

            daily_rows.append({
                "date": date_key,
                "month": month_name,
                "CAMS_hours": cams_count,
                "ratified_AURN_hours": aurn_count,
                "exact_matches": exact_count,
                "CAMS_without_exact_AURN": cams_count - exact_count,
                "AURN_without_exact_CAMS": aurn_count - exact_count,
                "CAMS_missing_values": int(
                    cams_daily["CAMS_missing_values"].get(date_key, 0)
                ),
            })

        monthly_rows.append({
            "month": month_name,
            "CAMS_hours": len(cams),
            "ratified_AURN_hours": len(aurn),
            "exact_matches": len(exact_times),
            "CAMS_without_exact_AURN": len(cams_only),
            "AURN_without_exact_CAMS": len(aurn_only),
            "CAMS_missing_values": cams_missing_values,
            "exact_match_coverage_pct": (
                len(exact_times) / len(cams) * 100 if len(cams) else 0
            ),
        })

        print(
            f"CAMS={len(cams)} | ratified AURN={len(aurn)} | "
            f"exact={len(exact_times)} | CAMS-only={len(cams_only)} | "
            f"AURN-only={len(aurn_only)} | CAMS missing values={cams_missing_values}",
            flush=True,
        )

    conflicts = pd.DataFrame(all_conflicts)
    daily = pd.DataFrame(daily_rows)
    monthly = pd.DataFrame(monthly_rows)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    conflicts.to_csv(CONFLICT_FILE, index=False)
    daily.to_csv(DAILY_FILE, index=False)
    monthly.to_csv(MONTHLY_FILE, index=False)

    total_cams = int(monthly["CAMS_hours"].sum())
    total_aurn = int(monthly["ratified_AURN_hours"].sum())
    total_exact = int(monthly["exact_matches"].sum())
    total_cams_only = int(monthly["CAMS_without_exact_AURN"].sum())
    total_aurn_only = int(monthly["AURN_without_exact_CAMS"].sum())
    total_missing_values = int(monthly["CAMS_missing_values"].sum())

    report = [
        "# NO2 2024 Conflicted-Date and Timestamp Audit",
        "",
        "## Method",
        "- CAMS timestamps were retained unchanged.",
        "- AURN hour-ending timestamps were converted to UTC hour-start by subtracting one hour.",
        "- AURN observations were restricted to ratified (R), numeric, nonnegative records.",
        "- Exact UTC timestamps define the official match.",
        "- Adjacent-hour checks are diagnostic only; they do not alter the official alignment.",
        "- No imputation or bias correction was applied.",
        "",
        "## Annual audit totals",
        f"- CAMS timestamps: {total_cams}",
        f"- Ratified AURN timestamps: {total_aurn}",
        f"- Exact matches: {total_exact}",
        f"- CAMS timestamps without exact AURN match: {total_cams_only}",
        f"- AURN timestamps without exact CAMS match: {total_aurn_only}",
        f"- CAMS timestamps with missing concentration values: {total_missing_values}",
        f"- Exact-match coverage of CAMS: {total_exact / total_cams * 100:.2f}%",
        "",
        "## Monthly audit",
        "",
        monthly.to_string(index=False),
        "",
        "## Dates with incomplete exact coverage",
        "",
        daily[
            (daily["CAMS_without_exact_AURN"] > 0)
            | (daily["AURN_without_exact_CAMS"] > 0)
            | (daily["CAMS_missing_values"] > 0)
        ].to_string(index=False),
        "",
        "## Conflict interpretation",
        "- A CAMS-only timestamp means the CAMS hour exists but there is no ratified AURN observation at that exact UTC hour.",
        "- An AURN-only timestamp means a ratified AURN hour exists without a CAMS timestamp.",
        "- An adjacent-hour candidate indicates a nearby timestamp exists; it does not prove a timestamp error.",
        "- A missing CAMS concentration is recorded separately from a missing timestamp.",
        "- This audit does not infer why an AURN observation is absent (for example, invalid status, missing value, or no source record).",
        "",
        "## Detailed outputs",
        f"- Conflict timestamps: `{CONFLICT_FILE.as_posix()}`",
        f"- Daily coverage: `{DAILY_FILE.as_posix()}`",
        f"- Monthly coverage: `{MONTHLY_FILE.as_posix()}`",
    ]

    REPORT_FILE.write_text("\n".join(report), encoding="utf-8")

    print("\n" + "=" * 76)
    print("AUDIT COMPLETE")
    print(f"Total exact matches: {total_exact}")
    print(f"CAMS-only timestamps: {total_cams_only}")
    print(f"AURN-only timestamps: {total_aurn_only}")
    print(f"CAMS missing concentration values: {total_missing_values}")
    print(f"Conflict CSV: {CONFLICT_FILE}")
    print(f"Daily CSV: {DAILY_FILE}")
    print(f"Monthly CSV: {MONTHLY_FILE}")
    print(f"Report: {REPORT_FILE}")
    print("=" * 76)


if __name__ == "__main__":
    main()
