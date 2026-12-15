import platform
from collections import namedtuple

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import pandas as pd
from pathlib import Path

YEAR = 2024

BASE = Path("data/raw/uk_air_historical")
PROCESSED = Path("data/processed")
REPORTS = Path("reports")

PROCESSED.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

STATIONS = {
    "CLL2": {
        "name": "Bloomsbury",
        "file": "CLL2_2024_hourly_site.csv",
        "value_col": 17,
        "status_col": 18,
    },
    "CA1": {
        "name": "Camden Kerbside",
        "file": "CA1_2024.csv",
        "value_col": 14,
        "status_col": 15,
    },
    "MY1": {
        "name": "Marylebone Road",
        "file": "MY1_2024.csv",
        "value_col": 20,
        "status_col": 21,
    },
}


def load_station(code, config):

    path = BASE / config["file"]

    if not path.exists():
        raise FileNotFoundError(path)

    raw = pd.read_csv(
        path,
        skiprows=4,
        low_memory=False
    )

    required_col = max(
        config["value_col"],
        config["status_col"]
    )

    if raw.shape[1] <= required_col:
        raise ValueError(
            f"{code}: expected column {required_col}, "
            f"but file has {raw.shape[1]} columns"
        )

    date = raw.iloc[:, 0].astype("string").str.strip()
    time = raw.iloc[:, 1].astype("string").str.strip()

    value = pd.to_numeric(
        raw.iloc[:, config["value_col"]],
        errors="coerce"
    )

    status = (
        raw.iloc[:, config["status_col"]]
        .astype("string")
        .str.strip()
    )

    is_24 = time.eq("24:00")

    normalized_time = time.mask(is_24, "00:00")

    timestamp = pd.to_datetime(
        date + " " + normalized_time,
        format="%d-%m-%Y %H:%M",
        errors="coerce"
    )

    timestamp += pd.to_timedelta(
        is_24.fillna(False).astype(int),
        unit="D"
    )

    timestamp -= pd.Timedelta(hours=1)

    timestamp = timestamp.dt.tz_localize("UTC")

    data = pd.DataFrame({
        "timestamp": timestamp,
        "value": value,
        "status": status,
    })

    data = data[
        data["timestamp"].notna()
        & (data["timestamp"].dt.year == YEAR)
    ].copy()

    duplicates = data[
        data["timestamp"].duplicated(keep=False)
    ].sort_values("timestamp")

    if not duplicates.empty:
        raise ValueError(
            f"{code}: duplicate timestamps found. "
            f"Resolve before continuing."
        )

    data["ratified_valid"] = (
        data["status"].eq("R")
        & data["value"].notna()
        & (data["value"] >= 0)
    )

    valid = data[
        data["ratified_valid"]
    ][["timestamp", "value"]].copy()

    print(
        f"{code} {config['name']}: "
        f"source rows={len(raw)}, "
        f"parsed 2024={len(data)}, "
        f"ratified valid={len(valid)}, "
        f"unusable={len(data) - len(valid)}"
    )

    return data, valid


print("=" * 80)
print("2024 PM2.5 CROSS-STATION COVERAGE AUDIT")
print("=" * 80)

loaded = {}

for code, config in STATIONS.items():
    loaded[code] = load_station(code, config)


# ------------------------------------------------------------
# Build exact timestamp sets for ratified valid observations.
# ------------------------------------------------------------

valid_sets = {
    code: set(valid["timestamp"])
    for code, (_, valid) in loaded.items()
}


# ------------------------------------------------------------
# CLL2 missing/unusable timestamps.
# ------------------------------------------------------------

cll2_all, cll2_valid = loaded["CLL2"]

cll2_missing = cll2_all[
    ~cll2_all["ratified_valid"]
][["timestamp", "value", "status"]].copy()

cll2_missing = cll2_missing.rename(
    columns={
        "value": "cll2_pm25",
        "status": "cll2_status",
    }
)

cll2_missing["covered_by_ca1"] = (
    cll2_missing["timestamp"].isin(valid_sets["CA1"])
)

cll2_missing["covered_by_my1"] = (
    cll2_missing["timestamp"].isin(valid_sets["MY1"])
)

cll2_missing["covered_by_both"] = (
    cll2_missing["covered_by_ca1"]
    & cll2_missing["covered_by_my1"]
)

cll2_missing["covered_by_either"] = (
    cll2_missing["covered_by_ca1"]
    | cll2_missing["covered_by_my1"]
)

cll2_missing["covered_by_neither"] = (
    ~cll2_missing["covered_by_either"]
)


# ------------------------------------------------------------
# Timestamp-level station coverage audit.
# ------------------------------------------------------------

all_timestamps = pd.date_range(
    "2024-01-01 00:00:00",
    "2025-01-01 00:00:00",
    inclusive="left",
    freq="h",
    tz="UTC"
)

coverage = pd.DataFrame({
    "timestamp": all_timestamps
})

for code in STATIONS:
    coverage[f"{code}_valid"] = (
        coverage["timestamp"].isin(valid_sets[code])
    )

coverage["number_of_stations_valid"] = (
    coverage[
        ["CLL2_valid", "CA1_valid", "MY1_valid"]
    ].sum(axis=1)
)

coverage["month"] = coverage["timestamp"].dt.month
coverage["date"] = coverage["timestamp"].dt.date


# ------------------------------------------------------------
# Overall summary.
# ------------------------------------------------------------

print("\n========== OVERALL STATION COVERAGE ==========")

for code in STATIONS:

    count = int(
        coverage[f"{code}_valid"].sum()
    )

    print(
        f"{code}: {count}/8784 "
        f"({count / 8784 * 100:.2f}%)"
    )

print("\n========== CLL2 MISSING-HOUR INVESTIGATION ==========")

print("CLL2 unusable/missing hours:", len(cll2_missing))

print(
    "Covered by CA1:",
    int(cll2_missing["covered_by_ca1"].sum())
)

print(
    "Covered by MY1:",
    int(cll2_missing["covered_by_my1"].sum())
)

print(
    "Covered by both:",
    int(cll2_missing["covered_by_both"].sum())
)

print(
    "Covered by either:",
    int(cll2_missing["covered_by_either"].sum())
)

print(
    "Covered by neither:",
    int(cll2_missing["covered_by_neither"].sum())
)


# ------------------------------------------------------------
# Monthly coverage summary.
# ------------------------------------------------------------

monthly_rows = []

for month in range(1, 13):

    month_data = coverage[
        coverage["month"] == month
    ]

    missing = cll2_missing[
        cll2_missing["timestamp"].dt.month == month
    ]

    monthly_rows.append({

        "month": month,

        "month_name": month_data[
            "timestamp"
        ].iloc[0].strftime("%B"),

        "expected_hours": len(month_data),

        "cll2_valid": int(
            month_data["CLL2_valid"].sum()
        ),

        "ca1_valid": int(
            month_data["CA1_valid"].sum()
        ),

        "my1_valid": int(
            month_data["MY1_valid"].sum()
        ),

        "cll2_missing": len(missing),

        "cll2_gaps_ca1_covers": int(
            missing["covered_by_ca1"].sum()
        ),

        "cll2_gaps_my1_covers": int(
            missing["covered_by_my1"].sum()
        ),

        "cll2_gaps_either_covers": int(
            missing["covered_by_either"].sum()
        ),

        "cll2_gaps_neither_covers": int(
            missing["covered_by_neither"].sum()
        ),
    })

monthly_summary = pd.DataFrame(monthly_rows)

print("\n========== MONTHLY CROSS-STATION COVERAGE ==========")

print(
    monthly_summary.to_string(index=False)
)


# ------------------------------------------------------------
# Daily CLL2 missing-hour summary.
# ------------------------------------------------------------

daily_summary = (
    cll2_missing.assign(
        date=cll2_missing["timestamp"].dt.date
    )
    .groupby("date")
    .agg(
        cll2_missing_hours=("timestamp", "count"),
        ca1_covered=("covered_by_ca1", "sum"),
        my1_covered=("covered_by_my1", "sum"),
        either_covered=("covered_by_either", "sum"),
        neither_covered=("covered_by_neither", "sum"),
    )
    .reset_index()
)

# ------------------------------------------------------------
# Save outputs.
# ------------------------------------------------------------

outputs = {

    "station_coverage":
        PROCESSED / "pm25_2024_cross_station_coverage_audit.csv",

    "cll2_gaps":
        PROCESSED / "pm25_2024_bloomsbury_gaps_covered_by_other_stations.csv",

    "monthly":
        PROCESSED / "pm25_2024_cross_station_monthly_coverage.csv",

    "daily":
        PROCESSED / "pm25_2024_cross_station_daily_coverage.csv",
}

coverage.to_csv(
    outputs["station_coverage"],
    index=False
)

cll2_missing.to_csv(
    outputs["cll2_gaps"],
    index=False
)

monthly_summary.to_csv(
    outputs["monthly"],
    index=False
)

daily_summary.to_csv(
    outputs["daily"],
    index=False
)

print("\n========== SAVED OUTPUTS ==========")

for name, path in outputs.items():
    print(name, ":", path)


# ------------------------------------------------------------
# Markdown investigation report.
# ------------------------------------------------------------

report = [

    "# 2024 PM2.5 Cross-Station Coverage Investigation",

    "",

    "## Method",

    "",

    "- Stations: CLL2 Bloomsbury, CA1 Camden Kerbside, MY1 Marylebone Road.",

    "- Exact UTC hour-start timestamp matching.",

    "- AURN hour-ending timestamps converted by subtracting one hour.",

    "- Only ratified (R), numeric, non-negative observations count as valid.",

    "- No imputation or timestamp shifting.",

    "- CA1 and MY1 are coverage diagnostics only; they do not replace CLL2.",

    "",

    "## Overall coverage",

    "",

]

for code in STATIONS:

    count = int(coverage[f"{code}_valid"].sum())

    report.append(
        f"- {code}: {count}/8784 ({count / 8784 * 100:.2f}%)."
    )

report += [

    "",

    "## CLL2 missing-hour coverage",

    "",

    f"- CLL2 unusable hours: {len(cll2_missing)}",

    f"- Covered by CA1: {int(cll2_missing['covered_by_ca1'].sum())}",

    f"- Covered by MY1: {int(cll2_missing['covered_by_my1'].sum())}",

    f"- Covered by both: {int(cll2_missing['covered_by_both'].sum())}",

    f"- Covered by either: {int(cll2_missing['covered_by_either'].sum())}",

    f"- Covered by neither: {int(cll2_missing['covered_by_neither'].sum())}",

    "",

    "## Monthly coverage",

    "",

    "```",

    monthly_summary.to_string(index=False),

    "```",

    "",

    "## Interpretation",

    "",

    "- Coverage at another station does not establish the concentration at Bloomsbury.",

    "- Station records are not interchangeable.",

    "- Cross-station coverage identifies whether an hour was observed elsewhere, not whether CLL2 had an equipment failure.",

    "- Original CLL2 values and validation matches remain unchanged.",

    "",

    "## Output files",

    "",

]

for name, path in outputs.items():
    report.append(f"- {name}: `{path}`")

report_path = (
    REPORTS / "pm25_2024_cross_station_coverage_investigation.md"
)

report_path.write_text(
    "\n".join(report),
    encoding="utf-8"
)

print("\nSaved report:", report_path)

print("\nCROSS-STATION COVERAGE AUDIT COMPLETE")