
import platform
from collections import namedtuple
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from pathlib import Path

# --------------------------------------------------
# 0. WINDOWS COMPATIBILITY WORKAROUND
# --------------------------------------------------

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import h5py
import numpy as np
import pandas as pd


# --------------------------------------------------
# 1. FILE PATHS AND LONDON CAMS GRID CELL
# --------------------------------------------------

cams_archive = Path(
    "data/raw/cams_test/cams_o3_2023_02_ranged.nc"
)

aurn_file = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

latitude_index = 215
longitude_index = 248

print(
    "\n========== CAMS-AURN O3 FEBRUARY 2023 VALIDATION ==========",
    flush=True
)

if not cams_archive.exists():
    raise FileNotFoundError(cams_archive)

if not aurn_file.exists():
    raise FileNotFoundError(aurn_file)


# --------------------------------------------------
# 2. EXTRACT CAMS HOURLY O3 VALUES
# --------------------------------------------------

print("\nReading CAMS archive...", flush=True)

with TemporaryDirectory() as temp:

    with ZipFile(cams_archive) as archive:

        members = archive.namelist()

        if not members:
            raise ValueError("CAMS archive contains no files.")

        netcdf_path = archive.extract(members[0], temp)

    with h5py.File(netcdf_path, "r") as dataset:

        cams_values = dataset["o3"][
            :, latitude_index, longitude_index
        ]

        time_values = dataset["time"][:]
        time_units = dataset["time"].attrs["units"]

        if isinstance(time_units, bytes):
            time_units = time_units.decode()

        origin_text = time_units.replace("hours since ", "")

        origin = pd.Timestamp(origin_text, tz="UTC")

        cams_times = origin + pd.to_timedelta(
            time_values, unit="h"
        )

cams = pd.DataFrame({
    "timestamp": cams_times,
    "cams_o3": np.asarray(cams_values, dtype=float)
})

print("CAMS records:", len(cams), flush=True)

if len(cams) != 672:
    raise ValueError(
        f"Expected 672 February CAMS records, found {len(cams)}."
    )

if cams["cams_o3"].isna().any():
    print("WARNING: CAMS contains missing O3 values.", flush=True)

print(
    "CAMS timestamp range:",
    cams["timestamp"].min(),
    "to",
    cams["timestamp"].max(),
    flush=True
)


# --------------------------------------------------
# 3. READ AURN OBSERVATIONS
# --------------------------------------------------

print("\nReading AURN observations...", flush=True)

aurn = pd.read_csv(aurn_file, skiprows=4)

# Columns:
# 0  = Date
# 1  = GMT hour-ending time
# 14 = Ozone concentration
# 15 = Ozone status

aurn = aurn.iloc[:, [0, 1, 14, 15]].copy()

aurn.columns = [
    "date",
    "time",
    "aurn_o3",
    "status"
]

aurn["date"] = aurn["date"].astype(str).str.strip()
aurn["time"] = aurn["time"].astype(str).str.strip()
aurn["status"] = aurn["status"].astype(str).str.strip()

aurn["aurn_o3"] = pd.to_numeric(
    aurn["aurn_o3"],
    errors="coerce"
)

print("Raw AURN records:", len(aurn), flush=True)

print(
    "AURN status counts:",
    aurn["status"].value_counts().to_dict(),
    flush=True
)


# --------------------------------------------------
# 4. PARSE AURN DATE AND TIME
# --------------------------------------------------

# AURN dates: DD-MM-YYYY
# AURN times: HH:MM
# Times represent GMT hour-ending observations.
#
# 24:00 means midnight on the following date.
# Convert 24:00 to 00:00, advance the date,
# then subtract one hour exactly once.

midnight_24 = aurn["time"].eq("24:00")

time_for_parse = aurn["time"].replace({
    "24:00": "00:00"
})

date_time = (
    aurn["date"] + " " + time_for_parse
)

aurn["timestamp"] = pd.to_datetime(
    date_time,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

aurn.loc[midnight_24, "timestamp"] += pd.Timedelta(days=1)

aurn["timestamp"] -= pd.Timedelta(hours=1)

aurn["timestamp"] = aurn["timestamp"].dt.tz_localize("UTC")

parsed_count = aurn["timestamp"].notna().sum()

print(
    "Successfully parsed AURN timestamps:",
    parsed_count,
    flush=True
)

print(
    "Unparsed AURN timestamps:",
    aurn["timestamp"].isna().sum(),
    flush=True
)

if parsed_count == 0:
    raise ValueError("No AURN timestamps could be parsed.")


# --------------------------------------------------
# 5. FILTER AURN TO FEBRUARY 2023
# --------------------------------------------------

feb_start = pd.Timestamp(
    "2023-02-01 00:00:00",
    tz="UTC"
)

mar_start = pd.Timestamp(
    "2023-03-01 00:00:00",
    tz="UTC"
)

aurn = aurn[
    (aurn["timestamp"] >= feb_start)
    & (aurn["timestamp"] < mar_start)
].copy()

print(
    "AURN February 2023 records:",
    len(aurn),
    flush=True
)

if aurn.empty:
    raise ValueError("No AURN February records found.")


# --------------------------------------------------
# 6. PRESERVE ALL FEBRUARY AURN RECORDS
# --------------------------------------------------

# Keep this copy BEFORE ratified-value filtering.
# It is needed to investigate unmatched CAMS hours.

aurn_all = aurn.copy()


# --------------------------------------------------
# 7. FILTER RATIFIED AURN O3 OBSERVATIONS
# --------------------------------------------------

aurn_before_filter = len(aurn)

aurn = aurn[
    (aurn["status"] == "R")
    & (aurn["aurn_o3"].notna())
    & (aurn["aurn_o3"] >= 0)
    & (aurn["timestamp"].notna())
].copy()

print(
    "February AURN records before ratified filtering:",
    aurn_before_filter,
    flush=True
)

print(
    "Ratified February AURN O3 records:",
    len(aurn),
    flush=True
)

if aurn.empty:
    raise ValueError("No ratified February AURN observations remain.")


# --------------------------------------------------
# 8. CHECK TIMESTAMP RANGES
# --------------------------------------------------

print("\n========== TIMESTAMP CHECK ==========")

print(
    "CAMS timestamp range:",
    cams["timestamp"].min(),
    "to",
    cams["timestamp"].max()
)

print(
    "AURN timestamp range:",
    aurn["timestamp"].min(),
    "to",
    aurn["timestamp"].max()
)

print("CAMS timezone:", cams["timestamp"].dt.tz)
print("AURN timezone:", aurn["timestamp"].dt.tz)


# --------------------------------------------------
# 9. INVESTIGATE UNMATCHED CAMS HOURS
# --------------------------------------------------

print("\n========== UNMATCHED CAMS DIAGNOSTIC ==========")

unmatched_cams = cams[
    ~cams["timestamp"].isin(aurn["timestamp"])
].copy()

print(
    "Unmatched CAMS records:",
    len(unmatched_cams),
    flush=True
)

if unmatched_cams.empty:

    print("Every CAMS timestamp has a ratified AURN match.")

else:

    for _, cams_row in unmatched_cams.iterrows():

        timestamp = cams_row["timestamp"]

        print("\n----------------------------------------")
        print("CAMS timestamp:", timestamp)
        print("CAMS O3:", cams_row["cams_o3"])

        corresponding_aurn = aurn_all[
            aurn_all["timestamp"] == timestamp
        ]

        if corresponding_aurn.empty:

            print("AURN record: NO RECORD AT THIS TIMESTAMP")

        else:

            for _, aurn_row in corresponding_aurn.iterrows():

                print("AURN status:", repr(aurn_row["status"]))
                print("AURN O3:", aurn_row["aurn_o3"])

                if pd.isna(aurn_row["aurn_o3"]):
                    reason = "Missing AURN O3 value"

                elif aurn_row["aurn_o3"] < 0:
                    reason = "Negative AURN O3 value"

                elif aurn_row["status"] != "R":
                    reason = "AURN observation is not ratified"

                else:
                    reason = (
                        "Ratified observation exists; "
                        "investigate duplicate timestamps or filtering"
                    )

                print("Possible reason:", reason)

    print("\n========== DIAGNOSTIC SUMMARY ==========")

    raw_timestamp_matches = unmatched_cams[
        "timestamp"
    ].isin(aurn_all["timestamp"]).sum()

    print(
        "Unmatched CAMS hours with an AURN raw record:",
        raw_timestamp_matches
    )

    print(
        "Unmatched CAMS hours without an AURN raw record:",
        len(unmatched_cams) - raw_timestamp_matches
    )


# --------------------------------------------------
# 10. MATCH IDENTICAL TIMESTAMPS
# --------------------------------------------------

print("\nMatching CAMS and AURN timestamps...", flush=True)

matched = pd.merge(
    cams,
    aurn[["timestamp", "aurn_o3"]],
    on="timestamp",
    how="inner"
)

print("Matched records:", len(matched), flush=True)

if matched.empty:
    raise ValueError("No matching CAMS/AURN timestamps found.")

matched = matched.dropna(
    subset=["cams_o3", "aurn_o3"]
).copy()

matched["error"] = (
    matched["cams_o3"] - matched["aurn_o3"]
)

matched["absolute_error"] = matched["error"].abs()

matched["hour"] = matched["timestamp"].dt.hour

matched["date"] = matched["timestamp"].dt.date


# --------------------------------------------------
# 11. OVERALL VALIDATION METRICS
# --------------------------------------------------

print("\n========== OVERALL VALIDATION ==========")

print("CAMS records:", len(cams))
print("Ratified AURN records:", len(aurn))
print("Matched records:", len(matched))

print(
    "AURN coverage against February CAMS hours:",
    round(len(matched) / len(cams) * 100, 2),
    "%"
)

correlation = matched["cams_o3"].corr(
    matched["aurn_o3"]
)

mae = matched["absolute_error"].mean()

rmse = np.sqrt(
    (matched["error"] ** 2).mean()
)

bias = matched["error"].mean()

print("Correlation:", round(correlation, 4))
print("MAE:", round(mae, 4), "µg/m³")
print("RMSE:", round(rmse, 4), "µg/m³")
print("Bias (CAMS - AURN):", round(bias, 4), "µg/m³")


# --------------------------------------------------
# 12. ERROR BY HOUR OF DAY
# --------------------------------------------------

print("\n========== ERROR BY HOUR ==========")

hourly = matched.groupby("hour").agg(
    observations=("error", "size"),
    MAE=("absolute_error", "mean"),
    bias=("error", "mean")
)

print(hourly.round(3).to_string())


# --------------------------------------------------
# 13. ERROR BY CONCENTRATION BAND
# --------------------------------------------------

print("\n========== ERROR BY CONCENTRATION BAND ==========")

# Descriptive O3 concentration bands in µg/m³.
# These are analysis bands, not AQI categories.

bands = [
    0, 40, 80, 120, 160, np.inf
]

labels = [
    "0-40", "40-80", "80-120", "120-160", "160+"
]

matched["concentration_band"] = pd.cut(
    matched["aurn_o3"],
    bins=bands,
    labels=labels,
    right=False
)

concentration = matched.groupby(
    "concentration_band",
    observed=False
).agg(
    observations=("error", "size"),
    MAE=("absolute_error", "mean"),
    bias=("error", "mean")
)

print(concentration.round(3).to_string())


# --------------------------------------------------
# 14. FIFTEEN LARGEST ABSOLUTE ERRORS
# --------------------------------------------------

print("\n========== TOP 15 WORST HOURS ==========")

worst_hours = matched.nlargest(
    15, "absolute_error"
)[[
    "timestamp",
    "cams_o3",
    "aurn_o3",
    "error",
    "absolute_error"
]]

print(worst_hours.to_string(index=False))


# --------------------------------------------------
# 15. WORST DAYS
# --------------------------------------------------

print("\n========== WORST DAYS ==========")

daily = matched.groupby("date").agg(
    observations=("error", "size"),
    MAE=("absolute_error", "mean"),
    RMSE=(
        "error",
        lambda x: np.sqrt((x ** 2).mean())
    ),
    bias=("error", "mean")
)

print(
    daily.sort_values(
        "MAE",
        ascending=False
    ).head(10).round(3).to_string()
)


# --------------------------------------------------
# 16. SAVE MATCHED VALIDATION DATA
# --------------------------------------------------

output_file = Path(
    "data/processed/cams_aurn_o3_validation_feb2023.csv"
)

output_file.parent.mkdir(
    parents=True,
    exist_ok=True
)

matched.to_csv(
    output_file,
    index=False
)

print(
    "\nMatched validation data saved to:",
    output_file,
    flush=True
)


# --------------------------------------------------
# 17. VALIDATION COMPLETE
# --------------------------------------------------

print(
    "\n========== FEBRUARY 2023 O3 VALIDATION COMPLETE ==========",
    flush=True
)
