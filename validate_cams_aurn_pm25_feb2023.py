
import platform
from collections import namedtuple

# Windows compatibility workaround — must run before h5py, NumPy and pandas
platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import zipfile
import tempfile
from pathlib import Path

import h5py
import numpy as np
import pandas as pd


print("\n========== CAMS-AURN PM2.5 VALIDATION: FEBRUARY 2023 ==========")

# --------------------------------------------------
# 1. FILE PATHS AND SELECTED GRID CELL
# --------------------------------------------------

cams_archive = Path(
    "data/raw/cams_test/cams_pm25_2023_02_ranged.nc"
)

aurn_file = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

output_file = Path(
    "data/processed/cams_aurn_pm25_validation_feb2023.csv"
)

lat_idx = 215
lon_idx = 248

if not cams_archive.exists():
    raise FileNotFoundError(cams_archive)

if not aurn_file.exists():
    raise FileNotFoundError(aurn_file)


# --------------------------------------------------
# 2. READ CAMS PM2.5 DATA
# --------------------------------------------------

print("\nReading CAMS archive...")

with tempfile.TemporaryDirectory() as temp_dir:

    with zipfile.ZipFile(cams_archive, "r") as archive:

        nc_files = [
            name for name in archive.namelist()
            if name.lower().endswith(".nc")
        ]

        if len(nc_files) != 1:
            raise ValueError(
                f"Expected one NetCDF file, found: {nc_files}"
            )

        extracted_path = archive.extract(
            nc_files[0],
            temp_dir
        )

    with h5py.File(extracted_path, "r") as dataset:

        print("CAMS variables:", list(dataset.keys()))

        if "pm2p5" not in dataset:
            raise KeyError("PM2.5 variable 'pm2p5' not found.")

        time_values = np.array(dataset["time"][:])

        time_units = dataset["time"].attrs["units"]

        if isinstance(time_units, bytes):
            time_units = time_units.decode("utf-8")

        print("CAMS time units:", time_units)

        origin_text = time_units.split("since", 1)[1].strip()
        origin = pd.Timestamp(origin_text)

        if origin.tzinfo is None:
            origin = origin.tz_localize("UTC")
        else:
            origin = origin.tz_convert("UTC")

        cams_timestamps = (
            origin
            + pd.to_timedelta(time_values, unit="h")
        )

        pm25_values = np.array(
            dataset["pm2p5"][:, lat_idx, lon_idx]
        )

        cams_df = pd.DataFrame({
            "timestamp": cams_timestamps,
            "cams_pm25": pm25_values
        })

print("CAMS records:", len(cams_df))

expected_hours = 28 * 24

if len(cams_df) != expected_hours:
    raise ValueError(
        f"Expected {expected_hours} February hours, "
        f"found {len(cams_df)}."
    )


# --------------------------------------------------
# 3. READ AURN OBSERVATIONS
# --------------------------------------------------

print("\nReading AURN observations...")

aurn_raw = pd.read_csv(
    aurn_file,
    skiprows=4
)

aurn_df = aurn_raw.iloc[:, [0, 1, 17, 18]].copy()

aurn_df.columns = [
    "date",
    "time",
    "aurn_pm25",
    "status"
]

print("Raw AURN records:", len(aurn_df))

print(
    "AURN status counts:",
    aurn_df["status"].value_counts(dropna=False).to_dict()
)

# Preserve original AURN date/time fields.
aurn_df["date"] = aurn_df["date"].astype(str).str.strip()
aurn_df["time"] = aurn_df["time"].astype(str).str.strip()

# Convert hour-ending 24:00 to 00:00 next day.
is_24_hour = aurn_df["time"].eq("24:00")

aurn_df.loc[is_24_hour, "time"] = "00:00"

aurn_df["timestamp"] = pd.to_datetime(
    aurn_df["date"] + " " + aurn_df["time"],
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

aurn_df.loc[is_24_hour, "timestamp"] += pd.Timedelta(days=1)

# AURN data is GMT hour-ending.
# Subtract one hour exactly once.
aurn_df["timestamp"] -= pd.Timedelta(hours=1)

aurn_df["timestamp"] = (
    aurn_df["timestamp"].dt.tz_localize("UTC")
)

aurn_df["aurn_pm25"] = pd.to_numeric(
    aurn_df["aurn_pm25"],
    errors="coerce"
)

print(
    "Successfully parsed AURN timestamps:",
    aurn_df["timestamp"].notna().sum()
)

print(
    "Unparsed AURN timestamps:",
    aurn_df["timestamp"].isna().sum()
)

# Preserve raw records before filtering.
aurn_raw_aligned = aurn_df.copy()

# Keep only ratified, valid PM2.5 observations.
aurn_valid = aurn_df[
    (aurn_df["status"] == "R")
    & aurn_df["aurn_pm25"].notna()
    & (aurn_df["aurn_pm25"] >= 0)
    & aurn_df["timestamp"].notna()
].copy()

print("AURN records before filtering:", len(aurn_df))
print("Ratified AURN PM2.5 records:", len(aurn_valid))


# --------------------------------------------------
# 4. FILTER FEBRUARY 2023
# --------------------------------------------------

start = pd.Timestamp("2023-02-01 00:00:00", tz="UTC")
end = pd.Timestamp("2023-03-01 00:00:00", tz="UTC")

cams_df = cams_df[
    (cams_df["timestamp"] >= start)
    & (cams_df["timestamp"] < end)
].copy()

aurn_raw_month = aurn_raw_aligned[
    (aurn_raw_aligned["timestamp"] >= start)
    & (aurn_raw_aligned["timestamp"] < end)
].copy()

aurn_valid = aurn_valid[
    (aurn_valid["timestamp"] >= start)
    & (aurn_valid["timestamp"] < end)
].copy()

print("\n========== TIMESTAMP CHECK ==========")

print("CAMS timestamp range:",
      cams_df["timestamp"].min(), "to", cams_df["timestamp"].max())

print("AURN timestamp range:",
      aurn_valid["timestamp"].min(), "to", aurn_valid["timestamp"].max())

print("CAMS timezone:", cams_df["timestamp"].dt.tz)
print("AURN timezone:", aurn_valid["timestamp"].dt.tz)


# --------------------------------------------------
# 5. FIND UNMATCHED CAMS RECORDS
# --------------------------------------------------

print("\n========== UNMATCHED CAMS DIAGNOSTIC ==========")

matched_timestamps = set(aurn_valid["timestamp"])

unmatched_cams = cams_df[
    ~cams_df["timestamp"].isin(matched_timestamps)
].copy()

print("Unmatched CAMS records:", len(unmatched_cams))

raw_timestamp_lookup = aurn_raw_month.set_index(
    "timestamp"
)

unmatched_with_raw = 0
unmatched_without_raw = 0

for _, row in unmatched_cams.iterrows():

    timestamp = row["timestamp"]

    print("\n----------------------------------------")
    print("CAMS timestamp:", timestamp)
    print("CAMS PM2.5:", row["cams_pm25"])

    if timestamp in raw_timestamp_lookup.index:

        raw_row = raw_timestamp_lookup.loc[timestamp]

        if isinstance(raw_row, pd.DataFrame):
            raw_row = raw_row.iloc[0]

        print("AURN status:", raw_row["status"])
        print("AURN PM2.5:", raw_row["aurn_pm25"])

        if pd.isna(raw_row["aurn_pm25"]):
            print("Possible reason: Missing AURN PM2.5 value")
        elif raw_row["status"] != "R":
            print("Possible reason: AURN record is not ratified")
        else:
            print("Possible reason: Check AURN record details")

        unmatched_with_raw += 1

    else:
        print("No raw AURN record at this timestamp")
        unmatched_without_raw += 1

print("\n========== DIAGNOSTIC SUMMARY ==========")
print("Unmatched CAMS hours with an AURN raw record:", unmatched_with_raw)
print("Unmatched CAMS hours without an AURN raw record:", unmatched_without_raw)


# --------------------------------------------------
# 6. MATCH CAMS AND AURN
# --------------------------------------------------

print("\nMatching CAMS and AURN timestamps...")

merged = cams_df.merge(
    aurn_valid[["timestamp", "aurn_pm25"]],
    on="timestamp",
    how="inner"
)

merged = merged.sort_values("timestamp").reset_index(drop=True)

merged["error"] = merged["cams_pm25"] - merged["aurn_pm25"]
merged["absolute_error"] = merged["error"].abs()

print("Matched records:", len(merged))


# --------------------------------------------------
# 7. OVERALL VALIDATION METRICS
# --------------------------------------------------

print("\n========== OVERALL VALIDATION ==========")

cams = merged["cams_pm25"].to_numpy()
aurn = merged["aurn_pm25"].to_numpy()
errors = cams - aurn

correlation = np.corrcoef(cams, aurn)[0, 1]
mae = np.mean(np.abs(errors))
rmse = np.sqrt(np.mean(errors ** 2))
bias = np.mean(errors)

print("CAMS records:", len(cams_df))
print("Ratified AURN records:", len(aurn_valid))
print("Matched records:", len(merged))
print(f"Correlation: {correlation:.4f}")
print(f"MAE: {mae:.3f} µg/m³")
print(f"RMSE: {rmse:.4f} µg/m³")
print(f"Bias (CAMS - AURN): {bias:.4f} µg/m³")


# --------------------------------------------------
# 8. ERROR BY HOUR OF DAY
# --------------------------------------------------

print("\n========== ERROR BY HOUR ==========")

merged["hour"] = merged["timestamp"].dt.hour

hourly_error = merged.groupby("hour").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    bias=("error", "mean")
)

print(hourly_error.round(3).to_string())


# --------------------------------------------------
# 9. ERROR BY PM2.5 CONCENTRATION BAND
# --------------------------------------------------

print("\n========== ERROR BY CONCENTRATION BAND ==========")

bins = [0, 5, 10, 15, 25, 50, np.inf]

labels = [
    "0-5",
    "5-10",
    "10-15",
    "15-25",
    "25-50",
    "50+"
]

merged["concentration_band"] = pd.cut(
    merged["aurn_pm25"],
    bins=bins,
    labels=labels,
    right=False,
    include_lowest=True
)

band_error = merged.groupby(
    "concentration_band",
    observed=False
).agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    bias=("error", "mean")
)

print(band_error.round(3).to_string())


# --------------------------------------------------
# 10. TOP 15 WORST HOURS
# --------------------------------------------------

print("\n========== TOP 15 WORST HOURS ==========")

worst_hours = merged.nlargest(
    15,
    "absolute_error"
)[[
    "timestamp",
    "cams_pm25",
    "aurn_pm25",
    "error",
    "absolute_error"
]]

print(worst_hours.to_string(index=False))


# --------------------------------------------------
# 11. WORST DAYS
# --------------------------------------------------

print("\n========== WORST DAYS ==========")

merged["date"] = merged["timestamp"].dt.date

daily_error = merged.groupby("date").agg(
    observations=("error", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=("error", lambda x: np.sqrt(np.mean(x ** 2))),
    bias=("error", "mean")
)

print(
    daily_error.sort_values(
        "MAE",
        ascending=False
    ).round(3).to_string()
)


# --------------------------------------------------
# 12. SAVE MATCHED VALIDATION DATA
# --------------------------------------------------

output_file.parent.mkdir(
    parents=True,
    exist_ok=True
)

merged.to_csv(output_file, index=False)

print("\nMatched validation data saved to:", output_file)

print("\n========== FEBRUARY PM2.5 VALIDATION COMPLETE ==========")
