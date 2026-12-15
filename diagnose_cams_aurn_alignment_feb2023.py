
# ============================================================
# AGENTWEATHER
# CAMS / AURN FEBRUARY 2023 TIMESTAMP ALIGNMENT DIAGNOSTIC
#
# Compares:
#   - CAMS timestamps unchanged
#   - CAMS timestamps shifted -1 hour
#   - CAMS timestamps shifted +1 hour
#
# Does NOT overwrite January validation or diagnostic files.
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
    "data/raw/cams_test/cams_no2_2023_02_ranged.nc"
)

aurn_file = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

output_dir = Path("data/processed")
output_dir.mkdir(parents=True, exist_ok=True)

lat_idx = 215
lon_idx = 248
expected_records = 672

print("=" * 65)
print("FEBRUARY 2023 CAMS / AURN TIMESTAMP ALIGNMENT DIAGNOSTIC")
print("=" * 65)

if not cams_archive.exists():
    raise FileNotFoundError(cams_archive)

if not aurn_file.exists():
    raise FileNotFoundError(aurn_file)


# ------------------------------------------------------------
# 4. EXTRACT CAMS NO2 DATA
# ------------------------------------------------------------

print("\nLoading CAMS February archive...", flush=True)

with tempfile.TemporaryDirectory() as temp_dir:

    with zipfile.ZipFile(cams_archive) as archive:

        nc_files = [
            name for name in archive.namelist()
            if name.endswith(".nc")
        ]

        if not nc_files:
            raise FileNotFoundError(
                "No NetCDF file found inside CAMS archive."
            )

        nc_name = nc_files[0]

        archive.extract(nc_name, temp_dir)

    nc_path = Path(temp_dir) / nc_name

    with h5py.File(nc_path, "r") as dataset:

        print("NetCDF variables:", list(dataset.keys()))

        cams_values = dataset["no2"][
            :,
            lat_idx,
            lon_idx
        ]

        time_values = dataset["time"][:]
        time_units = dataset["time"].attrs["units"]

        if isinstance(time_units, bytes):
            time_units = time_units.decode("utf-8")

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
            "cams_no2": np.asarray(
                cams_values,
                dtype=float
            )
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


# ------------------------------------------------------------
# 5. LOAD AURN DATA
# ------------------------------------------------------------

print("\nLoading AURN data...", flush=True)

aurn = pd.read_csv(
    aurn_file,
    skiprows=4
)

print("Raw AURN records:", len(aurn))

aurn = aurn.iloc[:, [0, 1, 8, 9]].copy()

aurn.columns = [
    "date",
    "time",
    "aurn_no2",
    "status"
]

aurn["date"] = aurn["date"].astype(str).str.strip()
aurn["time"] = aurn["time"].astype(str).str.strip()
aurn["status"] = aurn["status"].astype(str).str.strip()

aurn["aurn_no2"] = pd.to_numeric(
    aurn["aurn_no2"],
    errors="coerce"
)

print(
    "AURN status counts:",
    aurn["status"].value_counts(dropna=False).to_dict()
)


# ------------------------------------------------------------
# 6. PARSE AURN TIMESTAMPS
# ------------------------------------------------------------

print("\nParsing AURN timestamps...", flush=True)

midnight_24 = aurn["time"].eq("24:00")

time_for_parse = aurn["time"].replace({
    "24:00": "00:00"
})

aurn["timestamp"] = pd.to_datetime(
    aurn["date"] + " " + time_for_parse,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

aurn.loc[midnight_24, "timestamp"] += pd.Timedelta(days=1)

# AURN reports GMT hour-ending timestamps.
# Convert to the beginning of the represented hour.
aurn["timestamp"] -= pd.Timedelta(hours=1)

aurn["timestamp"] = aurn["timestamp"].dt.tz_localize("UTC")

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

aurn = aurn[
    (aurn["status"] == "R")
    & (aurn["aurn_no2"].notna())
    & (aurn["aurn_no2"] >= 0)
    & (aurn["timestamp"].notna())
].copy()

print("\nAURN filtering:")
print("Records before filtering:", aurn_before_filter)
print("Ratified usable records:", len(aurn))

if aurn.empty:
    raise ValueError("No usable ratified AURN records found.")


# ------------------------------------------------------------
# 8. CHECK UNMATCHED CAMS TIMESTAMPS
# ------------------------------------------------------------

print("\n========== UNMATCHED CAMS DIAGNOSTIC ==========")

unmatched_cams = cams[
    ~cams["timestamp"].isin(aurn["timestamp"])
].copy()

print("Unmatched CAMS records:", len(unmatched_cams))

if not unmatched_cams.empty:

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


raw_timestamp_matches = unmatched_cams[
    "timestamp"
].isin(aurn_all["timestamp"]).sum()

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
print("CAMS / AURN TIMESTAMP ALIGNMENT COMPARISON")
print("=" * 65)

alignment_results = []
alignment_matches = {}

for shift_hours in [-1, 0, 1]:

    cams_test = cams.copy()

    cams_test["timestamp"] = (
        cams_test["timestamp"]
        + pd.Timedelta(hours=shift_hours)
    )

    comparison = pd.merge(
        cams_test,
        aurn[["timestamp", "aurn_no2"]],
        on="timestamp",
        how="inner"
    )

    comparison = comparison.dropna(
        subset=["cams_no2", "aurn_no2"]
    ).copy()

    if comparison.empty:

        print(
            "\nCAMS shift:",
            shift_hours,
            "No matched records."
        )

        continue

    errors = (
        comparison["cams_no2"]
        - comparison["aurn_no2"]
    )

    mae = errors.abs().mean()
    rmse = np.sqrt((errors ** 2).mean())
    bias = errors.mean()

    correlation = comparison["cams_no2"].corr(
        comparison["aurn_no2"]
    )

    result = {
        "cams_timestamp_shift_hours": shift_hours,
        "matched_records": len(comparison),
        "correlation": correlation,
        "MAE": mae,
        "RMSE": rmse,
        "bias": bias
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
    print("Correlation:", round(correlation, 4))
    print("MAE:", round(mae, 4), "µg/m³")
    print("RMSE:", round(rmse, 4), "µg/m³")
    print("Bias:", round(bias, 4), "µg/m³")


# ------------------------------------------------------------
# 10. SAVE ALIGNMENT COMPARISON
# ------------------------------------------------------------

alignment_summary = pd.DataFrame(alignment_results)

alignment_output = (
    output_dir
    / "cams_aurn_alignment_diagnostic_feb2023.csv"
)

alignment_summary.to_csv(
    alignment_output,
    index=False
)

print("\nAlignment comparison saved to:")
print(alignment_output)


# ------------------------------------------------------------
# 11. SAVE MATCHED DATA FOR EACH ALIGNMENT
# ------------------------------------------------------------

for shift_hours, comparison in alignment_matches.items():

    output_file = (
        output_dir
        / f"cams_aurn_alignment_feb2023_shift_{shift_hours:+d}h.csv"
    )

    comparison.to_csv(
        output_file,
        index=False
    )

    print("Saved:", output_file)


# ------------------------------------------------------------
# 12. BASELINE: SAME-TIMESTAMP COMPARISON
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("BASELINE SAME-TIMESTAMP VALIDATION")
print("=" * 65)

if 0 not in alignment_matches:
    raise ValueError(
        "Same-timestamp comparison produced no matched records."
    )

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
print("Ratified AURN records in year:", len(aurn))
print("Matched records:", len(matched))
print("Match coverage:", round(len(matched) / len(cams) * 100, 2), "%")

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
# 13. ERROR BY HOUR OF DAY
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
# 14. ERROR BY CONCENTRATION BAND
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
# 15. WORST 15 HOURS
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
# 16. WORST 10 DAYS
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
# 17. SAVE BASELINE DIAGNOSTIC OUTPUTS
# ------------------------------------------------------------

baseline_output = (
    output_dir
    / "cams_aurn_alignment_feb2023_same_timestamp.csv"
)

matched.to_csv(
    baseline_output,
    index=False
)

hourly.to_csv(
    output_dir / "cams_aurn_alignment_feb2023_hourly.csv",
    index=False
)

band_summary.to_csv(
    output_dir / "cams_aurn_alignment_feb2023_concentration_bands.csv",
    index=False
)

daily.to_csv(
    output_dir / "cams_aurn_alignment_feb2023_daily.csv",
    index=False
)


# ------------------------------------------------------------
# 18. COMPLETION
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("FEBRUARY ALIGNMENT DIAGNOSTIC COMPLETE")
print("=" * 65)

print("\nFiles saved in:", output_dir)

print(
    "\nIMPORTANT: The original February validation CSV "
    "was not overwritten."
)

print(
    "A lower MAE or higher correlation does not, by itself, "
    "prove the correct physical timestamp convention."
)

print("\nAll diagnostic processing finished.")
