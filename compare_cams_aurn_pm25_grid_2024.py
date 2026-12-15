# ============================================================
# AGENTWEATHER
# FULL-YEAR CAMS vs AURN GRID-NEIGHBOURHOOD VALIDATION
# POLLUTANT: PM2.5
# YEAR: 2024
#
# - All 12 CAMS monthly archives processed separately.
# - AURN hour-ending timestamps converted to hour-start.
# - AURN timestamps localized to UTC.
# - CAMS timestamps remain unchanged.
# - Only ratified, non-negative AURN observations retained.
# - Exact timestamp matching only.
# - No imputation.
# - Original CAMS cell (215,248) remains the official reference.
# - Eight neighbouring cells are sensitivity diagnostics.
# - Annual, seasonal and monthly metrics calculated.
# - Monthly coverage and unmatched-hour audits saved.
# - Temporary NetCDF extraction removed after each month.
# ============================================================


# ============================================================
# 1. WINDOWS COMPATIBILITY
# Must run before importing h5py, NumPy, pandas or xarray.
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

YEAR = 2024

CAMS_DIR = Path("data/raw/cams_test")

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2024_hourly_site.csv"
)

# January has no "_ranged" suffix.
# February through December use "_ranged".

CAMS_ARCHIVES = {
    month: (
        CAMS_DIR / (
            f"cams_pm25_{YEAR}_{month:02d}.nc"
            if month == 1
            else f"cams_pm25_{YEAR}_{month:02d}_ranged.nc"
        )
    )
    for month in range(1, 13)
}

# 3 x 3 CAMS grid neighbourhood.

LAT_INDICES = [214, 215, 216]
LON_INDICES = [247, 248, 249]

# Official original CAMS reference cell.

ORIGINAL_LAT_INDEX = 215
ORIGINAL_LON_INDEX = 248

# AURN CSV zero-based column positions.

AURN_DATE_COL = 0
AURN_TIME_COL = 1
AURN_PM25_COL = 17
AURN_STATUS_COL = 18

PROCESSED_DIR = Path("data/processed")
REPORT_DIR = Path("reports")

PROCESSED_DIR.mkdir(
    parents=True,
    exist_ok=True
)

REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

monthly_comparisons = []
monthly_audit_rows = []

unmatched_cams_frames = []
unmatched_aurn_frames = []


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

    observed = valid["aurn_pm25"].to_numpy(dtype=float)

    predicted = valid[
        prediction_column
    ].to_numpy(dtype=float)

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

        correlation = float(
            np.corrcoef(
                observed,
                predicted
            )[0, 1]
        )

    else:
        correlation = np.nan

    return {
        "matched_records": n,
        "correlation": correlation,
        "mae": float(
            np.mean(np.abs(errors))
        ),
        "rmse": float(
            np.sqrt(np.mean(errors ** 2))
        ),
        "bias": float(
            np.mean(errors)
        )
    }


# ============================================================
# 5. EXPECTED MONTHLY CAMS TIMESTAMPS
# ============================================================

def expected_month_timestamps(year, month):

    hours = (
        calendar.monthrange(year, month)[1] * 24
    )

    start = pd.Timestamp(
        year=year,
        month=month,
        day=1,
        tz="UTC"
    )

    return pd.date_range(
        start=start,
        periods=hours,
        freq="h"
    )


# ============================================================
# 6. SAVE CSV HELPER
# ============================================================

def save_csv(data, output_path):

    data.to_csv(
        output_path,
        index=False
    )

    print(
        "Saved:",
        output_path,
        flush=True
    )


# ============================================================
# 7. CHECK REQUIRED INPUT FILES
# ============================================================

print("=" * 88, flush=True)

print(
    "2024 CAMS-AURN PM2.5 FULL-YEAR VALIDATION",
    flush=True
)

print("=" * 88, flush=True)

if not AURN_FILE.exists():

    raise FileNotFoundError(
        f"AURN source not found: {AURN_FILE}"
    )

for month, archive_path in CAMS_ARCHIVES.items():

    if not archive_path.exists():

        raise FileNotFoundError(
            f"Missing CAMS archive for "
            f"{calendar.month_name[month]}: "
            f"{archive_path}"
        )

print(
    "AURN source and all 12 CAMS archives are present.",
    flush=True
)


# ============================================================
# 8. LOAD AND PREPARE AURN DATA
# ============================================================

print(
    "\n========== PREPARING 2024 AURN PM2.5 ==========",
    flush=True
)

aurn_raw = pd.read_csv(
    AURN_FILE,
    skiprows=4,
    low_memory=False
)

if aurn_raw.shape[1] <= AURN_STATUS_COL:

    raise ValueError(
        "AURN source does not contain expected "
        "PM2.5 value and status columns."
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


# ============================================================
# 9. PARSE AURN TIMESTAMPS
# ============================================================

# AURN timestamps represent GMT hour-ending observations.
#
# 24:00 means midnight on the following date.
#
# Convert 24:00 to 00:00 on the next date,
# then subtract exactly one hour.
#
# CAMS timestamps will NOT be shifted.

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

parsed_timestamps -= pd.Timedelta(
    hours=1
)

aurn["timestamp"] = (
    parsed_timestamps.dt.tz_localize("UTC")
)


# ============================================================
# 10. PRESERVE ALL PARSED AURN RECORDS
# ============================================================

# Retain all parsed 2024 AURN records for unmatched-hour
# diagnostics, including observations that are not ratified.

aurn_all = aurn[
    aurn["timestamp"].notna()
    & (aurn["timestamp"].dt.year == YEAR)
].copy()


# ============================================================
# 11. FILTER RATIFIED AURN OBSERVATIONS
# ============================================================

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
        "No ratified, non-negative 2024 AURN "
        "PM2.5 observations remain."
    )


# ============================================================
# 12. CHECK DUPLICATE RATIFIED AURN TIMESTAMPS
# ============================================================

duplicate_valid = aurn_valid[
    aurn_valid["timestamp"].duplicated(
        keep=False
    )
].sort_values("timestamp")

if not duplicate_valid.empty:

    duplicate_path = (
        PROCESSED_DIR
        / "pm25_2024_aurn_duplicate_ratified_timestamps.csv"
    )

    save_csv(
        duplicate_valid,
        duplicate_path
    )

    raise ValueError(
        "Duplicate ratified AURN timestamps found. "
        "Review the saved duplicate audit before proceeding."
    )


# ============================================================
# 13. AURN PREPARATION SUMMARY
# ============================================================

print(
    "Raw AURN rows:",
    len(aurn_raw),
    flush=True
)

print(
    "Parsed AURN timestamps:",
    aurn["timestamp"].notna().sum(),
    flush=True
)

print(
    "Parsed 2024 AURN source rows:",
    len(aurn_all),
    flush=True
)

print(
    "Ratified non-negative AURN PM2.5 rows:",
    len(aurn_valid),
    flush=True
)

print(
    "AURN status counts:",
    aurn["status"].value_counts(
        dropna=False
    ).to_dict(),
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
# 14. PROCESS ALL 12 CAMS MONTHLY ARCHIVES
# ============================================================

print("\n" + "=" * 88, flush=True)

print(
    "PROCESSING CAMS MONTHLY PM2.5 ARCHIVES",
    flush=True
)

print("=" * 88, flush=True)


for month in range(1, 13):

    month_name = calendar.month_name[month]

    archive_path = CAMS_ARCHIVES[month]

    expected_timestamps = expected_month_timestamps(
        YEAR,
        month
    )

    expected_records = len(
        expected_timestamps
    )

    print(
        f"\n========== {month_name} {YEAR} ==========",
        flush=True
    )

    print(
        "Archive:",
        archive_path.name,
        flush=True
    )

    # --------------------------------------------------------
    # 14A. EXTRACT ONE MONTH INTO TEMPORARY DIRECTORY
    # --------------------------------------------------------

    with TemporaryDirectory(
        prefix=f"pm25_{YEAR}_{month:02d}_"
    ) as temp_dir:

        if zipfile.is_zipfile(archive_path):

            with zipfile.ZipFile(archive_path) as archive:

                nc_members = [
                    name
                    for name in archive.namelist()
                    if name.lower().endswith(".nc")
                ]

                if len(nc_members) != 1:

                    raise ValueError(
                        f"Expected exactly one NetCDF file in "
                        f"{archive_path.name}; "
                        f"found {len(nc_members)}"
                    )

                member_name = nc_members[0]

                archive.extract(
                    member_name,
                    temp_dir
                )

                nc_path = (
                    Path(temp_dir) / member_name
                )

        else:

            nc_path = archive_path

        # ----------------------------------------------------
        # 14B. OPEN CAMS NETCDF
        # ----------------------------------------------------

        with xr.open_dataset(
            nc_path,
            engine="h5netcdf"
        ) as dataset:

            if "pm2p5" not in dataset.data_vars:

                raise KeyError(
                    f"pm2p5 not found in "
                    f"{archive_path.name}. "
                    f"Variables: {list(dataset.data_vars)}"
                )

            # ------------------------------------------------
            # Identify coordinate names.
            # ------------------------------------------------

            def find_coordinate(candidates):

                for name in candidates:

                    if name in dataset.coords:
                        return name

                raise KeyError(
                    f"Could not find coordinate from "
                    f"{candidates}. "
                    f"Available coordinates: "
                    f"{list(dataset.coords)}"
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
                    f"{archive_path.name}: "
                    f"{da.dims} / {da.shape}"
                )

            time_dim = dataset[time_name].dims[0]
            lat_dim = dataset[lat_name].dims[0]
            lon_dim = dataset[lon_name].dims[0]

            if not all(
                dim in da.dims
                for dim in [
                    time_dim,
                    lat_dim,
                    lon_dim
                ]
            ):

                raise ValueError(
                    "PM2.5 variable does not use the "
                    "expected time, latitude and longitude "
                    "dimensions."
                )

            # ------------------------------------------------
            # Verify monthly record count.
            # ------------------------------------------------

            if dataset.sizes[time_dim] != expected_records:

                raise ValueError(
                    f"Unexpected hourly record count in "
                    f"{archive_path.name}: "
                    f"{dataset.sizes[time_dim]} "
                    f"(expected {expected_records})"
                )

            if max(LAT_INDICES) >= dataset.sizes[lat_dim]:

                raise IndexError(
                    "Selected latitude grid index is outside "
                    "the CAMS grid."
                )

            if max(LON_INDICES) >= dataset.sizes[lon_dim]:

                raise IndexError(
                    "Selected longitude grid index is outside "
                    "the CAMS grid."
                )

            # ------------------------------------------------
            # 14C. VERIFY CAMS TIMESTAMPS
            # ------------------------------------------------

            timestamps = pd.DatetimeIndex(
                pd.to_datetime(
                    dataset[time_name].values,
                    utc=True
                )
            )

            if timestamps.has_duplicates:

                raise ValueError(
                    f"Duplicate CAMS timestamps in "
                    f"{archive_path.name}"
                )

            if not timestamps.is_monotonic_increasing:

                raise ValueError(
                    f"CAMS timestamps are not chronological "
                    f"in {archive_path.name}"
                )

            if not timestamps.equals(
                expected_timestamps
            ):

                raise ValueError(
                    f"CAMS timestamps are not the exact "
                    f"continuous hourly sequence for "
                    f"{month_name} {YEAR}."
                )

            # ------------------------------------------------
            # 14D. EXTRACT NINE GRID CELLS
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

                    values = np.asarray(
                        cell.transpose(time_dim).values,
                        dtype=float
                    )

                    # Respect declared missing-value markers.

                    for metadata in [
                        da.attrs,
                        da.encoding
                    ]:

                        for attribute in [
                            "_FillValue",
                            "missing_value"
                        ]:

                            if attribute in metadata:

                                marker_array = np.asarray(
                                    metadata[attribute]
                                )

                                if marker_array.size == 1:

                                    marker = float(
                                        marker_array.item()
                                    )

                                    if np.isfinite(marker):

                                        values[
                                            values == marker
                                        ] = np.nan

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

    # Temporary extraction and NetCDF are now closed
    # and removed before moving to the next month.


    # ========================================================
    # 15. MONTHLY AURN DATA AND EXACT MATCHING
    # ========================================================

    aurn_month_all = aurn_all[
        aurn_all["timestamp"].dt.month == month
    ].copy()

    aurn_month_valid = aurn_valid[
        aurn_valid["timestamp"].dt.month == month
    ][
        ["timestamp", "aurn_pm25"]
    ].copy()

    if aurn_month_valid[
        "timestamp"
    ].duplicated().any():

        raise ValueError(
            f"Duplicate ratified AURN timestamps in "
            f"{month_name}."
        )

    # --------------------------------------------------------
    # 15A. CAMS HOURS WITHOUT RATIFIED AURN MATCH
    # --------------------------------------------------------

    cams_only = month_data[
        ~month_data["timestamp"].isin(
            aurn_month_valid["timestamp"]
        )
    ][
        ["timestamp", "month"]
    ].copy()

    cams_only["reason"] = np.where(

        cams_only["timestamp"].isin(
            aurn_month_all["timestamp"]
        ),

        (
            "AURN raw record exists, but it is not "
            "a ratified usable observation"
        ),

        "No AURN source record at this exact timestamp"
    )

    if not cams_only.empty:

        unmatched_cams_frames.append(
            cams_only
        )

    # --------------------------------------------------------
    # 15B. AURN HOURS WITHOUT CAMS TIMESTAMP
    # --------------------------------------------------------

    aurn_only = aurn_month_valid[
        ~aurn_month_valid["timestamp"].isin(
            month_data["timestamp"]
        )
    ].copy()

    if not aurn_only.empty:

        aurn_only["month"] = month

        unmatched_aurn_frames.append(
            aurn_only
        )

    # --------------------------------------------------------
    # 15C. EXACT TIMESTAMP MERGE
    # --------------------------------------------------------

    comparison = month_data.merge(
        aurn_month_valid,
        on="timestamp",
        how="inner",
        validate="one_to_one"
    )

    comparison = comparison.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    if comparison[
        "timestamp"
    ].duplicated().any():

        raise ValueError(
            f"Duplicate matched timestamps in {month_name}."
        )

    monthly_comparisons.append(
        comparison
    )

    # --------------------------------------------------------
    # 15D. MONTHLY COVERAGE AUDIT
    # --------------------------------------------------------

    raw_unusable = aurn_month_all[
        ~(
            (aurn_month_all["status"] == "R")
            & aurn_month_all["aurn_pm25"].notna()
            & (aurn_month_all["aurn_pm25"] >= 0)
        )
    ]

    if cams_only.empty:

        raw_record_unusable_count = 0
        no_exact_aurn_count = 0

    else:

        raw_record_unusable_count = int(
            cams_only["reason"].str.startswith(
                "AURN raw"
            ).sum()
        )

        no_exact_aurn_count = int(
            cams_only["reason"].str.startswith(
                "No AURN"
            ).sum()
        )

    monthly_audit_rows.append({

        "year": YEAR,

        "month": month,

        "month_name": month_name,

        "expected_cams_hours": expected_records,

        "cams_hours": len(month_data),

        "cams_missing_values_original_cell": int(
            month_data[
                "lat_215_lon_248"
            ].isna().sum()
        ),

        "aurn_parsed_source_rows": len(
            aurn_month_all
        ),

        "aurn_ratified_valid_hours": len(
            aurn_month_valid
        ),

        "aurn_unusable_source_rows": len(
            raw_unusable
        ),

        "matched_hours": len(
            comparison
        ),

        "cams_hours_without_ratified_aurn_match": len(
            cams_only
        ),

        "cams_hours_with_raw_aurn_record_but_unusable": (
            raw_record_unusable_count
        ),

        "cams_hours_with_no_exact_aurn_record": (
            no_exact_aurn_count
        ),

        "ratified_aurn_hours_without_cams_timestamp": len(
            aurn_only
        ),

        "matched_coverage_of_calendar_hours_pct": (
            len(comparison)
            / expected_records
            * 100
        )
    })

    # --------------------------------------------------------
    # 15E. MONTHLY PROGRESS
    # --------------------------------------------------------

    print(
        f"CAMS hours: {len(month_data)} | "
        f"AURN parsed: {len(aurn_month_all)} | "
        f"AURN ratified: {len(aurn_month_valid)} | "
        f"Matched: {len(comparison)} | "
        f"CAMS unmatched: {len(cams_only)} | "
        f"AURN unmatched: {len(aurn_only)}",
        flush=True
    )


# ============================================================
# 16. COMBINE ALL 12 MONTHS
# ============================================================

print("\n" + "=" * 88, flush=True)

print(
    "COMBINING FULL-YEAR 2024 DATA",
    flush=True
)

print("=" * 88, flush=True)

full_year = pd.concat(
    monthly_comparisons,
    ignore_index=True
)

full_year = full_year.sort_values(
    "timestamp"
).reset_index(drop=True)

if full_year[
    "timestamp"
].duplicated().any():

    raise ValueError(
        "Duplicate timestamps found in full-year comparison."
    )


# 2024 is a leap year: 366 x 24 = 8784 hours.

expected_year_hours = 366 * 24

print(
    "Expected calendar-year hours:",
    expected_year_hours,
    flush=True
)

print(
    "Total matched timestamps:",
    len(full_year),
    flush=True
)

print(
    "Matched coverage of calendar-year hours:",
    f"{len(full_year) / expected_year_hours * 100:.2f}%",
    flush=True
)

print(
    "Total ratified AURN observations:",
    len(aurn_valid),
    flush=True
)


# ============================================================
# 17. ASSIGN SEASONS
# ============================================================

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


# ============================================================
# 18. MONTHLY COVERAGE AUDIT TABLE
# ============================================================

monthly_audit = pd.DataFrame(
    monthly_audit_rows
)

print(
    "\n========== MONTHLY COVERAGE AUDIT ==========",
    flush=True
)

print(
    monthly_audit.to_string(
        index=False
    ),
    flush=True
)


# ============================================================
# 19. ANNUAL RESULTS FOR ALL NINE GRID CELLS
# ============================================================

print("\n" + "=" * 105, flush=True)

print(
    "FULL-YEAR RESULTS: ALL NINE GRID CELLS",
    flush=True
)

print("=" * 105, flush=True)

annual_rows = []

for lat_idx in LAT_INDICES:

    for lon_idx in LON_INDICES:

        column = (
            f"lat_{lat_idx}_lon_{lon_idx}"
        )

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

annual_summary = pd.DataFrame(
    annual_rows
)

print(
    annual_summary.to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}"
    ),
    flush=True
)


# ============================================================
# 20. SEASONAL RESULTS FOR ALL NINE GRID CELLS
# ============================================================

print("\n" + "=" * 105, flush=True)

print(
    "SEASONAL RESULTS: ALL NINE GRID CELLS",
    flush=True
)

print("=" * 105, flush=True)

seasonal_rows = []

for season in [
    "DJF",
    "MAM",
    "JJA",
    "SON"
]:

    season_data = full_year[
        full_year["season"] == season
    ]

    for lat_idx in LAT_INDICES:

        for lon_idx in LON_INDICES:

            column = (
                f"lat_{lat_idx}_lon_{lon_idx}"
            )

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
# 21. MONTHLY RESULTS FOR ALL NINE GRID CELLS
# ============================================================

print("\n" + "=" * 105, flush=True)

print(
    "MONTHLY RESULTS: ALL NINE GRID CELLS",
    flush=True
)

print("=" * 105, flush=True)

monthly_metric_rows = []

for month in range(1, 13):

    month_data = full_year[
        full_year["month"] == month
    ]

    for lat_idx in LAT_INDICES:

        for lon_idx in LON_INDICES:

            column = (
                f"lat_{lat_idx}_lon_{lon_idx}"
            )

            metrics = calculate_metrics(
                month_data,
                column
            )

            monthly_metric_rows.append({

                "month": month,

                "month_name": calendar.month_name[month],

                "cell": f"{lat_idx},{lon_idx}",

                **metrics
            })

monthly_metrics = pd.DataFrame(
    monthly_metric_rows
)

print(
    monthly_metrics.to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}"
    ),
    flush=True
)


# ============================================================
# 22. ORIGINAL CELL VS BEST ANNUAL CELL
# ============================================================

print("\n" + "=" * 105, flush=True)

print(
    "ANNUAL RMSE RANKING",
    flush=True
)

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
    "\nOfficial original CAMS cell:",
    original_result["cell"],
    flush=True
)

print(
    "Official original cell RMSE:",
    f"{original_result['rmse']:.4f}",
    flush=True
)

if (
    not ranking.empty
    and pd.notna(ranking.iloc[0]["rmse"])
):

    best_result = ranking.iloc[0]

    print(
        "\nLowest-RMSE diagnostic cell:",
        best_result["cell"],
        flush=True
    )

    print(
        "Lowest RMSE:",
        f"{best_result['rmse']:.4f}",
        flush=True
    )

else:

    best_result = None

    print(
        "\nNo grid cell had sufficient matched data "
        "for RMSE ranking.",
        flush=True
    )

print(
    "The official reference remains cell (215,248).",
    flush=True
)


# ============================================================
# 23. PREPARE UNMATCHED-HOUR TABLES
# ============================================================

if unmatched_cams_frames:

    cams_unmatched = pd.concat(
        unmatched_cams_frames,
        ignore_index=True
    )

else:

    cams_unmatched = pd.DataFrame(
        columns=[
            "timestamp",
            "month",
            "reason"
        ]
    )


if unmatched_aurn_frames:

    aurn_unmatched = pd.concat(
        unmatched_aurn_frames,
        ignore_index=True
    )

else:

    aurn_unmatched = pd.DataFrame(
        columns=[
            "timestamp",
            "aurn_pm25",
            "month"
        ]
    )


# ============================================================
# 24. SAVE MATCHED HOURLY DATA
# ============================================================

matched_path = (
    PROCESSED_DIR
    / "cams_aurn_pm25_grid_2024_hourly_matched.csv"
)

save_csv(
    full_year,
    matched_path
)


# ============================================================
# 25. SAVE MONTHLY COVERAGE AUDIT
# ============================================================

monthly_audit_path = (
    PROCESSED_DIR
    / "cams_aurn_pm25_2024_monthly_coverage_audit.csv"
)

save_csv(
    monthly_audit,
    monthly_audit_path
)


# ============================================================
# 26. SAVE ANNUAL GRID METRICS
# ============================================================

annual_path = (
    PROCESSED_DIR
    / "cams_aurn_pm25_2024_annual_grid_metrics.csv"
)

save_csv(
    annual_summary,
    annual_path
)


# ============================================================
# 27. SAVE SEASONAL GRID METRICS
# ============================================================

seasonal_path = (
    PROCESSED_DIR
    / "cams_aurn_pm25_2024_seasonal_grid_metrics.csv"
)

save_csv(
    seasonal_summary,
    seasonal_path
)


# ============================================================
# 28. SAVE MONTHLY GRID METRICS
# ============================================================

monthly_metrics_path = (
    PROCESSED_DIR
    / "cams_aurn_pm25_2024_monthly_grid_metrics.csv"
)

save_csv(
    monthly_metrics,
    monthly_metrics_path
)


# ============================================================
# 29. SAVE UNMATCHED CAMS HOURS
# ============================================================

cams_unmatched_path = (
    PROCESSED_DIR
    / "cams_aurn_pm25_2024_unmatched_cams_hours.csv"
)

save_csv(
    cams_unmatched,
    cams_unmatched_path
)


# ============================================================
# 30. SAVE UNMATCHED RATED AURN HOURS
# ============================================================

aurn_unmatched_path = (
    PROCESSED_DIR
    / "cams_aurn_pm25_2024_unmatched_ratified_aurn_hours.csv"
)

save_csv(
    aurn_unmatched,
    aurn_unmatched_path
)


# ============================================================
# 31. WRITE FULL-YEAR MARKDOWN REPORT
# ============================================================

report_path = (
    REPORT_DIR
    / "pm25_full_year_grid_neighbourhood_2024.md"
)

report_lines = [

    "# CAMS–AURN PM2.5 Full-Year Grid-Neighbourhood Validation — 2024",

    "",

    "## Method",

    "",

    "- AURN station: CLL2 Bloomsbury.",

    "- AURN PM2.5 value/status columns: 17/18 (zero-based).",

    "- AURN timestamps are GMT hour-ending.",

    "- AURN 24:00 records are normalized to midnight on the following date.",

    "- One hour is subtracted from AURN timestamps to obtain hour-start timestamps.",

    "- AURN timestamps are localized to UTC.",

    "- CAMS timestamps are not shifted.",

    "- Only ratified (R), numeric, non-negative AURN observations are retained.",

    "- Matching uses identical UTC hourly timestamps only.",

    "- No AURN observations are imputed.",

    "- CAMS original reference cell: (215,248).",

    "- Eight neighbouring cells are sensitivity diagnostics only.",

    "- Monthly CAMS timestamps are checked against the expected hourly sequence.",

    "- 2024 leap-year February is expected to contain 696 hourly records.",

    "- Each monthly archive is extracted and processed separately.",

    "",

    "## Coverage summary",

    "",

    f"- Calendar-year hours: {expected_year_hours}",

    f"- Ratified AURN observations: {len(aurn_valid)}",

    f"- Matched hours: {len(full_year)}",

    f"- Matched coverage of calendar-year hours: {len(full_year) / expected_year_hours * 100:.2f}%",

    f"- CAMS hours without ratified AURN match: {len(cams_unmatched)}",

    f"- Ratified AURN hours without CAMS timestamp: {len(aurn_unmatched)}",

    "",

    "## Monthly coverage audit",

    "",

    "```",

    monthly_audit.to_string(index=False),

    "```",

    "",

    "## Annual metrics — all nine grid cells",

    "",

    "```",

    annual_summary.to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}"
    ),

    "```",

    "",

    "## Seasonal metrics — all nine grid cells",

    "",

    "```",

    seasonal_summary.to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}"
    ),

    "```",

    "",

    "## Monthly metrics — all nine grid cells",

    "",

    "```",

    monthly_metrics.to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}"
    ),

    "```",

    "",

    "## Interpretation",

    "",

    f"- Official original cell (215,248) RMSE: {original_result['rmse']:.4f} µg/m³.",

]

if best_result is not None:

    report_lines.append(
        f"- Lowest-RMSE cell in the nine-cell sensitivity analysis: "
        f"{best_result['cell']} "
        f"(RMSE {best_result['rmse']:.4f} µg/m³)."
    )

    report_lines.append(
        "- The lowest-RMSE neighbouring cell is diagnostic only; "
        "the official reference remains (215,248)."
    )


report_lines += [

    "",

    "## Output files",

    "",

    f"- Matched hourly nine-cell data: {matched_path}",

    f"- Monthly coverage audit: {monthly_audit_path}",

    f"- Annual grid metrics: {annual_path}",

    f"- Seasonal grid metrics: {seasonal_path}",

    f"- Monthly grid metrics: {monthly_metrics_path}",

    f"- CAMS unmatched hours: {cams_unmatched_path}",

    f"- Ratified AURN unmatched hours: {aurn_unmatched_path}",

    "",

    "## Limitations",

    "",

    "- This is a CAMS reanalysis-to-monitor comparison, not a forecast-skill evaluation.",

    "- The comparison uses one AURN monitoring station and a nine-cell CAMS neighbourhood.",

    "- Differences can reflect spatial representativeness, reanalysis error, station coverage and measurement differences.",

    "- Metrics describe only timestamps with valid exact matches.",

    "",

    "## Integrity",

    "",

    "- No imputation was performed.",

    "- No CAMS timestamps were shifted.",

    "- Original CAMS archives were not modified.",

    "- Original AURN source data were not modified.",

    "- No neighbouring cell was substituted for the official reference cell.",

    ""
]

report_path.write_text(
    "\n".join(report_lines),
    encoding="utf-8"
)

print(
    "\nSaved report:",
    report_path,
    flush=True
)


# ============================================================
# 32. COMPLETION SUMMARY
# ============================================================

print("\n" + "=" * 105, flush=True)

print(
    "2024 FULL-YEAR CAMS-AURN PM2.5 VALIDATION COMPLETE",
    flush=True
)

print("=" * 105, flush=True)

print(
    "All 12 monthly CAMS archives processed.",
    flush=True
)

print(
    "Leap-year hourly timestamp continuity verified.",
    flush=True
)

print(
    "Nine CAMS grid cells evaluated.",
    flush=True
)

print(
    "Annual, seasonal and monthly metrics calculated.",
    flush=True
)

print(
    "Monthly coverage audit saved.",
    flush=True
)

print(
    "Unmatched CAMS and AURN hour audits saved.",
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
    "Original CAMS and AURN files remain unchanged.",
    flush=True
)

print(
    "Official CAMS reference cell remains (215,248).",
    flush=True
)

print("=" * 105, flush=True)