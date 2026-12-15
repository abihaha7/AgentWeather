
# ============================================================
# AGENTWEATHER
# FULL-YEAR CAMS vs AURN GRID-NEIGHBOURHOOD VALIDATION
# POLLUTANT: PM2.5
# YEAR: 2023
#
# Compares the original CAMS grid cell and its eight
# neighbouring cells against ratified AURN PM2.5 observations.
#
# - All 12 monthly CAMS archives are processed separately.
# - AURN timestamps are converted from hour-ending to
#   hour-starting timestamps, then localized to UTC.
# - CAMS timestamps remain unchanged.
# - CAMS timestamps are checked for continuous hourly coverage.
# - Only ratified, non-negative AURN values are retained.
# - No missing observations are imputed.
# - No CSV files are created.
# - Results are printed to the terminal.
# ============================================================


# ============================================================
# 1. WINDOWS COMPATIBILITY
# Run before importing h5py, NumPy or pandas.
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

import calendar
import zipfile

from pathlib import Path
from tempfile import TemporaryDirectory

import h5py
import numpy as np
import pandas as pd
import xarray as xr


# ============================================================
# 3. CONFIGURATION
# ============================================================

YEAR = 2023

CAMS_DIR = Path("data/raw/cams_test")

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

LAT_INDICES = [214, 215, 216]
LON_INDICES = [247, 248, 249]

ORIGINAL_LAT_INDEX = 215
ORIGINAL_LON_INDEX = 248

AURN_DATE_COL = 0
AURN_TIME_COL = 1
AURN_PM25_COL = 17
AURN_STATUS_COL = 18

monthly_comparisons = []


# ============================================================
# 4. METRIC CALCULATION
# ============================================================

def calculate_metrics(data, prediction_column):

    valid = data[
        ["aurn_pm25", prediction_column]
    ].replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna()

    observed = valid["aurn_pm25"].to_numpy()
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

print("=" * 80, flush=True)
print("PREPARING FULL-YEAR AURN PM2.5 DATA", flush=True)
print("=" * 80, flush=True)

if not AURN_FILE.exists():
    raise FileNotFoundError(
        f"AURN file not found: {AURN_FILE}"
    )

aurn_raw = pd.read_csv(
    AURN_FILE,
    skiprows=4,
    low_memory=False
)

if aurn_raw.shape[1] <= AURN_STATUS_COL:
    raise ValueError(
        "AURN file does not contain expected PM2.5 columns."
    )

aurn = pd.DataFrame({
    "date": (
        aurn_raw.iloc[:, AURN_DATE_COL]
        .astype("string")
        .str.strip()
    ),
    "time": (
        aurn_raw.iloc[:, AURN_TIME_COL]
        .astype("string")
        .str.strip()
    ),
    "aurn_pm25": pd.to_numeric(
        aurn_raw.iloc[:, AURN_PM25_COL],
        errors="coerce"
    ),
    "status": (
        aurn_raw.iloc[:, AURN_STATUS_COL]
        .astype("string")
        .str.strip()
    )
})

is_24_hour = aurn["time"].eq("24:00")

normalized_time = aurn["time"].mask(
    is_24_hour,
    "00:00"
)

parsed_timestamps = pd.to_datetime(
    aurn["date"] + " " + normalized_time,
    format="%d-%m-%Y %H:%M",
    errors="coerce"
)

parsed_timestamps += pd.to_timedelta(
    is_24_hour.fillna(False).astype(int),
    unit="D"
)

# AURN timestamps are hour-ending.
# Convert to the corresponding hour-start timestamp.
parsed_timestamps -= pd.Timedelta(hours=1)

aurn["timestamp"] = parsed_timestamps.dt.tz_localize(
    "UTC"
)

# Preserve complete parsed data for coverage diagnostics.
aurn_all = aurn.copy()

# Keep only ratified, non-negative observations.
aurn_valid = aurn[
    (aurn["status"] == "R")
    & aurn["aurn_pm25"].notna()
    & (aurn["aurn_pm25"] >= 0)
    & aurn["timestamp"].notna()
].copy()

aurn_valid = aurn_valid[
    aurn_valid["timestamp"].dt.year == YEAR
].copy()

aurn_valid = aurn_valid.sort_values(
    "timestamp"
).reset_index(drop=True)

if aurn_valid.empty:
    raise RuntimeError(
        "No valid ratified AURN PM2.5 observations found."
    )

if aurn_valid["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate ratified AURN timestamps found."
    )

print("Raw AURN rows:", len(aurn_raw), flush=True)

print(
    "Parsed AURN timestamps:",
    aurn["timestamp"].notna().sum(),
    flush=True
)

print(
    "Ratified full-year AURN PM2.5 observations:",
    len(aurn_valid),
    flush=True
)

print(
    "AURN timestamp range:",
    aurn_valid["timestamp"].min(),
    "to",
    aurn_valid["timestamp"].max(),
    flush=True
)


# ============================================================
# 6. PROCESS ALL 12 CAMS MONTHLY ARCHIVES
# ============================================================

print("\n" + "=" * 80, flush=True)
print("PROCESSING CAMS MONTHLY PM2.5 ARCHIVES", flush=True)
print("=" * 80, flush=True)

for month in range(1, 13):

    month_name = calendar.month_name[month]

    archive_path = (
        CAMS_DIR
        / f"cams_pm25_{YEAR}_{month:02d}_ranged.nc"
    )

    expected_records = (
        calendar.monthrange(YEAR, month)[1] * 24
    )

    print(
        f"\nProcessing {month_name} {YEAR}...",
        flush=True
    )

    if not archive_path.exists():
        raise FileNotFoundError(
            f"Missing CAMS archive: {archive_path}"
        )

    # --------------------------------------------------------
    # Open ZIP archive and extract its single NetCDF member.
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
                        f"{archive_path.name}, "
                        f"found {len(nc_files)}"
                    )

                member_name = nc_files[0]

                archive.extract(
                    member_name,
                    temp_dir
                )

                nc_path = Path(temp_dir) / member_name

        else:
            nc_path = archive_path

        # ----------------------------------------------------
        # Read CAMS PM2.5 using xarray.
        # ----------------------------------------------------

        with xr.open_dataset(
            nc_path,
            engine="h5netcdf"
        ) as dataset:

            if "pm2p5" not in dataset.data_vars:
                raise KeyError(
                    f"pm2p5 not found in {archive_path.name}. "
                    f"Variables: {list(dataset.data_vars)}"
                )

            def find_coordinate(candidates):

                for name in candidates:
                    if name in dataset.coords:
                        return name

                raise KeyError(
                    f"Could not find coordinate from {candidates}. "
                    f"Available coordinates: {list(dataset.coords)}"
                )

            lat_name = find_coordinate(
                ["latitude", "lat"]
            )

            lon_name = find_coordinate(
                ["longitude", "lon"]
            )

            time_name = find_coordinate(
                ["time", "valid_time"]
            )

            da = dataset["pm2p5"]

            if da.ndim != 3:
                raise ValueError(
                    f"Unexpected PM2.5 dimensions in "
                    f"{archive_path.name}: {da.shape}"
                )

            time_dim = dataset[time_name].dims[0]
            lat_dim = dataset[lat_name].dims[0]
            lon_dim = dataset[lon_name].dims[0]

            if time_dim not in da.dims:
                raise ValueError(
                    "PM2.5 variable does not use the time coordinate."
                )

            if lat_dim not in da.dims or lon_dim not in da.dims:
                raise ValueError(
                    "PM2.5 variable does not use the expected "
                    "latitude and longitude dimensions."
                )

            if dataset.sizes[time_dim] != expected_records:
                raise ValueError(
                    f"Unexpected hourly record count in "
                    f"{archive_path.name}: "
                    f"{dataset.sizes[time_dim]} "
                    f"(expected {expected_records})"
                )

            if (
                max(LAT_INDICES) >= dataset.sizes[lat_dim]
                or max(LON_INDICES) >= dataset.sizes[lon_dim]
            ):
                raise IndexError(
                    "A selected grid-cell index is outside the CAMS grid."
                )

            # ------------------------------------------------
            # Read and verify CAMS timestamps.
            # ------------------------------------------------

            timestamps = pd.DatetimeIndex(
                pd.to_datetime(
                    dataset[time_name].values,
                    utc=True
                )
            )

            expected_start = pd.Timestamp(
                year=YEAR,
                month=month,
                day=1,
                tz="UTC"
            )

            expected_end = (
                expected_start
                + pd.DateOffset(months=1)
                - pd.Timedelta(hours=1)
            )

            expected_timestamps = pd.date_range(
                start=expected_start,
                periods=expected_records,
                freq="h"
            )

            if len(timestamps) != expected_records:
                raise ValueError(
                    f"Unexpected timestamp count in "
                    f"{archive_path.name}"
                )

            if not (timestamps.year == YEAR).all():
                raise ValueError(
                    f"Unexpected year in CAMS timestamps: "
                    f"{archive_path.name}"
                )

            if not (timestamps.month == month).all():
                raise ValueError(
                    f"Unexpected month in CAMS timestamps: "
                    f"{archive_path.name}"
                )

            if timestamps.has_duplicates:
                raise ValueError(
                    f"Duplicate CAMS timestamps in {archive_path.name}"
                )

            if not timestamps.is_monotonic_increasing:
                raise ValueError(
                    f"CAMS timestamps are not in chronological order: "
                    f"{archive_path.name}"
                )

            if not timestamps.equals(expected_timestamps):
                raise ValueError(
                    f"CAMS timestamps are not a continuous hourly "
                    f"sequence from {expected_start} to {expected_end}: "
                    f"{archive_path.name}"
                )

            # ------------------------------------------------
            # Extract only the nine selected grid cells.
            # ------------------------------------------------

            month_data = pd.DataFrame({
                "timestamp": timestamps
            })

            for lat_idx in LAT_INDICES:

                for lon_idx in LON_INDICES:

                    column = (
                        f"lat_{lat_idx}_lon_{lon_idx}"
                    )

                    cell = da.isel({
                        lat_dim: lat_idx,
                        lon_dim: lon_idx
                    })

                    # Ensure values follow timestamp order.
                    values = np.asarray(
                        cell.transpose(time_dim).values,
                        dtype=float
                    )

                    # ------------------------------------------------
                    # Respect declared missing-value markers.
                    #
                    # Xarray may store these in attrs or encoding.
                    # Automatically decoded fill values may already
                    # have become NaN.
                    # ------------------------------------------------

                    for metadata in [da.attrs, da.encoding]:

                        for attribute in [
                            "_FillValue",
                            "missing_value"
                        ]:

                            if attribute in metadata:

                                marker = float(
                                    np.asarray(
                                        metadata[attribute]
                                    ).item()
                                )

                                if np.isfinite(marker):

                                    values[
                                        values == marker
                                    ] = np.nan

                    # Convert all non-finite values to NaN.
                    values[
                        ~np.isfinite(values)
                    ] = np.nan

                    month_data[column] = values

                    month_data[
                        f"{column}_latitude"
                    ] = float(
                        dataset[lat_name].isel(
                            {lat_dim: lat_idx}
                        ).values
                    )

                    month_data[
                        f"{column}_longitude"
                    ] = float(
                        dataset[lon_name].isel(
                            {lon_dim: lon_idx}
                        ).values
                    )

            month_data["month"] = month

        # NetCDF and temporary extraction are now closed.

    # --------------------------------------------------------
    # Match all nine CAMS cells with AURN.
    # --------------------------------------------------------

    aurn_month = aurn_valid[
        aurn_valid["timestamp"].dt.month == month
    ][
        ["timestamp", "aurn_pm25"]
    ].copy()

    comparison = month_data.merge(
        aurn_month,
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
        f"Ratified AURN hours: {len(aurn_month)} | "
        f"Matched hours: {len(comparison)}",
        flush=True
    )


# ============================================================
# 7. COMBINE MONTHS IN MEMORY
# ============================================================

print("\n" + "=" * 80, flush=True)
print("COMBINING FULL-YEAR DATA IN MEMORY", flush=True)
print("=" * 80, flush=True)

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

# Calculate calendar-year hours correctly,
# including leap years.
expected_hours = (
    366 if calendar.isleap(YEAR) else 365
) * 24

coverage = (
    len(full_year) / expected_hours
) * 100

print(
    "Ratified AURN coverage of calendar-year hours:",
    f"{coverage:.2f}%",
    flush=True
)

print(
    "Seasonal note: DJF represents January, February and December "
    "within this calendar-year dataset, not a complete winter season.",
    flush=True
)


# ============================================================
# 8. ANNUAL RESULTS FOR ALL NINE CELLS
# ============================================================

print("\n" + "=" * 105, flush=True)
print("FULL-YEAR RESULTS: ALL NINE GRID CELLS", flush=True)
print("=" * 105, flush=True)

annual_rows = []

for lat_idx in LAT_INDICES:

    for lon_idx in LON_INDICES:

        column = f"lat_{lat_idx}_lon_{lon_idx}"

        metrics = calculate_metrics(
            full_year,
            column
        )

        annual_rows.append({
            "cell": f"{lat_idx},{lon_idx}",
            "latitude": full_year[
                f"{column}_latitude"
            ].iloc[0],
            "longitude": full_year[
                f"{column}_longitude"
            ].iloc[0],
            "original_cell": (
                lat_idx == ORIGINAL_LAT_INDEX
                and lon_idx == ORIGINAL_LON_INDEX
            ),
            **metrics
        })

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

print("\n" + "=" * 105, flush=True)
print("SEASONAL RESULTS: ALL NINE GRID CELLS", flush=True)
print("=" * 105, flush=True)

seasonal_rows = []

for season in ["DJF", "MAM", "JJA", "SON"]:

    season_data = full_year[
        full_year["season"] == season
    ]

    for lat_idx in LAT_INDICES:

        for lon_idx in LON_INDICES:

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

print("\n" + "=" * 105, flush=True)
print("MONTHLY RESULTS: ALL NINE GRID CELLS", flush=True)
print("=" * 105, flush=True)

monthly_rows = []

for month in range(1, 13):

    month_data = full_year[
        full_year["month"] == month
    ]

    for lat_idx in LAT_INDICES:

        for lon_idx in LON_INDICES:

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

print("\n" + "=" * 105, flush=True)
print("ANNUAL RMSE RANKING", flush=True)
print("=" * 105, flush=True)

ranking = annual_summary.sort_values(
    "rmse",
    ascending=True,
    na_position="last"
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

if not ranking.empty and pd.notna(ranking.iloc[0]["rmse"]):

    best_result = ranking.iloc[0]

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

else:
    print(
        "\nNo grid cell had sufficient matched data for RMSE ranking.",
        flush=True
    )


# ============================================================
# 12. COMPLETION
# ============================================================

print("\n" + "=" * 105, flush=True)
print("FULL-YEAR CAMS-AURN PM2.5 GRID DIAGNOSTIC COMPLETE", flush=True)
print("=" * 105, flush=True)

print("All 12 monthly archives were processed.", flush=True)
print("Nine CAMS grid cells were evaluated.", flush=True)
print("Annual, seasonal and monthly metrics were calculated.", flush=True)
print("CAMS hourly timestamp continuity was verified.", flush=True)
print("No missing AURN observations were imputed.", flush=True)
print("CAMS timestamps were not shifted.", flush=True)
print("No CSV files were created.", flush=True)
print("Original CAMS and AURN files remain unchanged.", flush=True)
