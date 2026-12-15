
import platform
from collections import namedtuple

# Windows compatibility workaround for packages that inspect uname().
if platform.system() == "Windows":
    import os

    if not hasattr(os, "uname"):
        UnameResult = namedtuple(
            "UnameResult",
            ["sysname", "nodename", "release", "version", "machine"]
        )

        os.uname = lambda: UnameResult(
            "Windows", "", "", "", platform.machine()
        )

import calendar
import zipfile
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import xarray as xr


# =============================================================================
# CONFIGURATION
# =============================================================================

YEAR = 2023
MONTH = 3
MONTH_NAME = calendar.month_name[MONTH]

CAMS_FILE = Path(
    "data/raw/cams_test/cams_o3_2023_03_ranged.nc"
)

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

OUTPUT_FILE = Path(
    "data/processed/cams_aurn_o3_validation_mar2023.csv"
)

ORIGINAL_LAT_IDX = 215
ORIGINAL_LON_IDX = 248

AURN_DATE_COLUMN = 0
AURN_TIME_COLUMN = 1
AURN_O3_COLUMN = 14
AURN_O3_STATUS_COLUMN = 15

EXPECTED_RECORDS = calendar.monthrange(YEAR, MONTH)[1] * 24


# =============================================================================
# METRICS
# =============================================================================

def calculate_metrics(matched):

    cams = matched["CAMS"].to_numpy(dtype=float)
    aurn = matched["AURN"].to_numpy(dtype=float)

    errors = cams - aurn

    if len(matched) < 2:
        correlation = np.nan
    else:
        correlation = np.corrcoef(cams, aurn)[0, 1]

    return {
        "matched_records": len(matched),
        "correlation": correlation,
        "mae": np.mean(np.abs(errors)),
        "rmse": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors),
    }


# =============================================================================
# AURN TIMESTAMP PARSING
# =============================================================================

def prepare_aurn():

    print("=" * 80)
    print(f"PREPARING {MONTH_NAME.upper()} {YEAR} AURN OZONE DATA")
    print("=" * 80)

    df = pd.read_csv(AURN_FILE, skiprows=4)

    print(f"Raw AURN rows: {len(df)}")

    date_text = (
        df.iloc[:, AURN_DATE_COLUMN]
        .astype(str)
        .str.strip()
    )

    time_text = (
        df.iloc[:, AURN_TIME_COLUMN]
        .astype(str)
        .str.strip()
    )

    parsed_dates = pd.to_datetime(
        date_text,
        format="%d-%m-%Y",
        errors="coerce"
    )

    # AURN time values are strings such as 01:00, 02:00 and 24:00.
    hour_values = pd.to_numeric(
        time_text.str.extract(
            r"^(\d{1,2}):\d{2}$",
            expand=False
        ),
        errors="coerce"
    )

    valid = (
        parsed_dates.notna()
        & hour_values.notna()
        & hour_values.between(1, 24)
    )

    parsed_dates = parsed_dates[valid]
    hour_values = hour_values[valid].astype(int)

    # AURN records are hour-ending.
    # Convert to UTC hour-start timestamps.
    timestamps = (
        parsed_dates
        + pd.to_timedelta(hour_values, unit="h")
        - pd.Timedelta(hours=1)
    )

    timestamps = timestamps.dt.tz_localize("UTC")

    print(f"Parsed AURN timestamps: {len(timestamps)}")

    aurn = pd.DataFrame({
        "timestamp": timestamps,
        "AURN": pd.to_numeric(
            df.loc[valid].iloc[:, AURN_O3_COLUMN],
            errors="coerce"
        ).to_numpy(),
        "status": (
            df.loc[valid]
            .iloc[:, AURN_O3_STATUS_COLUMN]
            .astype(str)
            .str.strip()
            .to_numpy()
        ),
    })

    month_start = pd.Timestamp(
        year=YEAR,
        month=MONTH,
        day=1,
        tz="UTC"
    )

    if MONTH == 12:
        month_end = pd.Timestamp(
            year=YEAR + 1,
            month=1,
            day=1,
            tz="UTC"
        )
    else:
        month_end = pd.Timestamp(
            year=YEAR,
            month=MONTH + 1,
            day=1,
            tz="UTC"
        )

    aurn = aurn[
        (aurn["timestamp"] >= month_start)
        & (aurn["timestamp"] < month_end)
    ].copy()

    print(f"AURN {MONTH_NAME} records: {len(aurn)}")

    # Retain ratified, numeric and nonnegative observations only.
    aurn = aurn[
        (aurn["status"] == "R")
        & aurn["AURN"].notna()
        & (aurn["AURN"] >= 0)
    ].copy()

    aurn = aurn[
        ["timestamp", "AURN"]
    ].copy()

    print(
        f"Ratified {MONTH_NAME} AURN ozone observations: {len(aurn)}"
    )

    if not aurn.empty:
        print(
            "AURN timestamp range: "
            f"{aurn['timestamp'].min()} to "
            f"{aurn['timestamp'].max()}"
        )

    if aurn["timestamp"].duplicated().any():
        raise ValueError("Duplicate AURN timestamps detected")

    return aurn


# =============================================================================
# CAMS ARCHIVE READING
# =============================================================================

def open_cams_dataset(path):
    """
    Open a CAMS ZIP archive or direct NetCDF file.

    The dataset remains lazy: no full-grid load is performed.

    Returns:
        dataset: Open xarray dataset.
        temporary_directory: TemporaryDirectory object for ZIP extraction,
                              or None for a direct NetCDF file.
    """

    if not path.exists():
        raise FileNotFoundError(
            f"CAMS archive not found: {path}"
        )

    if zipfile.is_zipfile(path):

        temp_dir = TemporaryDirectory()

        try:
            with ZipFile(path, "r") as archive:

                bad_member = archive.testzip()

                if bad_member is not None:
                    raise ValueError(
                        f"CAMS ZIP integrity failure: {bad_member}"
                    )

                nc_members = [
                    name
                    for name in archive.namelist()
                    if name.lower().endswith(".nc")
                ]

                if len(nc_members) != 1:
                    raise ValueError(
                        "Expected exactly one NetCDF member in CAMS ZIP; "
                        f"found {len(nc_members)}"
                    )

                extracted = archive.extract(
                    nc_members[0],
                    temp_dir.name
                )

            dataset = xr.open_dataset(
                extracted,
                engine="h5netcdf",
                decode_times=False
            )

            return dataset, temp_dir

        except Exception:
            temp_dir.cleanup()
            raise

    dataset = xr.open_dataset(
        path,
        engine="h5netcdf",
        decode_times=False
    )

    return dataset, None


# =============================================================================
# CAMS ORIGINAL-CELL PROCESSING
# =============================================================================

def prepare_cams():

    print()
    print("=" * 80)
    print(f"PROCESSING {MONTH_NAME.upper()} {YEAR} CAMS OZONE ARCHIVE")
    print("=" * 80)

    dataset, temporary_directory = open_cams_dataset(CAMS_FILE)

    try:

        if "o3" not in dataset.data_vars:
            raise ValueError(
                f"Ozone variable 'o3' not found. "
                f"Available variables: {list(dataset.data_vars)}"
            )

        variable = dataset["o3"]

        if variable.ndim != 3:
            raise ValueError(
                f"Expected 3D CAMS ozone variable, "
                f"got shape {variable.shape}"
            )

        print(f"CAMS ozone shape: {variable.shape}")

        print(
            "CAMS ozone units: "
            f"{variable.attrs.get('units', 'not specified')}"
        )

        time_name = next(
            (
                name
                for name in variable.dims
                if "time" in name.lower()
            ),
            None
        )

        if time_name is None:
            raise ValueError(
                "Could not identify CAMS time dimension"
            )

        lat_name = next(
            (
                name
                for name in variable.dims
                if "lat" in name.lower()
            ),
            None
        )

        lon_name = next(
            (
                name
                for name in variable.dims
                if "lon" in name.lower()
            ),
            None
        )

        if lat_name is None or lon_name is None:
            raise ValueError(
                "Could not identify CAMS latitude/longitude dimensions"
            )

        if time_name not in dataset.coords:
            raise ValueError(
                "CAMS time coordinate is missing"
            )

        time_values = dataset[time_name].values

        time_units = (
            dataset[time_name].attrs.get("units")
            or dataset[time_name].encoding.get("units")
            or ""
        )

        if "since" not in time_units.lower():
            raise ValueError(
                f"Unexpected or missing CAMS time units: {time_units}"
            )

        unit_text = time_units.split("since", 1)[0].strip().lower()

        if unit_text not in ("hour", "hours", "h"):
            raise ValueError(
                f"Expected hourly CAMS time units, got: {time_units}"
            )

        origin_text = time_units.split("since", 1)[1].strip()

        origin = pd.Timestamp(origin_text)

        timestamps = pd.to_datetime(
            time_values,
            unit="h",
            origin=origin,
            utc=True
        )

        if len(timestamps) != EXPECTED_RECORDS:
            raise ValueError(
                f"Expected {EXPECTED_RECORDS} CAMS records, "
                f"found {len(timestamps)}"
            )

        expected_timestamps = pd.date_range(
            start=pd.Timestamp(
                year=YEAR,
                month=MONTH,
                day=1,
                tz="UTC"
            ),
            periods=EXPECTED_RECORDS,
            freq="h"
        )

        if not timestamps.equals(expected_timestamps):
            raise ValueError(
                "CAMS timestamps do not match the expected continuous "
                f"{MONTH_NAME} hourly period"
            )

        print(f"Expected CAMS hourly records: {EXPECTED_RECORDS}")
        print("CAMS timestamp continuity: PASS")

        print(
            f"CAMS timestamp range: "
            f"{timestamps[0]} to {timestamps[-1]}"
        )

        latitude_values = dataset[lat_name].values
        longitude_values = dataset[lon_name].values

        if not 0 <= ORIGINAL_LAT_IDX < len(latitude_values):
            raise IndexError(
                "Original CAMS latitude index is outside grid dimensions"
            )

        if not 0 <= ORIGINAL_LON_IDX < len(longitude_values):
            raise IndexError(
                "Original CAMS longitude index is outside grid dimensions"
            )

        # IMPORTANT:
        # Select only the original grid cell before reading values.
        # This avoids loading the entire 420 x 700 CAMS grid into RAM.
        cell = variable.isel({
            time_name: slice(None),
            lat_name: ORIGINAL_LAT_IDX,
            lon_name: ORIGINAL_LON_IDX,
        })

        values = np.asarray(
            cell.values,
            dtype=float
        ).copy()

        if len(values) != EXPECTED_RECORDS:
            raise ValueError(
                f"Expected {EXPECTED_RECORDS} original-cell values, "
                f"found {len(values)}"
            )

        # Handle missing-value markers from NetCDF metadata.
        fill_values = [
            variable.attrs.get("_FillValue"),
            variable.attrs.get("missing_value"),
            variable.encoding.get("_FillValue"),
        ]

        for fill_value in fill_values:

            if fill_value is not None:

                values[values == fill_value] = np.nan

        values[~np.isfinite(values)] = np.nan

        latitude = float(
            latitude_values[ORIGINAL_LAT_IDX]
        )

        longitude = float(
            longitude_values[ORIGINAL_LON_IDX]
        )

        print(
            f"Original CAMS cell: "
            f"({ORIGINAL_LAT_IDX},{ORIGINAL_LON_IDX})"
        )

        print(
            f"Original cell coordinates: "
            f"{latitude:.4f}, {longitude:.4f}"
        )

        cams = pd.DataFrame({
            "timestamp": timestamps,
            "CAMS": values,
        })

        return cams

    finally:

        # Close the NetCDF file before deleting the extracted temporary file.
        dataset.close()

        if temporary_directory is not None:
            temporary_directory.cleanup()


# =============================================================================
# MAIN VALIDATION
# =============================================================================

def main():

    aurn = prepare_aurn()

    if aurn.empty:
        raise ValueError(
            f"No ratified AURN ozone observations found for "
            f"{MONTH_NAME} {YEAR}. Stopping before CAMS matching."
        )

    cams = prepare_cams()

    print()
    print("=" * 80)
    print(f"MATCHING {MONTH_NAME.upper()} CAMS WITH AURN OZONE")
    print("=" * 80)

    print(f"CAMS hours: {len(cams)}")

    print(
        f"Ratified AURN {MONTH_NAME} hours: {len(aurn)}"
    )

    matched = pd.merge(
        cams,
        aurn,
        on="timestamp",
        how="inner"
    )

    matched = matched.dropna(
        subset=["CAMS", "AURN"]
    ).copy()

    print(f"Matched hours: {len(matched)}")

    print(
        f"Matched coverage of {MONTH_NAME} CAMS hours: "
        f"{len(matched) / EXPECTED_RECORDS * 100:.2f}%"
    )

    if matched.empty:
        raise ValueError(
            "No matching CAMS and AURN observations. "
            "Stopping before calculating metrics."
        )

    # =========================================================================
    # ORIGINAL-CELL METRICS
    # =========================================================================

    metrics = calculate_metrics(matched)

    print()
    print("=" * 80)
    print(f"{MONTH_NAME.upper()} {YEAR} ORIGINAL-CELL VALIDATION RESULTS")
    print("=" * 80)

    print(
        f"Original cell: "
        f"{ORIGINAL_LAT_IDX},{ORIGINAL_LON_IDX}"
    )

    print(
        f"Matched records: {metrics['matched_records']}"
    )

    print(
        f"Correlation: {metrics['correlation']:.4f}"
    )

    print(
        f"MAE: {metrics['mae']:.4f} µg/m³"
    )

    print(
        f"RMSE: {metrics['rmse']:.4f} µg/m³"
    )

    print(
        f"Bias: {metrics['bias']:.4f} µg/m³"
    )

    # =========================================================================
    # ERROR FIELDS
    # =========================================================================

    errors = (
        matched["CAMS"].to_numpy(dtype=float)
        - matched["AURN"].to_numpy(dtype=float)
    )

    matched["error"] = errors

    matched["absolute_error"] = np.abs(errors)

    matched["hour"] = matched["timestamp"].dt.hour

    # =========================================================================
    # HOURLY ERROR SUMMARY
    # =========================================================================

    print()
    print("=" * 80)
    print("HOURLY ERROR SUMMARY")
    print("=" * 80)

    hourly = (
        matched.groupby("hour")
        .agg(
            observations=("error", "count"),
            mae=("absolute_error", "mean"),
            bias=("error", "mean"),
        )
        .reset_index()
    )

    print(
        hourly.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    # =========================================================================
    # CONCENTRATION-BAND ERROR SUMMARY
    # =========================================================================

    print()
    print("=" * 80)
    print("CONCENTRATION-BAND ERROR SUMMARY")
    print("=" * 80)

    bands = [
        (0, 40),
        (40, 80),
        (80, 120),
        (120, 160),
        (160, 200),
        (200, float("inf")),
    ]

    band_rows = []

    for lower, upper in bands:

        subset = matched[
            (matched["AURN"] >= lower)
            & (matched["AURN"] < upper)
        ]

        if subset.empty:
            continue

        band_rows.append({
            "AURN band": (
                f"{lower}-"
                f"{upper if np.isfinite(upper) else 'plus'}"
            ),
            "observations": len(subset),
            "mae": subset["absolute_error"].mean(),
            "bias": subset["error"].mean(),
        })

    if band_rows:

        print(
            pd.DataFrame(band_rows).to_string(
                index=False,
                float_format=lambda x: f"{x:.4f}"
            )
        )

    else:
        print(
            "No observations in the defined concentration bands."
        )

    # =========================================================================
    # 15 WORST MATCHED HOURS
    # =========================================================================

    print()
    print("=" * 80)
    print("15 WORST MATCHED HOURS")
    print("=" * 80)

    worst = matched.nlargest(
        15,
        "absolute_error"
    )[
        [
            "timestamp",
            "CAMS",
            "AURN",
            "error",
            "absolute_error",
        ]
    ]

    print(
        worst.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    # =========================================================================
    # WORST DAILY ERROR SUMMARY
    # =========================================================================

    print()
    print("=" * 80)
    print("WORST DAILY ERROR SUMMARY")
    print("=" * 80)

    matched["date"] = matched["timestamp"].dt.date

    daily = (
        matched.groupby("date")
        .agg(
            observations=("error", "count"),
            mae=("absolute_error", "mean"),
            rmse=(
                "error",
                lambda x: np.sqrt(np.mean(x ** 2))
            ),
            bias=("error", "mean"),
        )
        .sort_values(
            "mae",
            ascending=False
        )
    )

    print(
        daily.head(10).to_string(
            float_format=lambda x: f"{x:.4f}"
        )
    )

    # =========================================================================
    # SAVE MATCHED VALIDATION DATA
    # =========================================================================

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    matched[
        ["timestamp", "CAMS", "AURN"]
    ].to_csv(
        OUTPUT_FILE,
        index=False
    )

    # =========================================================================
    # COMPLETION
    # =========================================================================

    print()
    print("=" * 80)
    print(
        f"{MONTH_NAME.upper()} {YEAR} "
        "CAMS-AURN OZONE VALIDATION COMPLETE"
    )
    print("=" * 80)

    print(
        f"Matched validation CSV: {OUTPUT_FILE}"
    )

    print("CAMS timestamps were not shifted.")
    print("No missing AURN observations were imputed.")
    print("No source values were modified.")


if __name__ == "__main__":
    main()
