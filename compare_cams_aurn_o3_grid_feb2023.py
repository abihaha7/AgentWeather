
# ============================================================
# AGENTWEATHER
# CAMS vs AURN GRID-NEIGHBOURHOOD VALIDATION
# POLLUTANT: OZONE (O3)
# PERIOD: FEBRUARY 2023
#
# Compares the original CAMS grid cell and its eight
# neighbouring cells against ratified AURN ozone observations.
#
# - February CAMS archive only.
# - AURN timestamps: hour-ending to hour-starting UTC.
# - CAMS timestamps remain unchanged.
# - CAMS hourly continuity is verified.
# - Only ratified, non-negative AURN values are retained.
# - No missing observations are imputed.
# - No CSV files are created.
# - Results are printed to the terminal.
# ============================================================


# ============================================================
# 1. WINDOWS COMPATIBILITY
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
MONTH = 2

CAMS_FILE = Path(
    "data/raw/cams_test/cams_o3_2023_02_ranged.nc"
)

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

LAT_INDICES = [214, 215, 216]
LON_INDICES = [247, 248, 249]

ORIGINAL_LAT_INDEX = 215
ORIGINAL_LON_INDEX = 248

AURN_DATE_COL = 0
AURN_TIME_COL = 1
AURN_O3_COL = 14
AURN_STATUS_COL = 15

monthly_comparisons = []


# ============================================================
# 4. METRIC CALCULATION
# ============================================================

def calculate_metrics(data, prediction_column):

    valid = data[
        ["aurn_o3", prediction_column]
    ].replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna()

    observed = valid["aurn_o3"].to_numpy()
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
# 5. LOAD AND PREPARE AURN OZONE DATA
# ============================================================

print("=" * 80, flush=True)
print("PREPARING FEBRUARY 2023 AURN OZONE DATA", flush=True)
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
        "AURN file does not contain expected ozone columns."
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
    "aurn_o3": pd.to_numeric(
        aurn_raw.iloc[:, AURN_O3_COL],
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

# Keep only ratified, non-negative observations.
aurn_valid = aurn[
    (aurn["status"] == "R")
    & aurn["aurn_o3"].notna()
    & (aurn["aurn_o3"] >= 0)
    & aurn["timestamp"].notna()
].copy()

# Restrict AURN to February 2023.
aurn_valid = aurn_valid[
    (aurn_valid["timestamp"].dt.year == YEAR)
    & (aurn_valid["timestamp"].dt.month == MONTH)
].copy()

aurn_valid = aurn_valid.sort_values(
    "timestamp"
).reset_index(drop=True)

if aurn_valid.empty:
    raise RuntimeError(
        "No valid ratified AURN ozone observations found for February."
    )

if aurn_valid["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate ratified AURN ozone timestamps found."
    )

print("Raw AURN rows:", len(aurn_raw), flush=True)

print(
    "Parsed AURN timestamps:",
    aurn["timestamp"].notna().sum(),
    flush=True
)

print(
    "Ratified February AURN ozone observations:",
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
# 6. PROCESS FEBRUARY CAMS ARCHIVE
# ============================================================

print("\n" + "=" * 80, flush=True)
print("PROCESSING FEBRUARY 2023 CAMS OZONE ARCHIVE", flush=True)
print("=" * 80, flush=True)

expected_records = (
    calendar.monthrange(YEAR, MONTH)[1] * 24
)

print(
    "Expected CAMS hourly records:",
    expected_records,
    flush=True
)

if not CAMS_FILE.exists():
    raise FileNotFoundError(
        f"CAMS archive not found: {CAMS_FILE}"
    )

with TemporaryDirectory() as temp_dir:

    if zipfile.is_zipfile(CAMS_FILE):

        with zipfile.ZipFile(CAMS_FILE) as archive:

            nc_files = [
                name
                for name in archive.namelist()
                if name.lower().endswith(".nc")
            ]

            if len(nc_files) != 1:
                raise ValueError(
                    f"Expected one NetCDF file in "
                    f"{CAMS_FILE.name}, found {len(nc_files)}"
                )

            member_name = nc_files[0]

            archive.extract(
                member_name,
                temp_dir
            )

            nc_path = Path(temp_dir) / member_name

    else:
        nc_path = CAMS_FILE

    with xr.open_dataset(
        nc_path,
        engine="h5netcdf"
    ) as dataset:

        if "o3" not in dataset.data_vars:
            raise KeyError(
                f"o3 not found in {CAMS_FILE.name}. "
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

        da = dataset["o3"]

        if da.ndim != 3:
            raise ValueError(
                f"Unexpected ozone dimensions: {da.shape}"
            )

        time_dim = dataset[time_name].dims[0]
        lat_dim = dataset[lat_name].dims[0]
        lon_dim = dataset[lon_name].dims[0]

        if time_dim not in da.dims:
            raise ValueError(
                "Ozone variable does not use the time coordinate."
            )

        if lat_dim not in da.dims or lon_dim not in da.dims:
            raise ValueError(
                "Ozone variable does not use expected "
                "latitude and longitude dimensions."
            )

        if dataset.sizes[time_dim] != expected_records:
            raise ValueError(
                f"Unexpected CAMS hourly record count: "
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

        # ----------------------------------------------------
        # Read and verify CAMS timestamps.
        # ----------------------------------------------------

        timestamps = pd.DatetimeIndex(
            pd.to_datetime(
                dataset[time_name].values,
                utc=True
            )
        )

        expected_start = pd.Timestamp(
            year=YEAR,
            month=MONTH,
            day=1,
            tz="UTC"
        )

        expected_timestamps = pd.date_range(
            start=expected_start,
            periods=expected_records,
            freq="h"
        )

        if len(timestamps) != expected_records:
            raise ValueError(
                "Unexpected CAMS timestamp count."
            )

        if timestamps.has_duplicates:
            raise ValueError(
                "Duplicate CAMS timestamps found."
            )

        if not timestamps.is_monotonic_increasing:
            raise ValueError(
                "CAMS timestamps are not chronological."
            )

        if not timestamps.equals(expected_timestamps):
            raise ValueError(
                "CAMS timestamps are not a continuous hourly "
                "sequence from February 1 through February 28."
            )

        print(
            "CAMS timestamp continuity: PASS",
            flush=True
        )

        print(
            "CAMS timestamp range:",
            timestamps.min(),
            "to",
            timestamps.max(),
            flush=True
        )

        # ----------------------------------------------------
        # Extract the original cell and eight neighbours.
        # ----------------------------------------------------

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


# ============================================================
# 7. MATCH CAMS WITH AURN
# ============================================================

print("\n" + "=" * 80, flush=True)
print("MATCHING FEBRUARY CAMS WITH AURN OZONE", flush=True)
print("=" * 80, flush=True)

aurn_february = aurn_valid[
    ["timestamp", "aurn_o3"]
].copy()

comparison = month_data.merge(
    aurn_february,
    on="timestamp",
    how="inner",
    validate="one_to_one"
)

comparison = comparison.sort_values(
    "timestamp"
).reset_index(drop=True)

if comparison["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate matched timestamps in February comparison."
    )

monthly_comparisons.append(comparison)

print(
    "CAMS hours:",
    len(month_data),
    flush=True
)

print(
    "Ratified AURN February hours:",
    len(aurn_february),
    flush=True
)

print(
    "Matched hours:",
    len(comparison),
    flush=True
)

coverage = (
    len(comparison) / expected_records
) * 100

print(
    "Matched coverage of February CAMS hours:",
    f"{coverage:.2f}%",
    flush=True
)


# ============================================================
# 8. FEBRUARY RESULTS FOR ALL NINE CELLS
# ============================================================

print("\n" + "=" * 105, flush=True)
print("FEBRUARY 2023 RESULTS: ALL NINE GRID CELLS", flush=True)
print("=" * 105, flush=True)

annual_rows = []

for lat_idx in LAT_INDICES:

    for lon_idx in LON_INDICES:

        column = f"lat_{lat_idx}_lon_{lon_idx}"

        metrics = calculate_metrics(
            comparison,
            column
        )

        annual_rows.append({
            "cell": f"{lat_idx},{lon_idx}",
            "latitude": comparison[
                f"{column}_latitude"
            ].iloc[0],
            "longitude": comparison[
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
# 9. FEBRUARY RMSE RANKING
# ============================================================

print("\n" + "=" * 105, flush=True)
print("FEBRUARY RMSE RANKING", flush=True)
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
# 10. COMPLETION
# ============================================================

print("\n" + "=" * 105, flush=True)
print("FEBRUARY 2023 CAMS-AURN OZONE GRID DIAGNOSTIC COMPLETE",
      flush=True)
print("=" * 105, flush=True)

print("One February CAMS archive was processed.", flush=True)
print("Nine CAMS grid cells were evaluated.", flush=True)
print("February metrics were calculated.", flush=True)
print("CAMS hourly timestamp continuity was verified.", flush=True)
print("No missing AURN observations were imputed.", flush=True)
print("CAMS timestamps were not shifted.", flush=True)
print("No CSV files were created.", flush=True)
print("Original CAMS and AURN files remain unchanged.", flush=True)
