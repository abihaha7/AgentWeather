
import platform
from collections import namedtuple

# Compatibility workaround used in the previous CAMS processing scripts.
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


# ============================================================
# NOVEMBER 2023 CAMS / AURN NO2 VALIDATION
# ============================================================

cams_archive = Path(
    "data/raw/cams_test/cams_no2_2023_11_ranged.nc"
)

aurn_file = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

output_file = Path(
    "data/processed/cams_aurn_no2_validation_nov2023.csv"
)

lat_idx = 215
lon_idx = 248
expected_records = 720

print("=" * 65)
print("NOVEMBER 2023 CAMS / AURN NO2 VALIDATION")
print("=" * 65)

if not cams_archive.exists():
    raise FileNotFoundError(
        f"November CAMS archive not found: {cams_archive}"
    )

if not aurn_file.exists():
    raise FileNotFoundError(
        f"AURN source file not found: {aurn_file}"
    )


# ============================================================
# 1. LOAD CAMS DATA
# ============================================================

print("\nLoading November CAMS archive...")

with tempfile.TemporaryDirectory() as temp_dir:
    temp_dir = Path(temp_dir)

    if zipfile.is_zipfile(cams_archive):
        with zipfile.ZipFile(cams_archive, "r") as archive:
            nc_members = [
                name for name in archive.namelist()
                if name.lower().endswith(".nc")
            ]

            if not nc_members:
                raise RuntimeError(
                    "No NetCDF file found inside the CAMS archive."
                )

            if len(nc_members) > 1:
                print(
                    f"Multiple NetCDF files found: {len(nc_members)}. "
                    "Using the first file."
                )

            nc_name = nc_members[0]
            archive.extract(nc_name, temp_dir)
            nc_file = temp_dir / nc_name
    else:
        nc_file = cams_archive

    with h5py.File(nc_file, "r") as dataset:
        print("NetCDF variables:", list(dataset.keys()))

        if "time" not in dataset or "no2" not in dataset:
            raise RuntimeError(
                "The CAMS file does not contain the expected "
                "'time' and 'no2' variables."
            )

        cams_values = np.asarray(
            dataset["no2"][:, lat_idx, lon_idx],
            dtype=float
        )

        cams_time_values = np.asarray(dataset["time"][:])

        time_units = dataset["time"].attrs["units"]

        if isinstance(time_units, bytes):
            time_units = time_units.decode("utf-8")

        print("CAMS time units:", time_units)

        if "since" not in time_units:
            raise ValueError(
                f"Unexpected CAMS time units: {time_units}"
            )

        base_time_text = time_units.split("since", 1)[1].strip()
        base_time = pd.Timestamp(base_time_text, tz="UTC")

        cams_timestamps = (
            base_time
            + pd.to_timedelta(cams_time_values, unit="h")
        )

cams = pd.DataFrame({
    "timestamp": cams_timestamps,
    "cams_no2": cams_values
})

cams["timestamp"] = pd.to_datetime(
    cams["timestamp"], utc=True
)

print("\nCAMS records:", len(cams))
print(
    "CAMS timestamp range:",
    cams["timestamp"].min(),
    "to",
    cams["timestamp"].max()
)

if len(cams) != expected_records:
    raise ValueError(
        f"Expected {expected_records} November CAMS records, "
        f"but found {len(cams)}."
    )

if cams["cams_no2"].isna().any():
    raise ValueError(
        "CAMS NO2 data contains missing values at the selected grid cell."
    )

if cams["timestamp"].duplicated().any():
    raise ValueError("Duplicate CAMS timestamps detected.")


# ============================================================
# 2. LOAD AURN DATA
# ============================================================

print("\nLoading AURN observations...")

aurn_raw = pd.read_csv(
    aurn_file,
    skiprows=4,
    header=None
)

if aurn_raw.shape[1] <= 9:
    raise ValueError(
        "AURN file does not contain the expected date, time, "
        "NO2 concentration and NO2 status columns."
    )

# AURN column positions:
# 0 = Date
# 1 = Time
# 8 = Nitrogen dioxide concentration
# 9 = Nitrogen dioxide status

aurn = aurn_raw.iloc[:, [0, 1, 8, 9]].copy()

# CORRECTED MAPPING:
# Column 8 is the NO2 concentration.
# Column 9 is the ratification status.

aurn.columns = [
    "date",
    "time",
    "aurn_no2",
    "status"
]

print("Raw AURN records:", len(aurn))

print(
    "AURN status counts:",
    aurn["status"].value_counts(dropna=False).to_dict()
)

print(
    "\nAURN NO2 sample:",
    aurn["aurn_no2"].head().tolist()
)


# ============================================================
# 3. PARSE AURN TIMESTAMPS
# ============================================================

print("\nParsing AURN timestamps...")

date_text = aurn["date"].astype("string").str.strip()
time_text = aurn["time"].astype("string").str.strip()

is_24_hour = time_text.eq("24:00")

# Convert 24:00 to 00:00 on the following calendar day.
normalized_time = time_text.mask(is_24_hour, "00:00")

parsed_timestamps = pd.to_datetime(
    date_text + " " + normalized_time,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

parsed_timestamps = (
    parsed_timestamps
    + pd.to_timedelta(
        is_24_hour.fillna(False).astype(int),
        unit="D"
    )
)

# AURN values are GMT hour-ending.
# Subtract one hour exactly once to obtain the hourly timestamp.
parsed_timestamps = (
    parsed_timestamps - pd.Timedelta(hours=1)
)

aurn["timestamp"] = parsed_timestamps.dt.tz_localize("UTC")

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
    "Successfully parsed AURN timestamps:",
    aurn["timestamp"].notna().sum()
)

print(
    "Unparsed AURN timestamps:",
    aurn["timestamp"].isna().sum()
)

print(
    "AURN timestamp range:",
    aurn["timestamp"].min(),
    "to",
    aurn["timestamp"].max()
)


# Preserve all raw records before filtering.
aurn_all = aurn.copy()

print("\nAURN filtering:")
print("Records before filtering:", len(aurn))

aurn_valid = aurn[
    (aurn["status"] == "R")
    & (aurn["aurn_no2"].notna())
    & (aurn["aurn_no2"] >= 0)
    & (aurn["timestamp"].notna())
].copy()

print("Ratified usable AURN records:", len(aurn_valid))

print(
    "AURN status counts after parsing:",
    aurn["status"].value_counts(dropna=False).to_dict()
)


# ============================================================
# 4. DIAGNOSE UNMATCHED CAMS RECORDS
# ============================================================

print("\n" + "=" * 65)
print("UNMATCHED CAMS DIAGNOSTIC")
print("=" * 65)

aurn_raw_lookup = aurn_all[
    ["timestamp", "status", "aurn_no2"]
].copy()

unmatched = cams[
    ~cams["timestamp"].isin(aurn_valid["timestamp"])
].copy()

unmatched = unmatched.merge(
    aurn_raw_lookup,
    on="timestamp",
    how="left"
)

print("Unmatched CAMS records:", len(unmatched))

with_raw_record = 0
without_raw_record = 0

for _, row in unmatched.iterrows():
    print("\nTimestamp:", row["timestamp"])
    print("CAMS NO2:", row["cams_no2"])

    if pd.notna(row["status"]) or pd.notna(row["aurn_no2"]):
        with_raw_record += 1

        print("AURN status:", row["status"])
        print("AURN NO2:", row["aurn_no2"])

        if pd.isna(row["aurn_no2"]):
            print("Reason: missing AURN NO2 value")
        elif row["status"] != "R":
            print("Reason: AURN observation is not ratified")
        elif row["aurn_no2"] < 0:
            print("Reason: negative AURN NO2 value")
        else:
            print("Reason: AURN record failed validation filters")

    else:
        # A raw row can exist with both status and concentration missing.
        raw_exists = (
            aurn_all["timestamp"] == row["timestamp"]
        ).any()

        if raw_exists:
            with_raw_record += 1
            print("AURN status: missing")
            print("AURN NO2: missing")
            print("Reason: raw AURN row exists but fields are missing")
        else:
            without_raw_record += 1
            print("No raw AURN record exists for this timestamp.")

print(
    "\nUnmatched CAMS hours with an AURN raw record:",
    with_raw_record
)

print(
    "Unmatched CAMS hours without an AURN raw record:",
    without_raw_record
)


# ============================================================
# 5. MATCH CAMS AND AURN USING UNCHANGED TIMESTAMPS
# ============================================================

print("\nMatching CAMS and AURN timestamps...")

matched = cams.merge(
    aurn_valid[["timestamp", "aurn_no2"]],
    on="timestamp",
    how="inner"
)

matched = (
    matched
    .sort_values("timestamp")
    .reset_index(drop=True)
)

matched["error"] = (
    matched["cams_no2"] - matched["aurn_no2"]
)

matched["absolute_error"] = matched["error"].abs()

matched["hour"] = matched["timestamp"].dt.hour
matched["date"] = matched["timestamp"].dt.date

print("Matched records:", len(matched))

if len(matched) == 0:
    raise RuntimeError(
        "No CAMS and AURN timestamps matched. "
        "Check timestamp processing before continuing."
    )


# ============================================================
# 6. OVERALL VALIDATION METRICS
# ============================================================

correlation = matched["cams_no2"].corr(matched["aurn_no2"])

mae = matched["absolute_error"].mean()

rmse = np.sqrt(
    np.mean(matched["error"] ** 2)
)

bias = matched["error"].mean()

coverage = len(matched) / len(cams) * 100

print("\n" + "=" * 65)
print("OVERALL NOVEMBER VALIDATION")
print("=" * 65)

print("CAMS records:", len(cams))
print("Ratified usable AURN records:", len(aurn_valid))
print("Matched records:", len(matched))
print(f"Match coverage: {coverage:.2f}%")
print(f"Correlation: {correlation:.4f}")
print(f"MAE: {mae:.4f} µg/m³")
print(f"RMSE: {rmse:.4f} µg/m³")
print(f"Bias (CAMS - AURN): {bias:.4f} µg/m³")


# ============================================================
# 7. ERROR BY HOUR OF DAY
# ============================================================

print("\n========== ERROR BY HOUR ==========")

hourly = (
    matched.groupby("hour")
    .agg(
        observations=("error", "count"),
        MAE=("absolute_error", "mean"),
        RMSE=(
            "error",
            lambda values: np.sqrt(np.mean(values ** 2))
        ),
        bias=("error", "mean")
    )
    .reset_index()
)

print(
    hourly.to_string(
        index=False,
        formatters={
            "MAE": "{:.3f}".format,
            "RMSE": "{:.3f}".format,
            "bias": "{:.3f}".format
        }
    )
)


# ============================================================
# 8. ERROR BY AURN CONCENTRATION BAND
# ============================================================

print("\n========== ERROR BY CONCENTRATION BAND ==========")

bins = [0, 10, 20, 40, 60, 100, np.inf]

labels = [
    "0-10",
    "10-20",
    "20-40",
    "40-60",
    "60-100",
    "100+"
]

matched["concentration_band"] = pd.cut(
    matched["aurn_no2"],
    bins=bins,
    labels=labels,
    include_lowest=True,
    right=True
)

concentration = (
    matched.groupby(
        "concentration_band",
        observed=False
    )
    .agg(
        observations=("error", "count"),
        MAE=("absolute_error", "mean"),
        RMSE=(
            "error",
            lambda values: np.sqrt(np.mean(values ** 2))
        ),
        bias=("error", "mean")
    )
    .reset_index()
)

print(
    concentration.to_string(
        index=False,
        formatters={
            "MAE": lambda value: (
                f"{value:.3f}" if pd.notna(value) else "nan"
            ),
            "RMSE": lambda value: (
                f"{value:.3f}" if pd.notna(value) else "nan"
            ),
            "bias": lambda value: (
                f"{value:.3f}" if pd.notna(value) else "nan"
            )
        }
    )
)


# ============================================================
# 9. WORST 15 HOURS
# ============================================================

print("\n========== TOP 15 WORST HOURS ==========")

worst_hours = (
    matched.sort_values(
        "absolute_error",
        ascending=False
    )
    .head(15)
    [
        [
            "timestamp",
            "cams_no2",
            "aurn_no2",
            "error",
            "absolute_error"
        ]
    ]
)

print(worst_hours.to_string(index=False))


# ============================================================
# 10. WORST 10 DAYS
# ============================================================

print("\n========== WORST 10 DAYS ==========")

daily = (
    matched.groupby("date")
    .agg(
        observations=("error", "count"),
        MAE=("absolute_error", "mean"),
        RMSE=(
            "error",
            lambda values: np.sqrt(np.mean(values ** 2))
        ),
        bias=("error", "mean")
    )
    .reset_index()
    .sort_values("MAE", ascending=False)
)

print(
    daily.head(10).to_string(
        index=False,
        formatters={
            "MAE": "{:.3f}".format,
            "RMSE": "{:.3f}".format,
            "bias": "{:.3f}".format
        }
    )
)


# ============================================================
# 11. SAVE MATCHED VALIDATION DATA
# ============================================================

output_file.parent.mkdir(
    parents=True,
    exist_ok=True
)

matched.to_csv(
    output_file,
    index=False
)

print("\nMatched validation data saved to:")
print(output_file)

print("\n" + "=" * 65)
print("NOVEMBER 2023 VALIDATION COMPLETE")
print("=" * 65)
