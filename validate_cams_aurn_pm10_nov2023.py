
from pathlib import Path
import tempfile
import zipfile

import numpy as np
import pandas as pd
import xarray as xr


# ============================================================
# NOVEMBER 2023 CAMS-AURN PM10 VALIDATION
# ============================================================

CAMS_FILE = Path(
    "data/raw/cams_test/cams_pm10_2023_11_ranged.nc"
)

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

OUTPUT_FILE = Path(
    "data/processed/cams_aurn_pm10_validation_nov2023.csv"
)

YEAR = 2023
MONTH = 11

LAT_IDX = 215
LON_IDX = 248

EXPECTED_HOURS = 720


# ============================================================
# 1. CHECK INPUT FILES
# ============================================================

print("\n========== NOVEMBER PM10 VALIDATION ==========")

if not CAMS_FILE.exists():
    raise FileNotFoundError(CAMS_FILE)

if not AURN_FILE.exists():
    raise FileNotFoundError(AURN_FILE)

print("CAMS file:", CAMS_FILE)
print("CAMS size:", CAMS_FILE.stat().st_size)
print("AURN file:", AURN_FILE)


# ============================================================
# 2. LOAD CAMS NOVEMBER DATA
# ============================================================

print("\n========== LOADING CAMS NOVEMBER PM10 ==========")

with zipfile.ZipFile(CAMS_FILE, "r") as archive:

    bad_member = archive.testzip()

    if bad_member is not None:
        raise RuntimeError(
            f"CAMS ZIP integrity failed: {bad_member}"
        )

    members = archive.namelist()

    if len(members) != 1:
        raise RuntimeError(
            f"Expected one NetCDF member, found: {members}"
        )

    member = members[0]

    print("NetCDF member:", member)

    with tempfile.TemporaryDirectory() as temp_dir:

        extracted_file = archive.extract(
            member,
            path=temp_dir
        )

        with xr.open_dataset(
            extracted_file,
            engine="h5netcdf"
        ) as ds:

            print("CAMS variables:", list(ds.data_vars))

            if "pm10" not in ds:
                raise KeyError(
                    "Expected CAMS variable 'pm10' was not found."
                )

            if "time" not in ds:
                raise KeyError(
                    "CAMS time coordinate was not found."
                )

            pm10 = ds["pm10"]

            lat_dim = next(
                (
                    dim for dim in pm10.dims
                    if dim.lower() in ("lat", "latitude")
                ),
                None
            )

            lon_dim = next(
                (
                    dim for dim in pm10.dims
                    if dim.lower() in ("lon", "longitude")
                ),
                None
            )

            if lat_dim is None or lon_dim is None:
                raise RuntimeError(
                    f"Could not identify latitude/longitude dimensions: "
                    f"{pm10.dims}"
                )

            if LAT_IDX >= pm10.sizes[lat_dim]:
                raise IndexError("Latitude index is outside the grid.")

            if LON_IDX >= pm10.sizes[lon_dim]:
                raise IndexError("Longitude index is outside the grid.")

            selected = pm10.isel(
                {
                    lat_dim: LAT_IDX,
                    lon_dim: LON_IDX
                }
            )

            cams_values = np.asarray(
                selected.values,
                dtype=float
            ).reshape(-1)

            cams_times = pd.to_datetime(
                ds["time"].values,
                utc=True
            )

            if len(cams_times) != len(cams_values):
                raise RuntimeError(
                    "CAMS timestamp and value counts do not match."
                )

            cams = pd.DataFrame(
                {
                    "timestamp": cams_times,
                    "cams_pm10": cams_values
                }
            )


# Keep valid, nonnegative CAMS values.
cams = cams[
    np.isfinite(cams["cams_pm10"])
    & (cams["cams_pm10"] >= 0)
].copy()

cams = cams[
    (cams["timestamp"].dt.year == YEAR)
    & (cams["timestamp"].dt.month == MONTH)
].copy()

cams = cams.sort_values("timestamp").reset_index(drop=True)

print("CAMS usable records:", len(cams))

if len(cams) != EXPECTED_HOURS:
    raise RuntimeError(
        f"Expected {EXPECTED_HOURS} CAMS records, "
        f"found {len(cams)}."
    )

print("CAMS first timestamp:", cams["timestamp"].min())
print("CAMS last timestamp:", cams["timestamp"].max())

print(
    "CAMS timestamp duplicates:",
    cams["timestamp"].duplicated().sum()
)

if cams["timestamp"].duplicated().any():
    raise RuntimeError("Duplicate CAMS timestamps detected.")

expected_times = pd.date_range(
    start="2023-11-01 00:00:00",
    end="2023-11-30 23:00:00",
    freq="h",
    tz="UTC"
)

if not pd.DatetimeIndex(cams["timestamp"]).equals(expected_times):
    raise RuntimeError(
        "CAMS November timestamps are not continuous hourly records."
    )

print("CAMS hourly continuity: PASS")
print(
    "CAMS PM10 range:",
    round(cams["cams_pm10"].min(), 3),
    "to",
    round(cams["cams_pm10"].max(), 3),
    "Âµg/mÂ³"
)


# ============================================================
# 3. LOAD FULL-YEAR AURN CLL2 DATA
# ============================================================

print("\n========== LOADING AURN CLL2 PM10 ==========")

aurn_raw = pd.read_csv(
    AURN_FILE,
    skiprows=4
)

print("AURN raw rows:", len(aurn_raw))

# CLL2 columns:
# 0 = Date
# 1 = GMT hour-ending time
# 2 = PM10 concentration
# 3 = PM10 status

aurn = aurn_raw.iloc[:, [0, 1, 2, 3]].copy()

aurn.columns = [
    "date",
    "time",
    "aurn_pm10",
    "status"
]

date_text = aurn["date"].astype(str).str.strip()
time_text = aurn["time"].astype(str).str.strip()

# AURN uses hour-ending timestamps, including occasional 24:00.
is_24 = time_text.isin(["24:00", "24:00:00"])

normalized_time = time_text.mask(is_24, "00:00")

# Parse the complete date and time together.
hour_ending = pd.to_datetime(
    date_text + " " + normalized_time,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

# 24:00 belongs to midnight of the following date.
hour_ending.loc[is_24] += pd.Timedelta(days=1)

# Convert hour-ending to hour-start and explicitly localize to UTC.
aurn["timestamp"] = (
    hour_ending - pd.Timedelta(hours=1)
).dt.tz_localize("UTC")

aurn["aurn_pm10"] = pd.to_numeric(
    aurn["aurn_pm10"],
    errors="coerce"
)

aurn["status"] = (
    aurn["status"]
    .astype(str)
    .str.strip()
    .str.upper()
)

print(
    "AURN rows with valid timestamps:",
    aurn["timestamp"].notna().sum()
)

print(
    "AURN duplicate timestamps before filtering:",
    aurn["timestamp"].duplicated().sum()
)

# Retain only ratified, numeric, nonnegative observations.
aurn = aurn[
    (aurn["status"] == "R")
    & aurn["timestamp"].notna()
    & aurn["aurn_pm10"].notna()
    & (aurn["aurn_pm10"] >= 0)
].copy()

aurn = aurn[
    (aurn["timestamp"].dt.year == YEAR)
    & (aurn["timestamp"].dt.month == MONTH)
].copy()

aurn = aurn.sort_values("timestamp").reset_index(drop=True)

print("November ratified AURN PM10 records:", len(aurn))

print(
    "AURN duplicate timestamps after filtering:",
    aurn["timestamp"].duplicated().sum()
)

if aurn["timestamp"].duplicated().any():
    raise RuntimeError(
        "Duplicate ratified AURN timestamps detected."
    )


# ============================================================
# 4. EXACT-TIMESTAMP CAMS-AURN MATCHING
# ============================================================

print("\n========== MATCHING CAMS AND AURN ==========")

matched = pd.merge(
    cams,
    aurn[["timestamp", "aurn_pm10"]],
    on="timestamp",
    how="inner",
    validate="one_to_one"
)

matched = matched.sort_values(
    "timestamp"
).reset_index(drop=True)

matched["error_cams_minus_aurn"] = (
    matched["cams_pm10"] - matched["aurn_pm10"]
)

matched["absolute_error"] = (
    matched["error_cams_minus_aurn"].abs()
)

print("CAMS usable records:", len(cams))
print("AURN ratified records:", len(aurn))
print("Matched records:", len(matched))

coverage = (
    len(matched) / len(cams) * 100
    if len(cams) else 0
)

print("CAMS matching coverage:", round(coverage, 3), "%")

if len(matched) == 0:
    raise RuntimeError("No matching CAMS-AURN records found.")


# ============================================================
# 5. VALIDATION METRICS
# ============================================================

print("\n========== OVERALL VALIDATION METRICS ==========")

cams_values = matched["cams_pm10"].to_numpy()
aurn_values = matched["aurn_pm10"].to_numpy()

errors = cams_values - aurn_values

mae = np.mean(np.abs(errors))
rmse = np.sqrt(np.mean(errors ** 2))
bias = np.mean(errors)

if len(matched) > 1:
    correlation = np.corrcoef(
        cams_values,
        aurn_values
    )[0, 1]
else:
    correlation = np.nan

print("Matched observations:", len(matched))
print("Correlation:", round(correlation, 4))
print("MAE:", round(mae, 4), "Âµg/mÂ³")
print("RMSE:", round(rmse, 4), "Âµg/mÂ³")
print("Bias (CAMS - AURN):", round(bias, 4), "Âµg/mÂ³")


# ============================================================
# 6. ERROR BY HOUR OF DAY
# ============================================================

print("\n========== ERROR BY HOUR OF DAY ==========")

matched["hour"] = matched["timestamp"].dt.hour

hourly = (
    matched.groupby("hour")
    .agg(
        observations=("error_cams_minus_aurn", "count"),
        MAE=("absolute_error", "mean"),
        bias=("error_cams_minus_aurn", "mean")
    )
    .reset_index()
)

print(
    hourly.round(3).to_string(index=False)
)


# ============================================================
# 7. CONCENTRATION BANDS
# ============================================================

print("\n========== CONCENTRATION BANDS ==========")

bands = [
    (0, 10),
    (10, 20),
    (20, 30),
    (30, 50),
    (50, 75),
    (75, np.inf)
]

for lower, upper in bands:

    if np.isinf(upper):
        subset = matched[
            matched["aurn_pm10"] >= lower
        ]
        label = f"{lower}+"
    else:
        subset = matched[
            (matched["aurn_pm10"] >= lower)
            & (matched["aurn_pm10"] < upper)
        ]
        label = f"{lower}-{upper}"

    if len(subset) == 0:
        print(label, "Âµg/mÂ³: 0 observations")
        continue

    band_mae = subset["absolute_error"].mean()
    band_bias = subset["error_cams_minus_aurn"].mean()

    print(
        f"{label} Âµg/mÂ³:",
        f"n={len(subset)},",
        f"MAE={band_mae:.3f},",
        f"bias={band_bias:.3f}"
    )


# ============================================================
# 8. WORST 15 MATCHED HOURS
# ============================================================

print("\n========== WORST 15 MATCHED HOURS ==========")

worst = matched.nlargest(
    15,
    "absolute_error"
)

print(
    worst[
        [
            "timestamp",
            "cams_pm10",
            "aurn_pm10",
            "error_cams_minus_aurn",
            "absolute_error"
        ]
    ].round(3).to_string(index=False)
)


# ============================================================
# 9. DAILY METRICS
# ============================================================

print("\n========== DAILY METRICS ==========")

matched["date"] = matched["timestamp"].dt.date

daily = (
    matched.groupby("date")
    .agg(
        observations=("error_cams_minus_aurn", "count"),
        MAE=("absolute_error", "mean"),
        RMSE=(
            "error_cams_minus_aurn",
            lambda values: np.sqrt(np.mean(values ** 2))
        ),
        bias=("error_cams_minus_aurn", "mean")
    )
    .reset_index()
)

print(
    daily.round(3).to_string(index=False)
)


# ============================================================
# 10. SAVE MATCHED VALIDATION DATA
# ============================================================

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

matched.to_csv(
    OUTPUT_FILE,
    index=False
)

print("\n========== SAVED OUTPUT ==========")
print("Output:", OUTPUT_FILE)
print("Saved rows:", len(matched))
print("\nNOVEMBER PM10 VALIDATION COMPLETE")
