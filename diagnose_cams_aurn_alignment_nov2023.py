
# ============================================================
# AGENTWEATHER
# CAMS / AURN NOVEMBER 2023 TIMESTAMP ALIGNMENT DIAGNOSTIC
#
# Compares:
#   - CAMS timestamps shifted -1 hour
#   - CAMS timestamps unchanged
#   - CAMS timestamps shifted +1 hour
#
# Uses the same matched observations for all three comparisons.
# Preserves raw AURN records for missing-data diagnosis.
# Saves separate November diagnostic outputs.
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

import h5py
import numpy as np
import pandas as pd


# ------------------------------------------------------------
# 3. FILE PATHS AND CONFIGURATION
# ------------------------------------------------------------

cams_archive = Path(
    "data/raw/cams_test/cams_no2_2023_11_ranged.nc"
)

aurn_file = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

output_dir = Path("data/processed")
output_dir.mkdir(parents=True, exist_ok=True)

lat_idx = 215
lon_idx = 248
expected_records = 720

print("=" * 65)
print("NOVEMBER 2023 CAMS / AURN TIMESTAMP ALIGNMENT DIAGNOSTIC")
print("=" * 65)

if not cams_archive.exists():
    raise FileNotFoundError(
        f"November CAMS archive not found: {cams_archive}"
    )

if not aurn_file.exists():
    raise FileNotFoundError(
        f"AURN source file not found: {aurn_file}"
    )


# ------------------------------------------------------------
# 4. EXTRACT CAMS NO2 DATA
# ------------------------------------------------------------

print("\nLoading November CAMS archive...", flush=True)

with tempfile.TemporaryDirectory() as temp_dir:

    temp_dir = Path(temp_dir)

    if zipfile.is_zipfile(cams_archive):

        with zipfile.ZipFile(cams_archive) as archive:

            nc_files = [
                name for name in archive.namelist()
                if name.lower().endswith(".nc")
            ]

            if not nc_files:
                raise FileNotFoundError(
                    "No NetCDF file found inside CAMS archive."
                )

            if len(nc_files) > 1:
                print(
                    f"Multiple NetCDF files found: {len(nc_files)}. "
                    "Using the first file."
                )

            nc_name = nc_files[0]
            archive.extract(nc_name, temp_dir)

        nc_path = temp_dir / nc_name

    else:
        nc_path = cams_archive

    with h5py.File(nc_path, "r") as dataset:

        print("NetCDF variables:", list(dataset.keys()))

        if "no2" not in dataset or "time" not in dataset:
            raise RuntimeError(
                "CAMS file does not contain expected "
                "'no2' and 'time' variables."
            )

        cams_values = np.asarray(
            dataset["no2"][:, lat_idx, lon_idx],
            dtype=float
        )

        time_values = np.asarray(dataset["time"][:])
        time_units = dataset["time"].attrs["units"]

        if isinstance(time_units, bytes):
            time_units = time_units.decode("utf-8")

        if "since" not in time_units:
            raise ValueError(
                f"Unexpected CAMS time units: {time_units}"
            )

        if len(cams_values) != expected_records:
            raise ValueError(
                f"Expected {expected_records} CAMS records, "
                f"got {len(cams_values)}"
            )

        if len(time_values) != expected_records:
            raise ValueError(
                f"Expected {expected_records} CAMS timestamps, "
                f"got {len(time_values)}"
            )

        origin_text = time_units.split("since", 1)[1].strip()

        origin = pd.Timestamp(origin_text)

        if origin.tzinfo is None:
            origin = origin.tz_localize("UTC")
        else:
            origin = origin.tz_convert("UTC")

        cams_times = (
            origin
            + pd.to_timedelta(time_values, unit="h")
        )

        cams = pd.DataFrame({
            "timestamp": cams_times,
            "cams_no2": cams_values
        })


print("\nCAMS records:", len(cams))
print("CAMS time units:", time_units)
print("CAMS timestamp range:")
print(
    cams["timestamp"].min(),
    "to",
    cams["timestamp"].max()
)

if cams["cams_no2"].isna().any():
    raise ValueError("CAMS contains missing NO2 values.")

if cams["timestamp"].duplicated().any():
    raise ValueError("Duplicate CAMS timestamps detected.")


# ------------------------------------------------------------
# 5. LOAD AURN DATA
# ------------------------------------------------------------

print("\nLoading AURN data...", flush=True)

aurn_raw = pd.read_csv(
    aurn_file,
    skiprows=4,
    header=None
)

print("Raw AURN records:", len(aurn_raw))

if aurn_raw.shape[1] <= 9:
    raise ValueError(
        "AURN file does not contain expected NO2 columns."
    )

# AURN column positions:
# 0 = Date
# 1 = Time
# 8 = Nitrogen dioxide concentration
# 9 = Nitrogen dioxide status

aurn = aurn_raw.iloc[:, [0, 1, 8, 9]].copy()

# Correct column mapping.
aurn.columns = [
    "date",
    "time",
    "aurn_no2",
    "status"
]

date_text = aurn["date"].astype("string").str.strip()
time_text = aurn["time"].astype("string").str.strip()

aurn["aurn_no2"] = pd.to_numeric(
    aurn["aurn_no2"],
    errors="coerce"
)

aurn["status"] = (
    aurn["status"]
    .astype("string")
    .str.strip()
)

print(
    "AURN status counts:",
    aurn["status"].value_counts(dropna=False).to_dict()
)

print(
    "AURN NO2 sample:",
    aurn["aurn_no2"].head().tolist()
)


# ------------------------------------------------------------
# 6. PARSE AURN TIMESTAMPS
# ------------------------------------------------------------

print("\nParsing AURN timestamps...", flush=True)

midnight_24 = time_text.eq("24:00")

time_for_parse = time_text.mask(
    midnight_24,
    "00:00"
)

parsed_timestamps = pd.to_datetime(
    date_text + " " + time_for_parse,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

parsed_timestamps = (
    parsed_timestamps
    + pd.to_timedelta(
        midnight_24.fillna(False).astype(int),
        unit="D"
    )
)

# AURN reports GMT hour-ending timestamps.
# Convert to the beginning of the represented hour.
parsed_timestamps -= pd.Timedelta(hours=1)

aurn["timestamp"] = parsed_timestamps.dt.tz_localize("UTC")

parsed_count = aurn["timestamp"].notna().sum()

print("Successfully parsed AURN timestamps:", parsed_count)
print("Unparsed AURN timestamps:", aurn["timestamp"].isna().sum())

print(
    "AURN timestamp range:",
    aurn["timestamp"].min(),
    "to",
    aurn["timestamp"].max()
)

if parsed_count == 0:
    raise ValueError("No AURN timestamps could be parsed.")


# ------------------------------------------------------------
# 7. PRESERVE RAW AURN AND FILTER RATIFIED DATA
# ------------------------------------------------------------

aurn_all = aurn.copy()

aurn_before_filter = len(aurn)

aurn_valid = aurn[
    (aurn["status"] == "R")
    & (aurn["aurn_no2"].notna())
    & (aurn["aurn_no2"] >= 0)
    & (aurn["timestamp"].notna())
].copy()

print("\nAURN filtering:")
print("Records before filtering:", aurn_before_filter)
print("Ratified usable records:", len(aurn_valid))

if aurn_valid.empty:
    raise ValueError("No usable ratified AURN records found.")


# ------------------------------------------------------------
# 8. CHECK UNMATCHED CAMS TIMESTAMPS
# ------------------------------------------------------------

print("\n========== UNMATCHED CAMS DIAGNOSTIC ==========")

unmatched_cams = cams[
    ~cams["timestamp"].isin(aurn_valid["timestamp"])
].copy()

print("Unmatched CAMS records:", len(unmatched_cams))

raw_timestamp_matches = 0

for _, cams_row in unmatched_cams.iterrows():

    timestamp = cams_row["timestamp"]

    print("\nTimestamp:", timestamp)
    print("CAMS NO2:", cams_row["cams_no2"])

    corresponding_aurn = aurn_all[
        aurn_all["timestamp"] == timestamp
    ]

    if corresponding_aurn.empty:

        print("No AURN raw record at this timestamp.")

    else:

        raw_timestamp_matches += 1

        for _, aurn_row in corresponding_aurn.iterrows():

            print(
                "AURN status:",
                repr(aurn_row["status"])
            )

            print(
                "AURN NO2:",
                aurn_row["aurn_no2"]
            )

            if pd.isna(aurn_row["aurn_no2"]):
                print("Reason: missing AURN NO2 value")

            elif aurn_row["aurn_no2"] < 0:
                print("Reason: negative AURN NO2 value")

            elif aurn_row["status"] != "R":
                print("Reason: AURN record is not ratified")

print("\nDiagnostic summary:")
print(
    "Unmatched CAMS hours with an AURN raw record:",
    raw_timestamp_matches
)

print(
    "Unmatched CAMS hours without an AURN raw record:",
    len(unmatched_cams) - raw_timestamp_matches
)



# ------------------------------------------------------------
# 9. ALIGNMENT COMPARISON
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("NOVEMBER CAMS / AURN TIMESTAMP ALIGNMENT COMPARISON")
print("=" * 65)

alignment_results = []
alignment_matches = {}

for shift_hours in [-1, 0, 1]:

    cams_test = cams.copy()

    # Preserve the original CAMS observation timestamp.
    cams_test["cams_original_timestamp"] = cams_test["timestamp"]

    # Shift only the timestamp used to match against AURN.
    cams_test["timestamp"] = (
        cams_test["cams_original_timestamp"]
        + pd.Timedelta(hours=shift_hours)
    )

    comparison = pd.merge(
        cams_test,
        aurn_valid[["timestamp", "aurn_no2"]],
        on="timestamp",
        how="inner"
    )

    comparison = comparison.dropna(
        subset=["cams_no2", "aurn_no2"]
    ).copy()

    if comparison.empty:
        raise ValueError(
            f"No matched records for CAMS shift {shift_hours}."
        )

    comparison["error"] = (
        comparison["cams_no2"] - comparison["aurn_no2"]
    )

    comparison["absolute_error"] = comparison["error"].abs()

    errors = comparison["error"]

    result = {
        "cams_timestamp_shift_hours": shift_hours,
        "matched_records": len(comparison),
        "correlation": comparison["cams_no2"].corr(
            comparison["aurn_no2"]
        ),
        "MAE": errors.abs().mean(),
        "RMSE": np.sqrt((errors ** 2).mean()),
        "bias": errors.mean()
    }

    alignment_results.append(result)
    alignment_matches[shift_hours] = comparison

    shift_label = {
        -1: "CAMS one hour earlier",
         0: "CAMS unchanged",
         1: "CAMS one hour later"
    }[shift_hours]

    print("\n" + "-" * 50)
    print(shift_label)
    print("-" * 50)

    print("CAMS shift:", shift_hours, "hour(s)")
    print("Matched records:", len(comparison))
    print("Correlation:", round(result["correlation"], 4))
    print("MAE:", round(result["MAE"], 4), "µg/m³")
    print("RMSE:", round(result["RMSE"], 4), "µg/m³")
    print("Bias:", round(result["bias"], 4), "µg/m³")


# ------------------------------------------------------------
# 10. ENSURE FAIR COMPARISON
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("COMMON ORIGINAL CAMS-RECORD COMPARISON")
print("=" * 65)

if not all(
    shift in alignment_matches
    for shift in [-1, 0, 1]
):
    raise ValueError(
        "One or more timestamp shifts produced no matched records."
    )

# Intersect ORIGINAL CAMS timestamps, not shifted comparison timestamps.
common_original_timestamps = set(
    alignment_matches[-1]["cams_original_timestamp"]
)

common_original_timestamps &= set(
    alignment_matches[0]["cams_original_timestamp"]
)

common_original_timestamps &= set(
    alignment_matches[1]["cams_original_timestamp"]
)

print(
    "Same original CAMS observations matched under all shifts:",
    len(common_original_timestamps)
)

if not common_original_timestamps:
    raise ValueError(
        "No common original CAMS observations across the three alignments."
    )

fair_results = []
fair_matches = {}

for shift_hours in [-1, 0, 1]:

    comparison = alignment_matches[shift_hours].copy()

    comparison = comparison[
        comparison["cams_original_timestamp"].isin(
            common_original_timestamps
        )
    ].copy()

    comparison = comparison.sort_values(
        "cams_original_timestamp"
    ).reset_index(drop=True)

    errors = (
        comparison["cams_no2"] - comparison["aurn_no2"]
    )

    result = {
        "cams_timestamp_shift_hours": shift_hours,
        "matched_records": len(comparison),
        "correlation": comparison["cams_no2"].corr(
            comparison["aurn_no2"]
        ),
        "MAE": errors.abs().mean(),
        "RMSE": np.sqrt((errors ** 2).mean()),
        "bias": errors.mean()
    }

    fair_results.append(result)
    fair_matches[shift_hours] = comparison

    print("\nCAMS shift:", shift_hours, "hour(s)")
    print("Matched records:", len(comparison))
    print("Correlation:", round(result["correlation"], 4))
    print("MAE:", round(result["MAE"], 4), "µg/m³")
    print("RMSE:", round(result["RMSE"], 4), "µg/m³")
    print("Bias:", round(result["bias"], 4), "µg/m³")



# ------------------------------------------------------------
# 11. SAVE ALIGNMENT COMPARISON
# ------------------------------------------------------------

alignment_summary = pd.DataFrame(alignment_results)

alignment_output = (
    output_dir
    / "cams_aurn_alignment_diagnostic_nov2023.csv"
)

alignment_summary.to_csv(
    alignment_output,
    index=False
)

fair_summary = pd.DataFrame(fair_results)

fair_output = (
    output_dir
    / "cams_aurn_alignment_nov2023_common_records.csv"
)

fair_summary.to_csv(
    fair_output,
    index=False
)

print("\nAlignment comparison saved to:")
print(alignment_output)

print("Common-record comparison saved to:")
print(fair_output)


# ------------------------------------------------------------
# 12. SAVE MATCHED DATA FOR EACH ALIGNMENT
# ------------------------------------------------------------

for shift_hours, comparison in alignment_matches.items():

    output_file = (
        output_dir
        / f"cams_aurn_alignment_nov2023_shift_{shift_hours:+d}h.csv"
    )

    comparison.to_csv(
        output_file,
        index=False
    )

    print("Saved:", output_file)


# ------------------------------------------------------------
# 13. SAVE COMMON-RECORD MATCHES
# ------------------------------------------------------------

for shift_hours, comparison in fair_matches.items():

    output_file = (
        output_dir
        / f"cams_aurn_alignment_nov2023_common_shift_{shift_hours:+d}h.csv"
    )

    comparison.to_csv(
        output_file,
        index=False
    )

    print("Saved:", output_file)


# ------------------------------------------------------------
# 14. BASELINE: SAME-TIMESTAMP COMPARISON
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("NOVEMBER BASELINE SAME-TIMESTAMP VALIDATION")
print("=" * 65)

matched = alignment_matches[0].copy()

matched["error"] = (
    matched["cams_no2"] - matched["aurn_no2"]
)

matched["absolute_error"] = matched["error"].abs()
matched["hour"] = matched["timestamp"].dt.hour
matched["date"] = matched["timestamp"].dt.date

matched["concentration_band"] = pd.cut(
    matched["aurn_no2"],
    bins=[0, 10, 20, 40, 60, 100, np.inf],
    labels=[
        "0-10",
        "10-20",
        "20-40",
        "40-60",
        "60-100",
        "100+"
    ],
    include_lowest=True
)

print("CAMS records:", len(cams))
print("Ratified AURN records in year:", len(aurn_valid))
print("Matched records:", len(matched))

print(
    "Match coverage:",
    round(len(matched) / len(cams) * 100, 2),
    "%"
)

print(
    "Correlation:",
    round(matched["cams_no2"].corr(matched["aurn_no2"]), 4)
)

print(
    "MAE:",
    round(matched["absolute_error"].mean(), 4),
    "µg/m³"
)

print(
    "RMSE:",
    round(np.sqrt((matched["error"] ** 2).mean()), 4),
    "µg/m³"
)

print(
    "Bias (CAMS - AURN):",
    round(matched["error"].mean(), 4),
    "µg/m³"
)


# ------------------------------------------------------------
# 15. ERROR BY HOUR OF DAY
# ------------------------------------------------------------

print("\n========== ERROR BY HOUR ==========")

hourly = matched.groupby(
    "hour",
    observed=True
).agg(
    records=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("error", lambda x: np.sqrt((x ** 2).mean())),
    bias=("error", "mean")
).reset_index()

print(hourly.to_string(index=False))


# ------------------------------------------------------------
# 16. ERROR BY CONCENTRATION BAND
# ------------------------------------------------------------

print("\n========== ERROR BY CONCENTRATION BAND ==========")

band_summary = matched.groupby(
    "concentration_band",
    observed=True
).agg(
    records=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("error", lambda x: np.sqrt((x ** 2).mean())),
    bias=("error", "mean")
).reset_index()

print(band_summary.to_string(index=False))


# ------------------------------------------------------------
# 17. WORST 15 HOURS
# ------------------------------------------------------------

print("\n========== WORST 15 HOURS ==========")

worst_hours = matched.nlargest(
    15,
    "absolute_error"
)[
    [
        "timestamp",
        "cams_no2",
        "aurn_no2",
        "error",
        "absolute_error"
    ]
]

print(worst_hours.to_string(index=False))


# ------------------------------------------------------------
# 18. WORST 10 DAYS
# ------------------------------------------------------------

print("\n========== WORST 10 DAYS ==========")

daily = matched.groupby("date").agg(
    records=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("error", lambda x: np.sqrt((x ** 2).mean())),
    bias=("error", "mean")
).reset_index()

worst_days = daily.nlargest(10, "MAE")

print(worst_days.to_string(index=False))


# ------------------------------------------------------------
# 19. SAVE BASELINE DIAGNOSTIC OUTPUTS
# ------------------------------------------------------------

baseline_output = (
    output_dir
    / "cams_aurn_alignment_nov2023_same_timestamp.csv"
)

matched.to_csv(
    baseline_output,
    index=False
)

hourly.to_csv(
    output_dir / "cams_aurn_alignment_nov2023_hourly.csv",
    index=False
)

band_summary.to_csv(
    output_dir / "cams_aurn_alignment_nov2023_concentration_bands.csv",
    index=False
)

daily.to_csv(
    output_dir / "cams_aurn_alignment_nov2023_daily.csv",
    index=False
)


# ------------------------------------------------------------
# 20. COMPLETION
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("NOVEMBER ALIGNMENT DIAGNOSTIC COMPLETE")
print("=" * 65)

print("\nFiles saved in:", output_dir)

print(
    "\nIMPORTANT: The November main validation CSV "
    "was not overwritten."
)

print(
    "All October diagnostic files remain unchanged."
)
