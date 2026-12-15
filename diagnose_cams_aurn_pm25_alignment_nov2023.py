
# ============================================================
# AGENTWEATHER
# CAMS / AURN NOVEMBER 2023 PM2.5 TIMESTAMP ALIGNMENT
#
# Script:
# cams_aurn_pm25_alignment_nov2023.py
#
# Compares CAMS timestamps shifted -1, 0 and +1 hours.
# Also performs a fair comparison using common original
# CAMS observations across all three shifts.
#
# All outputs are saved directly in data/processed/.
# Existing NO2 scripts and outputs are NOT modified.
# ============================================================

# ------------------------------------------------------------
# 1. WINDOWS COMPATIBILITY WORKAROUND
# ------------------------------------------------------------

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

# ------------------------------------------------------------
# 2. IMPORTS
# ------------------------------------------------------------

import zipfile
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

# ------------------------------------------------------------
# 3. CONFIGURATION
# ------------------------------------------------------------

YEAR = 2023
MONTH = 11

CAMS_ARCHIVE = Path(
    "data/raw/cams_test/cams_pm25_2023_11_ranged.nc"
)

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

# Save directly alongside the other CAMS/AURN files.
OUTPUT_DIR = Path("data/processed")

LAT_INDEX = 215
LON_INDEX = 248
EXPECTED_RECORDS = 720

AURN_DATE_COL = 0
AURN_TIME_COL = 1
AURN_PM25_COL = 17
AURN_STATUS_COL = 18

# ------------------------------------------------------------
# 4. HELPERS
# ------------------------------------------------------------

def find_coordinate(dataset, candidates):
    for name in candidates:
        if name in dataset.coords:
            return name

    raise KeyError(
        f"Could not find coordinate from {candidates}. "
        f"Available coordinates: {list(dataset.coords)}"
    )


def calculate_metrics(comparison):
    errors = (
        comparison["cams_pm25"] - comparison["aurn_pm25"]
    )

    return {
        "matched_records": len(comparison),
        "correlation": comparison["cams_pm25"].corr(
            comparison["aurn_pm25"]
        ),
        "MAE": errors.abs().mean(),
        "RMSE": np.sqrt((errors ** 2).mean()),
        "bias": errors.mean()
    }


def save_csv(dataframe, filename):
    path = OUTPUT_DIR / filename
    dataframe.to_csv(path, index=False)
    print("Saved:", path)


# ------------------------------------------------------------
# 5. CHECK INPUTS
# ------------------------------------------------------------

print("\n" + "=" * 65)
print("CAMS / AURN NOVEMBER 2023 PM2.5 ALIGNMENT DIAGNOSTIC")
print("=" * 65)

if not CAMS_ARCHIVE.exists():
    raise FileNotFoundError(CAMS_ARCHIVE)

if not AURN_FILE.exists():
    raise FileNotFoundError(AURN_FILE)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("CAMS archive:", CAMS_ARCHIVE)
print("AURN file:", AURN_FILE)
print("Output directory:", OUTPUT_DIR)

# ------------------------------------------------------------
# 6. LOAD CAMS PM2.5
# ------------------------------------------------------------

print("\nChecking CAMS archive integrity...")

with zipfile.ZipFile(CAMS_ARCHIVE, "r") as archive:
    integrity = archive.testzip()

    if integrity is not None:
        raise RuntimeError(
            f"ZIP integrity failure: {integrity}"
        )

    nc_members = [
        name for name in archive.namelist()
        if name.lower().endswith(".nc")
    ]

    if len(nc_members) != 1:
        raise RuntimeError(
            f"Expected exactly one NetCDF member, found: {nc_members}"
        )

    member_name = nc_members[0]

    with tempfile.TemporaryDirectory() as temp_dir:
        archive.extract(member_name, temp_dir)

        nc_path = Path(temp_dir) / member_name

        print("ZIP integrity: passed")
        print("NetCDF member:", member_name)
        print("Opening CAMS dataset...")

        with xr.open_dataset(
            nc_path,
            engine="h5netcdf"
        ) as dataset:

            if "pm2p5" not in dataset.data_vars:
                raise KeyError(
                    f"pm2p5 not found. Variables: "
                    f"{list(dataset.data_vars)}"
                )

            da = dataset["pm2p5"]

            lat_name = find_coordinate(
                dataset, ["latitude", "lat"]
            )

            lon_name = find_coordinate(
                dataset, ["longitude", "lon"]
            )

            time_name = find_coordinate(
                dataset, ["time", "valid_time"]
            )

            lat_dim = dataset[lat_name].dims[0]
            lon_dim = dataset[lon_name].dims[0]

            if LAT_INDEX >= dataset.sizes[lat_dim]:
                raise IndexError("CAMS latitude index out of range.")

            if LON_INDEX >= dataset.sizes[lon_dim]:
                raise IndexError("CAMS longitude index out of range.")

            latitude = float(
                dataset[lat_name].isel(
                    {lat_dim: LAT_INDEX}
                ).values
            )

            longitude = float(
                dataset[lon_name].isel(
                    {lon_dim: LON_INDEX}
                ).values
            )

            print("Selected grid cell:", LAT_INDEX, LON_INDEX)
            print("Coordinates:", latitude, longitude)
            print("Variable units:", da.attrs.get("units", "unknown"))

            cams_values = da.isel({
                lat_dim: LAT_INDEX,
                lon_dim: LON_INDEX
            }).values

            cams_times = dataset[time_name].values

            cams = pd.DataFrame({
                "timestamp": pd.to_datetime(
                    cams_times,
                    utc=True
                ),
                "cams_pm25": np.asarray(
                    cams_values,
                    dtype=float
                )
            })

# ------------------------------------------------------------
# 7. FILTER CAMS TO NOVEMBER
# ------------------------------------------------------------

cams = cams.dropna(
    subset=["timestamp", "cams_pm25"]
)

cams = cams[
    (cams["timestamp"].dt.year == YEAR)
    & (cams["timestamp"].dt.month == MONTH)
].copy()

cams = cams.sort_values("timestamp").reset_index(drop=True)

if cams.empty:
    raise RuntimeError("No November CAMS observations found.")

if cams["timestamp"].duplicated().any():
    raise ValueError("Duplicate CAMS timestamps detected.")

if len(cams) != EXPECTED_RECORDS:
    raise ValueError(
        f"Expected {EXPECTED_RECORDS} November CAMS records, "
        f"found {len(cams)}."
    )

print("\nCAMS observations:", len(cams))
print(
    "CAMS range:",
    cams["timestamp"].min(),
    "to",
    cams["timestamp"].max()
)

# ------------------------------------------------------------
# 8. LOAD AND PARSE AURN PM2.5
# ------------------------------------------------------------

print("\nLoading AURN PM2.5...")

aurn_raw = pd.read_csv(
    AURN_FILE,
    skiprows=4,
    low_memory=False
)

if aurn_raw.shape[1] <= AURN_STATUS_COL:
    raise ValueError("AURN file does not contain expected PM2.5 columns.")

aurn = pd.DataFrame({
    "date_raw": aurn_raw.iloc[:, AURN_DATE_COL].astype("string").str.strip(),
    "time_raw": aurn_raw.iloc[:, AURN_TIME_COL].astype("string").str.strip(),
    "aurn_pm25": pd.to_numeric(
        aurn_raw.iloc[:, AURN_PM25_COL],
        errors="coerce"
    ),
    "status": aurn_raw.iloc[:, AURN_STATUS_COL].astype("string").str.strip()
})

is_24 = aurn["time_raw"].eq("24:00")

time_clean = aurn["time_raw"].mask(is_24, "00:00")

parsed = pd.to_datetime(
    aurn["date_raw"] + " " + time_clean,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

parsed = parsed + pd.to_timedelta(
    is_24.fillna(False).astype(int),
    unit="D"
)

# AURN hour-ending -> hour-starting, then UTC.
parsed = parsed - pd.Timedelta(hours=1)

aurn["timestamp"] = parsed.dt.tz_localize("UTC")

aurn_all = aurn.copy()

aurn = aurn.dropna(
    subset=["timestamp", "aurn_pm25"]
)

aurn = aurn[
    (aurn["status"] == "R")
    & (aurn["aurn_pm25"] >= 0)
    & (aurn["timestamp"].dt.year == YEAR)
    & (aurn["timestamp"].dt.month == MONTH)
].copy()

aurn = aurn.sort_values("timestamp").reset_index(drop=True)

if aurn.empty:
    raise RuntimeError("No ratified November AURN PM2.5 observations.")

if aurn["timestamp"].duplicated().any():
    raise ValueError("Duplicate ratified AURN timestamps detected.")

print("Raw AURN rows:", len(aurn_raw))
print("Ratified November AURN observations:", len(aurn))
print(
    "AURN range:",
    aurn["timestamp"].min(),
    "to",
    aurn["timestamp"].max()
)

# ------------------------------------------------------------
# 9. UNMATCHED CAMS DIAGNOSTIC
# ------------------------------------------------------------

print("\n========== UNMATCHED CAMS DIAGNOSTIC ==========")

unmatched = cams[
    ~cams["timestamp"].isin(aurn["timestamp"])
].copy()

unmatched_rows = []

for _, row in unmatched.iterrows():
    matching_raw = aurn_all[
        aurn_all["timestamp"] == row["timestamp"]
    ]

    if matching_raw.empty:
        reason = "No AURN raw record at timestamp"
    else:
        statuses = matching_raw["status"].fillna("").tolist()
        values = matching_raw["aurn_pm25"].tolist()

        if all(pd.isna(value) for value in values):
            reason = "AURN PM2.5 value missing"
        elif all(status != "R" for status in statuses):
            reason = "AURN record not ratified"
        else:
            reason = "AURN value invalid or negative"

    unmatched_rows.append({
        "timestamp": row["timestamp"],
        "cams_pm25": row["cams_pm25"],
        "reason": reason
    })

unmatched_diagnostic = pd.DataFrame(unmatched_rows)

print("Unmatched CAMS observations:", len(unmatched))
print(
    unmatched_diagnostic["reason"].value_counts().to_string()
    if not unmatched_diagnostic.empty
    else "No unmatched records."
)

save_csv(
    unmatched_diagnostic,
    "cams_aurn_pm25_alignment_nov2023_unmatched.csv"
)

# ------------------------------------------------------------
# 10. ALIGNMENT COMPARISON: -1, 0, +1 HOURS
# ------------------------------------------------------------

print("\n========== ALIGNMENT COMPARISON ==========")

alignment_matches = {}
alignment_results = []

for shift in [-1, 0, 1]:

    cams_test = cams.copy()

    cams_test["cams_original_timestamp"] = cams_test["timestamp"]

    cams_test["timestamp"] = (
        cams_test["cams_original_timestamp"]
        + pd.Timedelta(hours=shift)
    )

    comparison = cams_test.merge(
        aurn[["timestamp", "aurn_pm25"]],
        on="timestamp",
        how="inner",
        validate="one_to_one"
    )

    if comparison.empty:
        raise RuntimeError(
            f"No matched observations for shift {shift}."
        )

    comparison["error"] = (
        comparison["cams_pm25"] - comparison["aurn_pm25"]
    )

    comparison["absolute_error"] = comparison["error"].abs()

    comparison = comparison.sort_values(
        "cams_original_timestamp"
    ).reset_index(drop=True)

    metrics = calculate_metrics(comparison)

    metrics["cams_timestamp_shift_hours"] = shift

    alignment_results.append(metrics)
    alignment_matches[shift] = comparison

    print(
        f"\nShift {shift:+d}h | "
        f"Records: {metrics['matched_records']} | "
        f"Correlation: {metrics['correlation']:.4f} | "
        f"MAE: {metrics['MAE']:.4f} | "
        f"RMSE: {metrics['RMSE']:.4f} | "
        f"Bias: {metrics['bias']:.4f}"
    )

    save_csv(
        comparison,
        f"cams_aurn_pm25_alignment_nov2023_shift_{shift:+d}h.csv"
    )

# ------------------------------------------------------------
# 11. FAIR COMMON-RECORD COMPARISON
# ------------------------------------------------------------

print("\n========== COMMON ORIGINAL CAMS RECORDS ==========")

common_timestamps = set(
    alignment_matches[-1]["cams_original_timestamp"]
)

common_timestamps &= set(
    alignment_matches[0]["cams_original_timestamp"]
)

common_timestamps &= set(
    alignment_matches[1]["cams_original_timestamp"]
)

if not common_timestamps:
    raise RuntimeError(
        "No common original CAMS observations across all shifts."
    )

print("Common original CAMS observations:", len(common_timestamps))

fair_results = []

for shift in [-1, 0, 1]:

    comparison = alignment_matches[shift]

    comparison = comparison[
        comparison["cams_original_timestamp"].isin(common_timestamps)
    ].copy()

    comparison = comparison.sort_values(
        "cams_original_timestamp"
    ).reset_index(drop=True)

    metrics = calculate_metrics(comparison)
    metrics["cams_timestamp_shift_hours"] = shift

    fair_results.append(metrics)

    save_csv(
        comparison,
        f"cams_aurn_pm25_alignment_nov2023_common_shift_{shift:+d}h.csv"
    )

    print(
        f"Shift {shift:+d}h | "
        f"Records: {metrics['matched_records']} | "
        f"Correlation: {metrics['correlation']:.4f} | "
        f"MAE: {metrics['MAE']:.4f} | "
        f"RMSE: {metrics['RMSE']:.4f} | "
        f"Bias: {metrics['bias']:.4f}"
    )

save_csv(
    pd.DataFrame(alignment_results),
    "cams_aurn_pm25_alignment_nov2023_summary.csv"
)

save_csv(
    pd.DataFrame(fair_results),
    "cams_aurn_pm25_alignment_nov2023_common_records.csv"
)

# ------------------------------------------------------------
# 12. SAME-TIMESTAMP BASELINE ANALYSIS
# ------------------------------------------------------------

matched = alignment_matches[0].copy()

matched["hour"] = matched["timestamp"].dt.hour
matched["date"] = matched["timestamp"].dt.strftime("%Y-%m-%d")

matched["concentration_band"] = pd.cut(
    matched["aurn_pm25"],
    bins=[0, 5, 10, 15, 25, 50, np.inf],
    labels=["0-5", "5-10", "10-15", "15-25", "25-50", "50+"],
    right=False,
    include_lowest=True
)

print("\n========== SAME-TIMESTAMP BASELINE ==========")

baseline_metrics = calculate_metrics(matched)

print("Matched observations:", baseline_metrics["matched_records"])
print("Correlation:", round(baseline_metrics["correlation"], 4))
print("MAE:", round(baseline_metrics["MAE"], 4))
print("RMSE:", round(baseline_metrics["RMSE"], 4))
print("Bias:", round(baseline_metrics["bias"], 4))

save_csv(
    matched,
    "cams_aurn_pm25_alignment_nov2023_same_timestamp.csv"
)

# ------------------------------------------------------------
# 13. HOURLY ANALYSIS
# ------------------------------------------------------------

hourly = (
    matched.groupby("hour")
    .agg(
        observations=("error", "size"),
        mean_cams=("cams_pm25", "mean"),
        mean_aurn=("aurn_pm25", "mean"),
        MAE=("absolute_error", "mean"),
        RMSE=("error", lambda x: np.sqrt((x ** 2).mean())),
        bias=("error", "mean")
    )
    .reset_index()
)

save_csv(
    hourly,
    "cams_aurn_pm25_alignment_nov2023_hourly.csv"
)

# ------------------------------------------------------------
# 14. CONCENTRATION BAND ANALYSIS
# ------------------------------------------------------------

bands = (
    matched.dropna(subset=["concentration_band"])
    .groupby("concentration_band", observed=False)
    .agg(
        observations=("error", "size"),
        MAE=("absolute_error", "mean"),
        RMSE=("error", lambda x: np.sqrt((x ** 2).mean())),
        bias=("error", "mean")
    )
    .reset_index()
)

save_csv(
    bands,
    "cams_aurn_pm25_alignment_nov2023_concentration_bands.csv"
)

# ------------------------------------------------------------
# 15. DAILY ANALYSIS
# ------------------------------------------------------------

daily = (
    matched.groupby("date")
    .agg(
        observations=("error", "size"),
        mean_cams=("cams_pm25", "mean"),
        mean_aurn=("aurn_pm25", "mean"),
        MAE=("absolute_error", "mean"),
        RMSE=("error", lambda x: np.sqrt((x ** 2).mean())),
        bias=("error", "mean")
    )
    .reset_index()
)

daily = daily.sort_values("MAE", ascending=False)

save_csv(
    daily,
    "cams_aurn_pm25_alignment_nov2023_daily.csv"
)

# ------------------------------------------------------------
# 16. WORST ERRORS
# ------------------------------------------------------------

worst = matched.nlargest(
    20,
    "absolute_error"
)[
    [
        "timestamp",
        "cams_pm25",
        "aurn_pm25",
        "error",
        "absolute_error"
    ]
]

save_csv(
    worst,
    "cams_aurn_pm25_alignment_nov2023_worst_errors.csv"
)

# ------------------------------------------------------------
# 17. COMPLETION
# ------------------------------------------------------------

print("\n" + "=" * 65)
print("CAMS / AURN NOVEMBER 2023 PM2.5 ALIGNMENT DIAGNOSTIC COMPLETE")
print("=" * 65)

print("CAMS observations:", len(cams))
print("Ratified AURN observations:", len(aurn))
print("Same-timestamp matches:", len(matched))
print(
    "Same-timestamp CAMS coverage:",
    f"{len(matched) / len(cams) * 100:.2f}%"
)

print("\nAll PM2.5 alignment outputs saved in:")
print(OUTPUT_DIR)

print("\nOriginal CAMS and AURN source files were not modified.")
print("Existing November NO2 alignment files were not modified.")
