
import platform
from collections import namedtuple

# ============================================================
# 0. WINDOWS COMPATIBILITY WORKAROUND
# MUST RUN BEFORE IMPORTING H5PY, NUMPY OR PANDAS.
# ============================================================

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

print("WINDOWS COMPATIBILITY SET", flush=True)


# ============================================================
# 1. IMPORT LIBRARIES
# ============================================================

import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

print("IMPORTING H5PY...", flush=True)
import h5py
print("H5PY IMPORTED SUCCESSFULLY", flush=True)

print("IMPORTING NUMPY...", flush=True)
import numpy as np
print("NUMPY IMPORTED SUCCESSFULLY", flush=True)

print("IMPORTING PANDAS...", flush=True)
import pandas as pd
print("PANDAS IMPORTED SUCCESSFULLY", flush=True)

print("\nALL IMPORTS SUCCESSFUL", flush=True)
print("DIAGNOSTIC STARTED", flush=True)


# ============================================================
# 2. CONFIGURATION
# ============================================================

cams_archive = Path(
    "data/raw/cams_test/cams_no2_2023_12_ranged.nc"
)

aurn_file = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

output_dir = Path("data/processed")

expected_records = 744

# Selected cell and its eight immediate neighbours.
lat_indices = [214, 215, 216]
lon_indices = [247, 248, 249]

# Dates with unusually large CAMS-AURN disagreements.
investigation_dates = [
    "2023-12-22",
    "2023-12-26"
]

if not cams_archive.exists():
    raise FileNotFoundError(
        f"CAMS archive not found: {cams_archive}"
    )

if not aurn_file.exists():
    raise FileNotFoundError(
        f"AURN source file not found: {aurn_file}"
    )

output_dir.mkdir(parents=True, exist_ok=True)


# ============================================================
# 3. OPEN CAMS ARCHIVE
# ============================================================

print("\n" + "=" * 70, flush=True)
print("CAMs ARCHIVE INSPECTION", flush=True)
print("=" * 70, flush=True)

print("Archive:", cams_archive, flush=True)

print(
    f"Archive size: "
    f"{cams_archive.stat().st_size / (1024 ** 2):.2f} MB",
    flush=True
)

grid_frames = []

lat_values = None
lon_values = None

with TemporaryDirectory() as temp_dir:

    temp_dir = Path(temp_dir)

    print("\nChecking archive format...", flush=True)

    if zipfile.is_zipfile(cams_archive):

        print("ZIP archive detected.", flush=True)

        with zipfile.ZipFile(cams_archive, "r") as archive:

            nc_files = [
                name
                for name in archive.namelist()
                if name.lower().endswith(".nc")
            ]

            if not nc_files:
                raise ValueError(
                    "No NetCDF file found inside the CAMS archive."
                )

            if len(nc_files) != 1:
                raise ValueError(
                    f"Expected one NetCDF file, found {len(nc_files)}."
                )

            nc_name = nc_files[0]

            print(
                "Extracting NetCDF:",
                nc_name,
                flush=True
            )

            archive.extract(nc_name, temp_dir)

            nc_path = temp_dir / nc_name

    else:

        print("Plain NetCDF file detected.", flush=True)

        nc_path = cams_archive

    print("\nOpening CAMS NetCDF...", flush=True)

    with h5py.File(nc_path, "r") as nc:

        print("NetCDF opened successfully.", flush=True)

        time_ds = nc["time"]
        lat_ds = nc["lat"]
        lon_ds = nc["lon"]
        no2_ds = nc["no2"]

        print(
            "\nCAMS NO2 dataset shape:",
            no2_ds.shape,
            flush=True
        )

        if no2_ds.ndim != 3:
            raise ValueError(
                f"Expected a 3D NO2 array, got {no2_ds.ndim} dimensions."
            )

        if no2_ds.shape[0] != expected_records:
            raise ValueError(
                f"Expected {expected_records} hourly records, "
                f"found {no2_ds.shape[0]}."
            )

        # ----------------------------------------------------
        # READ GRID COORDINATES
        # ----------------------------------------------------

        print("\nReading latitude and longitude...", flush=True)

        lat_values = lat_ds[:]
        lon_values = lon_ds[:]

        print("\nGRID COORDINATES", flush=True)
        print("-" * 50, flush=True)

        for lat_idx in lat_indices:

            print(
                f"Latitude index {lat_idx}: "
                f"{lat_values[lat_idx]}",
                flush=True
            )

        for lon_idx in lon_indices:

            print(
                f"Longitude index {lon_idx}: "
                f"{lon_values[lon_idx]}",
                flush=True
            )

        # ----------------------------------------------------
        # CONVERT CAMS TIMESTAMPS
        # Use the exact method from the original validation.
        # ----------------------------------------------------

        print("\nConverting CAMS timestamps...", flush=True)

        time_units = time_ds.attrs["units"]

        if isinstance(time_units, bytes):
            time_units = time_units.decode("utf-8")

        print("CAMS time units:", time_units, flush=True)

        if "since" not in time_units:
            raise ValueError(
                f"Unexpected CAMS time units: {time_units}"
            )

        base_time_text = (
            time_units.split("since", 1)[1].strip()
        )

        base_time = pd.Timestamp(
            base_time_text,
            tz="UTC"
        )

        cams_timestamps = (
            base_time
            + pd.to_timedelta(
                time_ds[:],
                unit="h"
            )
        )

        cams_timestamps = pd.to_datetime(
            cams_timestamps,
            utc=True
        )

        print(
            "CAMS timestamp range:",
            cams_timestamps.min(),
            "to",
            cams_timestamps.max(),
            flush=True
        )

        # ----------------------------------------------------
        # EXTRACT ONLY REQUIRED HOURS AND GRID CELLS
        # ----------------------------------------------------

        for date_text in investigation_dates:

            day_start = pd.Timestamp(
                date_text,
                tz="UTC"
            )

            day_end = (
                day_start
                + pd.Timedelta(days=1)
            )

            hour_mask = (
                (cams_timestamps >= day_start)
                & (cams_timestamps < day_end)
            )

            hour_indices = np.flatnonzero(
                hour_mask
            )

            if len(hour_indices) != 24:
                raise ValueError(
                    f"Expected 24 CAMS hours for {date_text}, "
                    f"found {len(hour_indices)}."
                )

            print(
                f"\nExtracting 9 grid cells for {date_text}...",
                flush=True
            )

            day_data = pd.DataFrame({
                "timestamp": cams_timestamps[hour_indices]
            })

            for lat_idx in lat_indices:

                for lon_idx in lon_indices:

                    column = (
                        f"lat_{lat_idx}_lon_{lon_idx}"
                    )

                    # Read only 24 hourly values for this cell.
                    values = no2_ds[
                        hour_indices,
                        lat_idx,
                        lon_idx
                    ]

                    day_data[column] = np.asarray(
                        values,
                        dtype=float
                    )

            grid_frames.append(day_data)

            print(
                f"Completed extraction for {date_text}.",
                flush=True
            )

        grid_data = pd.concat(
            grid_frames,
            ignore_index=True
        )

print("\nCAMS grid extraction complete.", flush=True)


# ============================================================
# 4. LOAD AND PROCESS AURN DATA
# ============================================================

print("\n" + "=" * 70, flush=True)
print("AURN DATA PROCESSING", flush=True)
print("=" * 70, flush=True)

print("Loading AURN observations...", flush=True)

aurn_raw = pd.read_csv(
    aurn_file,
    skiprows=4,
    header=None
)

if aurn_raw.shape[1] <= 9:
    raise ValueError(
        "AURN file does not contain the expected columns."
    )

# Original AURN column positions:
# 0 = Date
# 1 = Time
# 8 = Nitrogen dioxide concentration
# 9 = Nitrogen dioxide status

aurn = aurn_raw.iloc[:, [0, 1, 8, 9]].copy()

aurn.columns = [
    "date",
    "time",
    "aurn_no2",
    "status"
]

print(
    "Raw AURN records:",
    len(aurn),
    flush=True
)

# ------------------------------------------------------------
# PARSE AURN TIMESTAMPS
# Same logic as the original December validation.
# ------------------------------------------------------------

print("\nParsing AURN timestamps...", flush=True)

date_text = (
    aurn["date"]
    .astype("string")
    .str.strip()
)

time_text = (
    aurn["time"]
    .astype("string")
    .str.strip()
)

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

# Convert 24:00 to midnight of the following day.
parsed_timestamps = (
    parsed_timestamps
    + pd.to_timedelta(
        is_24_hour.fillna(False).astype(int),
        unit="D"
    )
)

# AURN uses GMT hour-ending timestamps.
# Subtract exactly one hour, as in the original validation.
parsed_timestamps = (
    parsed_timestamps
    - pd.Timedelta(hours=1)
)

aurn["timestamp"] = (
    parsed_timestamps.dt.tz_localize("UTC")
)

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
    aurn["timestamp"].notna().sum(),
    flush=True
)

# ------------------------------------------------------------
# FILTER RATIFIED OBSERVATIONS
# ------------------------------------------------------------

print("\nFiltering AURN observations...", flush=True)

aurn_valid = aurn[
    (aurn["status"] == "R")
    & (aurn["aurn_no2"].notna())
    & (aurn["aurn_no2"] >= 0)
    & (aurn["timestamp"].notna())
].copy()

print(
    "Ratified usable AURN observations:",
    len(aurn_valid),
    flush=True
)


# ============================================================
# 5. MATCH CAMS GRID CELLS WITH AURN
# ============================================================

print("\n" + "=" * 70, flush=True)
print("MATCHING CAMS GRID WITH AURN", flush=True)
print("=" * 70, flush=True)

comparison = grid_data.merge(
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

print(
    "Total matched hourly records:",
    len(comparison),
    flush=True
)

# Expected: 48 CAMS hours, minus any unavailable AURN hours.
if comparison["timestamp"].duplicated().any():
    raise ValueError(
        "Duplicate timestamps found after matching."
    )

# Save hourly comparisons.
hourly_output = (
    output_dir
    / "cams_aurn_grid_neighbourhood_dec2023_hourly.csv"
)

comparison.to_csv(
    hourly_output,
    index=False
)

print(
    "Saved hourly comparisons:",
    hourly_output,
    flush=True
)


# ============================================================
# 6. CALCULATE METRICS FOR EACH CELL AND DATE
# ============================================================

print("\n" + "=" * 90, flush=True)
print("GRID-CELL COMPARISON RESULTS", flush=True)
print("=" * 90, flush=True)

summary_rows = []

for date_text in investigation_dates:

    day_start = pd.Timestamp(
        date_text,
        tz="UTC"
    )

    day_end = (
        day_start
        + pd.Timedelta(days=1)
    )

    day_data = comparison[
        (comparison["timestamp"] >= day_start)
        & (comparison["timestamp"] < day_end)
    ].copy()

    print(
        f"\nDATE: {date_text}",
        flush=True
    )

    print("-" * 90, flush=True)

    print(
        f"{'Cell':<20} {'N':>4} {'Corr':>9} "
        f"{'MAE':>10} {'RMSE':>10} {'Bias':>10}",
        flush=True
    )

    for lat_idx in lat_indices:

        for lon_idx in lon_indices:

            column = (
                f"lat_{lat_idx}_lon_{lon_idx}"
            )

            valid = day_data[
                ["aurn_no2", column]
            ].replace(
                [np.inf, -np.inf],
                np.nan
            ).dropna()

            observed = valid[
                "aurn_no2"
            ].to_numpy()

            predicted = valid[
                column
            ].to_numpy()

            n = len(valid)

            if n == 0:

                correlation = np.nan
                mae = np.nan
                rmse = np.nan
                bias = np.nan

            else:

                errors = (
                    predicted - observed
                )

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

                mae = np.mean(
                    np.abs(errors)
                )

                rmse = np.sqrt(
                    np.mean(errors ** 2)
                )

                bias = np.mean(errors)

            cell_label = (
                f"{lat_idx}, {lon_idx}"
            )

            print(
                f"{cell_label:<20} {n:>4} "
                f"{correlation:>9.4f} "
                f"{mae:>10.4f} "
                f"{rmse:>10.4f} "
                f"{bias:>10.4f}",
                flush=True
            )

            summary_rows.append({

                "date": date_text,

                "lat_index": lat_idx,

                "lon_index": lon_idx,

                "latitude": float(
                    lat_values[lat_idx]
                ),

                "longitude": float(
                    lon_values[lon_idx]
                ),

                "is_original_cell": (
                    lat_idx == 215
                    and lon_idx == 248
                ),

                "matched_records": n,

                "correlation": correlation,

                "mae": mae,

                "rmse": rmse,

                "bias_cams_minus_aurn": bias

            })


# ============================================================
# 7. SAVE SUMMARY RESULTS
# ============================================================

print("\nSaving summary results...", flush=True)

summary = pd.DataFrame(
    summary_rows
)

summary_output = (
    output_dir
    / "cams_aurn_grid_neighbourhood_dec2023_summary.csv"
)

summary.to_csv(
    summary_output,
    index=False
)


# ============================================================
# 8. DISPLAY BEST-PERFORMING CELLS
# ============================================================

print("\n" + "=" * 90, flush=True)
print("DIAGNOSTIC COMPLETE", flush=True)
print("=" * 90, flush=True)

print(
    "Summary saved:",
    summary_output,
    flush=True
)

print(
    "Hourly data saved:",
    hourly_output,
    flush=True
)

print(
    "\nBEST CELLS BY DATE (LOWEST RMSE)",
    flush=True
)

for date_text in investigation_dates:

    day_summary = summary[
        summary["date"] == date_text
    ].sort_values(
        "rmse"
    )

    print(
        f"\n{date_text}",
        flush=True
    )

    print(
        day_summary[
            [
                "lat_index",
                "lon_index",
                "latitude",
                "longitude",
                "is_original_cell",
                "matched_records",
                "correlation",
                "mae",
                "rmse",
                "bias_cams_minus_aurn"
            ]
        ].to_string(
            index=False
        ),
        flush=True
    )

print("\nALL DIAGNOSTICS FINISHED SUCCESSFULLY.", flush=True)
