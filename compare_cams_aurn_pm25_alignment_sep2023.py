import platform
from collections import namedtuple

# Windows compatibility workaround.
# This must run before importing NumPy or pandas.
platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import numpy as np
import pandas as pd
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

CAMS_FILE = Path(
    "data/processed/cams_aurn_pm25_validation_sep2023.csv"
)

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

OUTPUT_DIR = Path("data/processed")

OFFSETS = [-1, 0, 1]


# ============================================================
# STEP 1: LOAD CAMS SEPTEMBER OBSERVATIONS
# ============================================================

print("\n" + "=" * 70)
print("SEPTEMBER 2023 — CAMS/AURN TIMESTAMP ALIGNMENT COMPARISON")
print("=" * 70)

if not CAMS_FILE.exists():
    raise FileNotFoundError(CAMS_FILE)

if not AURN_FILE.exists():
    raise FileNotFoundError(AURN_FILE)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

cams = pd.read_csv(CAMS_FILE)

required_cams_columns = {"timestamp", "cams_pm25"}

if not required_cams_columns.issubset(cams.columns):
    raise ValueError(
        "CAMS file must contain timestamp and cams_pm25 columns."
    )

cams = cams[["timestamp", "cams_pm25"]].copy()

cams["timestamp"] = pd.to_datetime(
    cams["timestamp"],
    utc=True,
    errors="coerce"
)

cams["cams_pm25"] = pd.to_numeric(
    cams["cams_pm25"],
    errors="coerce"
)

cams = cams.dropna(
    subset=["timestamp", "cams_pm25"]
).copy()

cams = cams.sort_values("timestamp")

if cams["timestamp"].duplicated().any():
    raise ValueError("Duplicate CAMS timestamps detected.")

print("\nCAMS observations:", len(cams))
print("CAMS first timestamp:", cams["timestamp"].min())
print("CAMS last timestamp:", cams["timestamp"].max())


# ============================================================
# STEP 2: LOAD FULL-YEAR AURN BLOOMSBURY DATA
# ============================================================

raw = pd.read_csv(
    AURN_FILE,
    skiprows=4,
    low_memory=False
)

aurn = pd.DataFrame({
    "date_raw": raw.iloc[:, 0].astype(str).str.strip(),
    "time_raw": raw.iloc[:, 1].astype(str).str.strip(),
    "aurn_pm25": pd.to_numeric(
        raw.iloc[:, 17],
        errors="coerce"
    ),
    "status": raw.iloc[:, 18].astype(str).str.strip()
})

# Convert hour-ending 24:00 to next-day 00:00.
is_24 = aurn["time_raw"].str.match(
    r"^24:00(?::00)?$",
    na=False
)

aurn["time_clean"] = aurn["time_raw"].where(
    ~is_24,
    "00:00"
)

aurn["timestamp"] = pd.to_datetime(
    aurn["date_raw"] + " " + aurn["time_clean"],
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

aurn.loc[is_24, "timestamp"] = (
    aurn.loc[is_24, "timestamp"]
    + pd.Timedelta(days=1)
)

# Apply the established hour-ending conversion exactly once.
aurn["timestamp"] = (
    aurn["timestamp"] - pd.Timedelta(hours=1)
)

aurn["timestamp"] = (
    aurn["timestamp"].dt.tz_localize("UTC")
)

# Preserve the original AURN timestamp.
aurn["original_aurn_timestamp"] = aurn["timestamp"]

# Retain ratified, valid, non-negative measurements.
aurn = aurn.dropna(
    subset=["original_aurn_timestamp", "aurn_pm25"]
).copy()

aurn = aurn[
    (aurn["status"] == "R")
    & (aurn["aurn_pm25"] >= 0)
].copy()

aurn = aurn.sort_values("original_aurn_timestamp")

if aurn["original_aurn_timestamp"].duplicated().any():
    raise ValueError("Duplicate AURN timestamps detected.")

print("\nFull-year ratified AURN observations:", len(aurn))


# ============================================================
# STEP 3: CREATE MATCHES FOR -1, 0 AND +1 HOURS
# ============================================================

matched_by_offset = {}

for offset in OFFSETS:

    comparison = aurn[
        ["original_aurn_timestamp", "aurn_pm25"]
    ].copy()

    # Convention:
    # -1 means CAMS time t is compared with AURN time t-1 hour.
    # Therefore the AURN join key is original timestamp - offset.
    comparison["comparison_timestamp"] = (
        comparison["original_aurn_timestamp"]
        - pd.Timedelta(hours=offset)
    )

    comparison = comparison.rename(
        columns={
            "comparison_timestamp": "timestamp"
        }
    )

    matched = cams.merge(
        comparison[
            ["timestamp", "original_aurn_timestamp", "aurn_pm25"]
        ],
        on="timestamp",
        how="inner",
        validate="one_to_one"
    )

    matched_by_offset[offset] = matched

    print(
        f"\nOffset {offset:+d}h matches:",
        len(matched)
    )


# ============================================================
# STEP 4: KEEP COMMON CAMS TIMESTAMPS
# ============================================================

common_timestamps = set(
    matched_by_offset[-1]["timestamp"]
)

for offset in [0, 1]:
    common_timestamps.intersection_update(
        matched_by_offset[offset]["timestamp"]
    )

common_timestamps = sorted(common_timestamps)

if not common_timestamps:
    raise RuntimeError(
        "No common timestamps found across all three offsets."
    )

print("\n" + "=" * 70)
print("COMMON-TIMESTAMP COMPARISON")
print("=" * 70)

print("Common CAMS timestamps:", len(common_timestamps))

results = []

for offset in OFFSETS:

    matched = matched_by_offset[offset].copy()

    matched = matched[
        matched["timestamp"].isin(common_timestamps)
    ].copy()

    matched = matched.sort_values("timestamp")

    matched["error"] = (
        matched["cams_pm25"] - matched["aurn_pm25"]
    )

    matched["absolute_error"] = matched["error"].abs()

    correlation = (
        matched["cams_pm25"].corr(matched["aurn_pm25"])
        if len(matched) > 1
        else np.nan
    )

    mae = matched["absolute_error"].mean()

    rmse = np.sqrt(
        np.mean(matched["error"] ** 2)
    )

    bias = matched["error"].mean()

    results.append({
        "offset_hours": offset,
        "matched_observations": len(matched),
        "correlation": correlation,
        "MAE": mae,
        "RMSE": rmse,
        "bias": bias,
        "absolute_bias": abs(bias)
    })

    # Save each aligned dataset.
    output_file = OUTPUT_DIR / (
        f"cams_aurn_alignment_sep2023_shift_{offset:+d}h.csv"
    )

    matched.to_csv(output_file, index=False)

    print(f"\nOffset {offset:+d}h")
    print("-" * 45)
    print("Matched observations:", len(matched))
    print(f"Correlation: {correlation:.6f}")
    print(f"MAE: {mae:.6f}")
    print(f"RMSE: {rmse:.6f}")
    print(f"Bias: {bias:.6f}")
    print(f"Absolute bias: {abs(bias):.6f}")
    print("Saved:", output_file)


# ============================================================
# STEP 5: SAVE SUMMARY AND DIAGNOSTIC
# ============================================================

summary = pd.DataFrame(results)

summary_file = OUTPUT_DIR / (
    "cams_aurn_alignment_diagnostic_sep2023.csv"
)

summary.to_csv(summary_file, index=False)

print("\n" + "=" * 70)
print("ALIGNMENT SUMMARY")
print("=" * 70)

print(
    summary.to_string(
        index=False,
        float_format=lambda value: f"{value:.6f}"
    )
)

print("\nSaved summary:", summary_file)


# ============================================================
# STEP 6: IDENTIFY BEST RESULT FOR EACH METRIC
# ============================================================

print("\n" + "=" * 70)
print("BEST ALIGNMENT BY METRIC")
print("=" * 70)

print(
    "Best correlation:",
    int(summary.loc[
        summary["correlation"].idxmax(),
        "offset_hours"
    ]),
    "hour"
)

print(
    "Lowest MAE:",
    int(summary.loc[
        summary["MAE"].idxmin(),
        "offset_hours"
    ]),
    "hour"
)

print(
    "Lowest RMSE:",
    int(summary.loc[
        summary["RMSE"].idxmin(),
        "offset_hours"
    ]),
    "hour"
)

print(
    "Lowest absolute bias:",
    int(summary.loc[
        summary["absolute_bias"].idxmin(),
        "offset_hours"
    ]),
    "hour"
)

print("\nOriginal CAMS and AURN source files were not modified.")

print("\n" + "=" * 70)
print("SEPTEMBER ALIGNMENT COMPARISON COMPLETE")
print("=" * 70)