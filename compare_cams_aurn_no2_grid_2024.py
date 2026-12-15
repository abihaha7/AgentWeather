
# ============================================================
# FULL-YEAR CAMS vs AURN GRID-NEIGHBOURHOOD VALIDATION FOR NITROGEN DIOXIDE ()
# Year: 2024
#
# Purpose:
# Compare the original CAMS grid cell and its eight neighbours
# against ratified AURN NO2 observations across the full year.
#
# IMPORTANT:
# - No CSV files are created.
# - No missing observations are imputed.
# - CAMS timestamps remain unchanged.
# - Each monthly archive is processed separately.
# - Results are retained in memory and printed to the terminal.
# ============================================================


# ============================================================
# 1. WINDOWS COMPATIBILITY
# Run BEFORE importing h5py, NumPy or pandas.
# ============================================================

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


# ============================================================
# 2. IMPORTS
# ============================================================

import zipfile
import calendar

from pathlib import Path
from tempfile import TemporaryDirectory

import h5py
import numpy as np
import pandas as pd


# ============================================================
# 3. CONFIGURATION
# ============================================================

YEAR = 2024

cams_dir = Path("data/raw/cams_test")

aurn_file = Path(
    "data/raw/uk_air_historical/CLL2_2024_hourly_site.csv"
)

# Original selected cell and its eight neighbours.
lat_indices = [214, 215, 216]
lon_indices = [247, 248, 249]

original_lat_idx = 215
original_lon_idx = 248

monthly_comparisons = []


# ============================================================
# 4. METRIC CALCULATION
# ============================================================

def calculate_metrics(data, prediction_column):

    valid = data[
        ["aurn_no2", prediction_column]
    ].replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna()

    observed = valid["aurn_no2"].to_numpy()
    predicted = valid[prediction_column].to_numpy()

    n = len(valid)

    if n == 0:
        return {
            "matched_records": 0,
            "correlation": np.nan,
            "mae": np.nan,
            "rmse": np.nan,
            "bias": np.nan
        }

    errors = predicted - observed

    if (
        n >= 2
        and np.std(observed) > 0
        and np.std(predicted) > 0
    ):
        correlation = np.corrcoef(
            observed,
            predicted
        )[0, 1]
    else:
        correlation = np.nan

    return {
        "matched_records": n,
        "correlation": correlation,
        "mae": np.mean(np.abs(errors)),
        "rmse": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors)
    }


# ============================================================
# 5. LOAD AND PREPARE AURN DATA
# ============================================================

print("=" * 75, flush=True)
print("PREPARING AURN DATA", flush=True)
print("=" * 75, flush=True)

if not aurn_file.exists():
    raise FileNotFoundError(
        f"AURN file not found: {aurn_file}"
    )

aurn_raw = pd.read_csv(
    aurn_file,
    skiprows=4,
    header=None
)

aurn = aurn_raw.iloc[:, [0, 1, 8, 9]].copy()

aurn.columns = [
    "date",
    "time",
    "aurn_no2",
    "status"
]

date_text = aurn["date"].astype("string").str.strip()
time_text = aurn["time"].astype("string").str.strip()

is_24_hour = time_text.eq("24:00")

normalized_time = time_text.mask(
    is_24_hour,
    "00:00"
)

parsed_timestamps = pd.to_datetime(
    date_text + " " + normalized_time,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

parsed_timestamps += pd.to_timedelta(
    is_24_hour.fillna(False).astype(int),
    unit="D"
)

# AURN timestamps are hour-ending.
# Convert to the corresponding UTC hour-start timestamp.
parsed_timestamps -= pd.Timedelta(hours=1)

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

# Keep only ratified, non-negative observations.
# Do not impute missing AURN values.
aurn_valid = aurn[
    (aurn["status"] == "R")
    & aurn["aurn_no2"].notna()
    & (aurn["aurn_no2"] >= 0)
    & aurn["timestamp"].notna()
].copy()

aurn_valid = aurn_valid[
    aurn_valid["timestamp"].dt.year == YEAR
].copy()

if aurn_valid["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate AURN timestamps found."
    )

print(
    "Valid ratified AURN observations:",
    len(aurn_valid),
    flush=True
)


# ============================================================
# 6. PROCESS ALL 12 CAMS MONTHLY ARCHIVES
# ============================================================

print("\n" + "=" * 75, flush=True)
print("PROCESSING CAMS MONTHLY ARCHIVES", flush=True)
print("=" * 75, flush=True)

for month in range(1, 13):

    month_name = calendar.month_name[month]

    archive_path = (
        cams_dir
        / f"cams_no2_{YEAR}_{month:02d}_ranged.nc"
    )

    print(
        f"\nProcessing {month_name} {YEAR}...",
        flush=True
    )

    if not archive_path.exists():
        raise FileNotFoundError(
            f"Missing CAMS archive: {archive_path}"
        )

    expected_records = (
        calendar.monthrange(YEAR, month)[1] * 24
    )

    # --------------------------------------------------------
    # Open ZIP archive or plain NetCDF file.
    # --------------------------------------------------------

    with TemporaryDirectory() as temp_dir:

        if zipfile.is_zipfile(archive_path):

            with zipfile.ZipFile(archive_path) as archive:

                nc_files = [
                    name
                    for name in archive.namelist()
                    if name.lower().endswith(".nc")
                ]

                if len(nc_files) != 1:
                    raise ValueError(
                        f"Expected one NetCDF file in "
                        f"{archive_path.name}, found {len(nc_files)}"
                    )

                extracted_path = archive.extract(
                    nc_files[0],
                    temp_dir
                )

                nc_path = Path(extracted_path)

        else:
            nc_path = archive_path

        # ----------------------------------------------------
        # Read CAMS data.
        # ----------------------------------------------------

        with h5py.File(nc_path, "r") as dataset:

            # IMPORTANT:
            # CAMS coordinate variables are named lat and lon.
            time_ds = dataset["time"]
            lat_ds = dataset["lat"]
            lon_ds = dataset["lon"]
            no2_ds = dataset["no2"]

            if no2_ds.ndim != 3:
                raise ValueError(
                    f"Unexpected NO2 dimensions in "
                    f"{archive_path.name}: {no2_ds.shape}"
                )

            if no2_ds.shape[0] != expected_records:
                raise ValueError(
                    f"Unexpected number of hourly records in "
                    f"{archive_path.name}: {no2_ds.shape[0]} "
                    f"(expected {expected_records})"
                )

            lat_values = lat_ds[:]
            lon_values = lon_ds[:]

            if (
                max(lat_indices) >= len(lat_values)
                or max(lon_indices) >= len(lon_values)
            ):
                raise IndexError(
                    "Grid-cell index is outside the CAMS grid."
                )

            # ------------------------------------------------
            # Read and interpret CAMS timestamps.
            # ------------------------------------------------

            time_units = time_ds.attrs["units"]

            if isinstance(time_units, bytes):
                time_units = time_units.decode("utf-8")

            if "since" not in time_units:
                raise ValueError(
                    f"Unexpected CAMS time units: {time_units}"
                )

            base_time_text = time_units.split(
                "since",
                1
            )[1].strip()

            base_time = pd.Timestamp(
                base_time_text,
                tz="UTC"
            )

            timestamps = (
                base_time
                + pd.to_timedelta(
                    time_ds[:],
                    unit="h"
                )
            )

            timestamps = pd.DatetimeIndex(
                pd.to_datetime(
                    timestamps,
                    utc=True
                )
            )

            # Verify that timestamps belong to the expected month.
            if (
                len(timestamps) != expected_records
                or not (timestamps.month == month).all()
                or not (timestamps.year == YEAR).all()
            ):
                raise ValueError(
                    f"Unexpected timestamp range in "
                    f"{archive_path.name}"
                )

            # ------------------------------------------------
            # Extract the nine grid cells.
            # Only selected cells are read, not the full grid.
            # ------------------------------------------------

            month_data = pd.DataFrame({
                "timestamp": timestamps
            })

            for lat_idx in lat_indices:

                for lon_idx in lon_indices:

                    column = (
                        f"lat_{lat_idx}_lon_{lon_idx}"
                    )

                    values = np.asarray(
                        no2_ds[:, lat_idx, lon_idx],
                        dtype=float
                    )

                    # Respect declared missing-value markers.
                    for attribute in [
                        "_FillValue",
                        "missing_value"
                    ]:

                        if attribute in no2_ds.attrs:

                            marker = np.asarray(
                                no2_ds.attrs[attribute]
                            ).item()

                            values[
                                values == marker
                            ] = np.nan

                    values[
                        ~np.isfinite(values)
                    ] = np.nan

                    month_data[column] = values

                    month_data[
                        f"{column}_latitude"
                    ] = float(lat_values[lat_idx])

                    month_data[
                        f"{column}_longitude"
                    ] = float(lon_values[lon_idx])

            month_data["month"] = month

        # NetCDF is now closed and temporary extraction is removed.

    # --------------------------------------------------------
    # Match CAMS with AURN.
    # --------------------------------------------------------

    comparison = month_data.merge(
        aurn_valid[
            ["timestamp", "aurn_no2"]
        ],
        on="timestamp",
        how="inner",
        validate="one_to_one"
    )

    comparison = comparison.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    if comparison["timestamp"].duplicated().any():
        raise ValueError(
            f"Duplicate matched timestamps in {month_name}."
        )

    monthly_comparisons.append(comparison)

    print(
        f"CAMS hours: {len(month_data)} | "
        f"Matched AURN hours: {len(comparison)}",
        flush=True
    )


# ============================================================
# 7. COMBINE MONTHS IN MEMORY
# ============================================================

print("\n" + "=" * 75, flush=True)
print("COMBINING FULL-YEAR DIAGNOSTIC DATA IN MEMORY", flush=True)
print("=" * 75, flush=True)

full_year = pd.concat(
    monthly_comparisons,
    ignore_index=True
)

full_year = full_year.sort_values(
    "timestamp"
).reset_index(drop=True)

if full_year["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate timestamps found in full-year comparison."
    )

# Verify that annual matching reproduces the completed monthly validations.
expected_monthly_matches = {
    1: 742, 2: 663, 3: 741, 4: 719,
    5: 742, 6: 719, 7: 743, 8: 713,
    9: 718, 10: 741, 11: 275, 12: 704
}

actual_monthly_matches = (
    full_year.groupby("month").size().to_dict()
)

if actual_monthly_matches != expected_monthly_matches:
    raise ValueError(
        "Annual/monthly match-count audit failed. "
        f"Expected: {expected_monthly_matches}; "
        f"Actual: {actual_monthly_matches}"
    )

if len(full_year) != 8220:
    raise ValueError(
        f"Expected 8220 matched observations, got {len(full_year)}"
    )

print("MONTHLY MATCH-COUNT AUDIT: PASS", flush=True)
print("Total matched observations: 8220", flush=True)
print("November coverage limitation preserved: 275 matches", flush=True)

full_year["season"] = (
    full_year["timestamp"].dt.month.map({
        12: "DJF",
        1: "DJF",
        2: "DJF",
        3: "MAM",
        4: "MAM",
        5: "MAM",
        6: "JJA",
        7: "JJA",
        8: "JJA",
        9: "SON",
        10: "SON",
        11: "SON"
    })
)

print(
    "Total matched hourly timestamps:",
    len(full_year),
    flush=True
)


# ============================================================
# 8. ANNUAL RESULTS FOR ALL NINE CELLS
# ============================================================

print("\n" + "=" * 100, flush=True)
print("FULL-YEAR RESULTS: ALL NINE GRID CELLS", flush=True)
print("=" * 100, flush=True)

annual_rows = []

for lat_idx in lat_indices:

    for lon_idx in lon_indices:

        column = f"lat_{lat_idx}_lon_{lon_idx}"

        metrics = calculate_metrics(
            full_year,
            column
        )

        row = {
            "cell": f"{lat_idx},{lon_idx}",
            "latitude": full_year[
                f"{column}_latitude"
            ].iloc[0],
            "longitude": full_year[
                f"{column}_longitude"
            ].iloc[0],
            "original_cell": (
                lat_idx == original_lat_idx
                and lon_idx == original_lon_idx
            ),
            **metrics
        }

        annual_rows.append(row)

annual_summary = pd.DataFrame(annual_rows)

print(
    annual_summary.to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}"
    ),
    flush=True
)


# ============================================================
# 9. SEASONAL RESULTS FOR ALL NINE CELLS
# ============================================================

print("\n" + "=" * 100, flush=True)
print("SEASONAL RESULTS: ALL NINE GRID CELLS", flush=True)
print("=" * 100, flush=True)

seasonal_rows = []

for season in ["DJF", "MAM", "JJA", "SON"]:

    season_data = full_year[
        full_year["season"] == season
    ]

    for lat_idx in lat_indices:

        for lon_idx in lon_indices:

            column = f"lat_{lat_idx}_lon_{lon_idx}"

            metrics = calculate_metrics(
                season_data,
                column
            )

            seasonal_rows.append({
                "season": season,
                "cell": f"{lat_idx},{lon_idx}",
                **metrics
            })

seasonal_summary = pd.DataFrame(
    seasonal_rows
)

print(
    seasonal_summary.to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}"
    ),
    flush=True
)


# ============================================================
# 10. MONTHLY RESULTS FOR ALL NINE CELLS
# ============================================================

print("\n" + "=" * 100, flush=True)
print("MONTHLY RESULTS: ALL NINE GRID CELLS", flush=True)
print("=" * 100, flush=True)

monthly_rows = []

for month in range(1, 13):

    month_data = full_year[
        full_year["month"] == month
    ]

    for lat_idx in lat_indices:

        for lon_idx in lon_indices:

            column = f"lat_{lat_idx}_lon_{lon_idx}"

            metrics = calculate_metrics(
                month_data,
                column
            )

            monthly_rows.append({
                "month": calendar.month_abbr[month],
                "cell": f"{lat_idx},{lon_idx}",
                **metrics
            })

monthly_summary = pd.DataFrame(
    monthly_rows
)

print(
    monthly_summary.to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}"
    ),
    flush=True
)


# ============================================================
# 11. ORIGINAL CELL VS BEST ANNUAL CELL
# ============================================================

print("\n" + "=" * 100, flush=True)
print("ANNUAL RMSE RANKING", flush=True)
print("=" * 100, flush=True)

ranking = annual_summary.sort_values(
    "rmse",
    ascending=True
).reset_index(drop=True)

print(
    ranking[
        [
            "cell",
            "original_cell",
            "matched_records",
            "correlation",
            "mae",
            "rmse",
            "bias"
        ]
    ].to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}"
    ),
    flush=True
)

original_result = annual_summary[
    annual_summary["original_cell"]
].iloc[0]

best_result = ranking.iloc[0]

print(
    "\nOriginal cell:",
    original_result["cell"],
    flush=True
)

print(
    "Original cell RMSE:",
    f"{original_result['rmse']:.4f}",
    flush=True
)

print(
    "\nLowest-RMSE cell:",
    best_result["cell"],
    flush=True
)

print(
    "Lowest RMSE:",
    f"{best_result['rmse']:.4f}",
    flush=True
)


# ============================================================
# 12. COMPLETION
# ============================================================

print("\n" + "=" * 100, flush=True)
print("FULL-YEAR CAMS-AURN GRID DIAGNOSTIC COMPLETE", flush=True)
print("=" * 100, flush=True)

print(
    "No CSV files were created.",
    flush=True
)

print(
    "No missing AURN observations were imputed.",
    flush=True
)

print(
    "CAMS timestamps were not shifted.",
    flush=True
)

print(
    "All 12 monthly archives were processed.",
    flush=True
)
