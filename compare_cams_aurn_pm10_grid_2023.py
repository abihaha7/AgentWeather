
from pathlib import Path
import calendar
import tempfile
import zipfile

import numpy as np
import pandas as pd
import xarray as xr


# ============================================================
# CAMS vs AURN PM10: FULL-YEAR 2023 NINE-CELL GRID ANALYSIS
# ============================================================

YEAR = 2023

CAMS_DIR = Path("data/raw/cams_test")

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

VARIABLE = "pm10"

LAT_IDX = 215
LON_IDX = 248

LAT_OFFSETS = [-1, 0, 1]
LON_OFFSETS = [-1, 0, 1]

EXPECTED_HOURS = (
    8784 if calendar.isleap(YEAR) else 8760
)

SEASONS = {
    "DJF": [12, 1, 2],
    "MAM": [3, 4, 5],
    "JJA": [6, 7, 8],
    "SON": [9, 10, 11],
}


# ------------------------------------------------------------
# 1. GENERAL HELPERS
# ------------------------------------------------------------

def calculate_metrics(comparison, cam_column):

    valid = comparison[
        ["aurn_pm10", cam_column]
    ].replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna()

    if valid.empty:
        return {
            "matched_records": 0,
            "correlation": np.nan,
            "MAE": np.nan,
            "RMSE": np.nan,
            "bias": np.nan,
        }

    observed = valid["aurn_pm10"].to_numpy(
        dtype=float
    )

    predicted = valid[cam_column].to_numpy(
        dtype=float
    )

    errors = predicted - observed

    correlation = (
        np.corrcoef(observed, predicted)[0, 1]
        if len(valid) >= 2
        and np.std(observed) > 0
        and np.std(predicted) > 0
        else np.nan
    )

    return {
        "matched_records": len(valid),
        "correlation": correlation,
        "MAE": np.mean(np.abs(errors)),
        "RMSE": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors),
    }


def print_results(title, results):

    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)

    if not results:
        print("No results available.")
        return

    df = pd.DataFrame(results)

    numeric_columns = [
        "correlation",
        "MAE",
        "RMSE",
        "bias",
    ]

    for column in numeric_columns:
        if column in df.columns:
            df[column] = df[column].round(4)

    print(df.to_string(index=False))


def get_cell_name(lat_offset, lon_offset):

    row = LAT_IDX + lat_offset
    col = LON_IDX + lon_offset

    if lat_offset == 0 and lon_offset == 0:
        label = "ORIGINAL"
    else:
        label = (
            f"NEIGHBOUR "
            f"({lat_offset:+d},{lon_offset:+d})"
        )

    return label, row, col


# ------------------------------------------------------------
# 2. LOAD AND VALIDATE FULL-YEAR AURN PM10
# ------------------------------------------------------------

print("\n========== LOADING FULL-YEAR AURN PM10 ==========")

if not AURN_FILE.exists():
    raise FileNotFoundError(AURN_FILE)

aurn_raw = pd.read_csv(
    AURN_FILE,
    skiprows=4
)

aurn_df = aurn_raw.iloc[:, [0, 1, 2, 3]].copy()

aurn_df.columns = [
    "date",
    "time",
    "aurn_pm10",
    "status",
]

is_24_hour = (
    aurn_df["time"]
    .astype(str)
    .str.strip()
    .eq("24:00")
)

aurn_df["time"] = (
    aurn_df["time"]
    .astype(str)
    .str.strip()
    .replace("24:00", "00:00")
)

aurn_df["timestamp"] = pd.to_datetime(
    aurn_df["date"].astype(str).str.strip()
    + " "
    + aurn_df["time"],
    format="%d-%m-%Y %H:%M",
    errors="coerce",
)

aurn_df.loc[
    is_24_hour,
    "timestamp"
] += pd.Timedelta(days=1)

# AURN records represent GMT hour-ending observations.
# Convert them to UTC hour-start timestamps exactly once.

aurn_df["timestamp"] -= pd.Timedelta(hours=1)

aurn_df["timestamp"] = (
    aurn_df["timestamp"].dt.tz_localize("UTC")
)

aurn_df["aurn_pm10"] = pd.to_numeric(
    aurn_df["aurn_pm10"],
    errors="coerce",
)

print("Raw AURN records:", len(aurn_df))

print(
    "Parsed AURN timestamps:",
    aurn_df["timestamp"].notna().sum(),
)


# ------------------------------------------------------------
# 3. DUPLICATE AND CONFLICT AUDIT
# ------------------------------------------------------------

print("\n========== AURN DUPLICATE / CONFLICT AUDIT ==========")

aurn_timestamped = aurn_df[
    aurn_df["timestamp"].notna()
].copy()

duplicate_rows = aurn_timestamped[
    aurn_timestamped["timestamp"].duplicated(
        keep=False
    )
].sort_values("timestamp")

print(
    "Timestamped AURN rows:",
    len(aurn_timestamped),
)

print(
    "Duplicate rows:",
    len(duplicate_rows),
)

print(
    "Duplicate timestamps:",
    duplicate_rows["timestamp"].nunique(),
)

if not duplicate_rows.empty:

    print("\nDUPLICATE SOURCE ROW DETAILS:")

    print(
        duplicate_rows[
            [
                "date",
                "time",
                "timestamp",
                "aurn_pm10",
                "status",
            ]
        ].to_string(index=False)
    )

    conflict_summary = (
        duplicate_rows.groupby("timestamp")
        .agg(
            source_rows=("timestamp", "size"),
            distinct_values=(
                "aurn_pm10",
                lambda x: x.nunique(dropna=True),
            ),
            statuses=(
                "status",
                lambda x: " | ".join(
                    sorted(
                        x.dropna().astype(str).unique()
                    )
                ),
            ),
        )
        .reset_index()
    )

    print("\nDUPLICATE TIMESTAMP SUMMARY:")

    print(
        conflict_summary.to_string(index=False)
    )

    conflict_timestamps = conflict_summary[
        conflict_summary["distinct_values"] > 1
    ]

    if not conflict_timestamps.empty:

        print("\nCONFLICTING PM10 VALUES DETECTED:")

        print(
            conflict_timestamps.to_string(index=False)
        )

    raise ValueError(
        "Duplicate AURN timestamps require manual "
        "investigation. No records were averaged "
        "or discarded."
    )

print("PASS: No duplicate AURN timestamps.")


# ------------------------------------------------------------
# 4. RATIFIED AURN OBSERVATIONS
# ------------------------------------------------------------

aurn_valid = aurn_df[
    (aurn_df["status"] == "R")
    & aurn_df["aurn_pm10"].notna()
    & (aurn_df["aurn_pm10"] >= 0)
    & aurn_df["timestamp"].notna()
].copy()

aurn_valid = aurn_valid[
    ["timestamp", "aurn_pm10"]
].sort_values(
    "timestamp"
).reset_index(drop=True)

aurn_valid = aurn_valid[
    aurn_valid["timestamp"].dt.year == YEAR
].copy()

if aurn_valid["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate ratified AURN timestamps found."
    )

print(
    "\nFull-year ratified AURN PM10 records:",
    len(aurn_valid),
)

print(
    "Expected calendar hours:",
    EXPECTED_HOURS,
)

aurn_coverage = (
    len(aurn_valid) / EXPECTED_HOURS
) * 100

print(
    f"AURN ratified coverage: {aurn_coverage:.2f}%"
)


# ------------------------------------------------------------
# 5. NINE-CELL DEFINITIONS
# ------------------------------------------------------------

cells = {}

for lat_offset in LAT_OFFSETS:

    for lon_offset in LON_OFFSETS:

        label, row, col = get_cell_name(
            lat_offset,
            lon_offset,
        )

        cells[label] = {
            "lat_idx": row,
            "lon_idx": col,
            "lat_offset": lat_offset,
            "lon_offset": lon_offset,
        }

print("\n========== NINE-CELL GRID ==========")

for label, info in cells.items():

    print(
        f"{label}: "
        f"row={info['lat_idx']}, "
        f"col={info['lon_idx']}"
    )


# ------------------------------------------------------------
# 6. LOAD EACH MONTHLY CAMS PM10 ARCHIVE
# ------------------------------------------------------------

monthly_cams = []

print("\n========== PROCESSING CAMS PM10 MONTHLY ARCHIVES ==========")

for month in range(1, 13):

    month_text = f"{month:02d}"

    cams_file = (
        CAMS_DIR
        / f"cams_pm10_{YEAR}_{month_text}_ranged.nc"
    )

    print("\n" + "-" * 80)
    print(f"PROCESSING {YEAR}-{month_text}")
    print("-" * 80)

    if not cams_file.exists():
        raise FileNotFoundError(cams_file)

    expected_days = calendar.monthrange(
        YEAR,
        month,
    )[1]

    expected_month_hours = expected_days * 24

    with zipfile.ZipFile(cams_file, "r") as archive:

        bad_member = archive.testzip()

        if bad_member is not None:
            raise ValueError(
                f"ZIP integrity failure: {bad_member}"
            )

        nc_members = [
            name
            for name in archive.namelist()
            if name.lower().endswith(".nc")
        ]

        if len(nc_members) != 1:
            raise ValueError(
                f"Expected exactly one NetCDF member "
                f"in {cams_file}; found {nc_members}"
            )

        with tempfile.TemporaryDirectory() as temp_dir:

            archive.extract(
                nc_members[0],
                temp_dir,
            )

            nc_path = (
                Path(temp_dir) / nc_members[0]
            )

            with xr.open_dataset(
                nc_path,
                engine="h5netcdf",
            ) as ds:

                if VARIABLE not in ds.data_vars:
                    raise KeyError(
                        f"{VARIABLE} not found in {cams_file}"
                    )

                if not all(
                    coord in ds.coords
                    for coord in ["time", "lat", "lon"]
                ):
                    raise ValueError(
                        "Expected time, lat and lon coordinates."
                    )

                da = ds[VARIABLE]

                if set(da.dims) != {
                    "time",
                    "lat",
                    "lon",
                }:
                    raise ValueError(
                        f"Unexpected PM10 dimensions: {da.dims}"
                    )

                da = da.transpose(
                    "time",
                    "lat",
                    "lon",
                )

                if da.sizes["time"] != expected_month_hours:
                    raise ValueError(
                        f"{month_text}: expected "
                        f"{expected_month_hours} hours, "
                        f"found {da.sizes['time']}"
                    )

                if (
                    LAT_IDX + min(LAT_OFFSETS) < 0
                    or LAT_IDX + max(LAT_OFFSETS)
                    >= da.sizes["lat"]
                ):
                    raise IndexError(
                        "Latitude neighbourhood outside grid."
                    )

                if (
                    LON_IDX + min(LON_OFFSETS) < 0
                    or LON_IDX + max(LON_OFFSETS)
                    >= da.sizes["lon"]
                ):
                    raise IndexError(
                        "Longitude neighbourhood outside grid."
                    )

                cam_timestamps = pd.DatetimeIndex(
                    pd.to_datetime(
                        ds["time"].values,
                        utc=True,
                    )
                )

                expected_month_timestamps = pd.date_range(
                    start=(
                        f"{YEAR}-{month_text}-01 00:00:00"
                    ),
                    periods=expected_month_hours,
                    freq="h",
                    tz="UTC",
                )

                if not cam_timestamps.equals(
                    expected_month_timestamps
                ):
                    raise ValueError(
                        f"CAMS timestamp sequence failed "
                        f"for {YEAR}-{month_text}. "
                        "Check missing, duplicate, or "
                        "unexpected timestamps."
                    )

                lat_values = ds["lat"].values
                lon_values = ds["lon"].values

                grid = da.isel(
                    lat=slice(
                        LAT_IDX - 1,
                        LAT_IDX + 2,
                    ),
                    lon=slice(
                        LON_IDX - 1,
                        LON_IDX + 2,
                    ),
                ).values.astype(float)

                fill_values = []

                for source in [
                    da.attrs,
                    da.encoding,
                ]:
                    for key in [
                        "_FillValue",
                        "missing_value",
                    ]:
                        value = source.get(key)

                        if value is not None:
                            fill_values.append(value)

                for fill_value in fill_values:

                    try:
                        grid[
                            grid == float(fill_value)
                        ] = np.nan
                    except (TypeError, ValueError):
                        pass

                grid[~np.isfinite(grid)] = np.nan

                month_df = pd.DataFrame({
                    "timestamp": cam_timestamps,
                })

                for label, info in cells.items():

                    local_row = (
                        info["lat_offset"] + 1
                    )

                    local_col = (
                        info["lon_offset"] + 1
                    )

                    month_df[label] = grid[
                        :,
                        local_row,
                        local_col,
                    ]

                if month == 1:

                    print(
                        "Grid centre coordinates:",
                        f"lat={lat_values[LAT_IDX]:.4f},",
                        f"lon={lon_values[LON_IDX]:.4f}",
                    )

                    print(
                        "PM10 units:",
                        da.attrs.get("units", "not specified"),
                    )

                print(
                    "CAMS hourly records:",
                    len(month_df),
                )

                print(
                    "First timestamp:",
                    cam_timestamps[0],
                )

                print(
                    "Last timestamp:",
                    cam_timestamps[-1],
                )

                monthly_cams.append(month_df)


# ------------------------------------------------------------
# 7. COMBINE MONTHLY CAMS RECORDS
# ------------------------------------------------------------

print("\n========== COMBINING MONTHLY CAMS RECORDS ==========")

cams_full = pd.concat(
    monthly_cams,
    ignore_index=True,
)

cams_full = cams_full.sort_values(
    "timestamp"
).reset_index(drop=True)

if len(cams_full) != EXPECTED_HOURS:
    raise ValueError(
        f"Expected {EXPECTED_HOURS} annual CAMS records, "
        f"found {len(cams_full)}"
    )

if cams_full["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate CAMS timestamps found."
    )

expected_full_timestamps = pd.date_range(
    start=f"{YEAR}-01-01 00:00:00",
    periods=EXPECTED_HOURS,
    freq="h",
    tz="UTC",
)

actual_full_timestamps = pd.DatetimeIndex(
    cams_full["timestamp"]
)

if not actual_full_timestamps.equals(
    expected_full_timestamps
):
    mismatch_positions = np.flatnonzero(
        actual_full_timestamps != expected_full_timestamps
    )

    print(
        "Timestamp mismatch positions:",
        mismatch_positions[:10],
    )

    for position in mismatch_positions[:10]:

        print(
            position,
            "Actual:",
            actual_full_timestamps[position],
            "Expected:",
            expected_full_timestamps[position],
        )

    raise ValueError(
        "Full-year CAMS timestamps are not continuous."
    )

print(
    "Full-year CAMS records:",
    len(cams_full),
)

print("PASS: Complete continuous CAMS hourly sequence.")


# ------------------------------------------------------------
# 8. EXACT TIMESTAMP MATCHING WITH AURN
# ------------------------------------------------------------

print("\n========== MATCHING CAMS WITH AURN ==========")

comparison = cams_full.merge(
    aurn_valid,
    on="timestamp",
    how="inner",
    validate="one_to_one",
)

comparison = comparison.sort_values(
    "timestamp"
).reset_index(drop=True)

print(
    "Exact common timestamps:",
    len(comparison),
)

matched_coverage = (
    len(comparison) / EXPECTED_HOURS
) * 100

print(
    f"Original-cell timestamp coverage: "
    f"{matched_coverage:.2f}%"
)

print(
    "AURN ratified records:",
    len(aurn_valid),
)

print(
    "CAMS-AURN common records:",
    len(comparison),
)

print(
    "AURN records without CAMS match:",
    len(aurn_valid) - len(comparison),
)


# ------------------------------------------------------------
# 9. ANNUAL METRICS FOR ALL NINE CELLS
# ------------------------------------------------------------

annual_results = []

for label in cells:

    metrics = calculate_metrics(
        comparison,
        label,
    )

    annual_results.append({
        "cell": label,
        **metrics,
    })

print_results(
    "ANNUAL PM10 METRICS: ALL NINE GRID CELLS",
    annual_results,
)


# ------------------------------------------------------------
# 10. ANNUAL RMSE RANKING
# ------------------------------------------------------------

ranking = pd.DataFrame(
    annual_results
).sort_values(
    ["RMSE", "MAE"],
    na_position="last",
).reset_index(drop=True)

ranking.insert(
    0,
    "RMSE_rank",
    range(1, len(ranking) + 1),
)

print_results(
    "ANNUAL GRID-CELL RANKING BY RMSE",
    ranking.to_dict("records"),
)

original_result = ranking[
    ranking["cell"] == "ORIGINAL"
]

if not original_result.empty:

    original_rmse = original_result.iloc[0]["RMSE"]

    best_result = ranking.iloc[0]

    print("\n========== ORIGINAL VS BEST GRID CELL ==========")

    print(
        "Original cell RMSE:",
        original_rmse,
    )

    print(
        "Best cell:",
        best_result["cell"],
    )

    print(
        "Best cell RMSE:",
        best_result["RMSE"],
    )

    if (
        pd.notna(original_rmse)
        and original_rmse != 0
        and pd.notna(best_result["RMSE"])
    ):

        improvement = (
            (original_rmse - best_result["RMSE"])
            / original_rmse
        ) * 100

        print(
            f"RMSE reduction relative to original: "
            f"{improvement:.2f}%"
        )


# ------------------------------------------------------------
# 11. SEASONAL METRICS
# ------------------------------------------------------------

seasonal_results = []

for season, months in SEASONS.items():

    season_df = comparison[
        comparison["timestamp"].dt.month.isin(months)
    ]

    for label in cells:

        metrics = calculate_metrics(
            season_df,
            label,
        )

        seasonal_results.append({
            "season": season,
            "cell": label,
            **metrics,
        })

print_results(
    "SEASONAL PM10 METRICS: ALL NINE GRID CELLS",
    seasonal_results,
)

print(
    "\nNOTE: DJF here means January, February and December "
    "within calendar year 2023. It is not a complete "
    "December-to-February winter season."
)


# ------------------------------------------------------------
# 12. MONTHLY METRICS
# ------------------------------------------------------------

monthly_results = []

for month in range(1, 13):

    month_df = comparison[
        comparison["timestamp"].dt.month == month
    ]

    for label in cells:

        metrics = calculate_metrics(
            month_df,
            label,
        )

        monthly_results.append({
            "month": calendar.month_abbr[month],
            "cell": label,
            **metrics,
        })

print_results(
    "MONTHLY PM10 METRICS: ALL NINE GRID CELLS",
    monthly_results,
)


# ------------------------------------------------------------
# 13. FINAL VALIDATION SUMMARY
# ------------------------------------------------------------

print("\n" + "=" * 100)
print("FULL-YEAR PM10 GRID-NEIGHBOURHOOD ANALYSIS COMPLETE")
print("=" * 100)

print("Year:", YEAR)

print("Pollutant:", "PM10")

print("AURN reference:", "CLL2 Bloomsbury")

print(
    "CAMS original grid cell:",
    f"({LAT_IDX}, {LON_IDX})",
)

print("Grid cells compared:", len(cells))

print("CAMS annual records:", len(cams_full))

print("AURN ratified records:", len(aurn_valid))

print("Exact matched records:", len(comparison))

print(
    f"AURN ratified coverage: {aurn_coverage:.2f}%"
)

print(
    f"Matched timestamp coverage: {matched_coverage:.2f}%"
)

print("CAMS timestamp validation: PASS")

print("AURN duplicate audit: PASS")

print("AURN ratification filter: APPLIED")

print("Imputation: NONE")

print("Timestamp shifting: NONE beyond AURN hour-ending conversion")

print("CSV outputs: NONE")

print("\nFULL-YEAR PM10 ANALYSIS FINISHED.")
