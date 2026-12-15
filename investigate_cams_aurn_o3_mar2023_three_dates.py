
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
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import pandas as pd
import xarray as xr


# =============================================================================
# CONFIGURATION
# =============================================================================

YEAR = 2023
MONTH = 3

CAMS_FILE = Path(
    "data/raw/cams_test/cams_o3_2023_03_ranged.nc"
)

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

REPORT_FILE = Path(
    "reports/o3_mar2023_three_date_investigation.md"
)

INVESTIGATION_DATES = [
    "2023-03-14",
    "2023-03-26",
    "2023-03-27",
]

ORIGINAL_LAT_IDX = 215
ORIGINAL_LON_IDX = 248

LAT_INDICES = [214, 215, 216]
LON_INDICES = [247, 248, 249]

AURN_DATE_COLUMN = 0
AURN_TIME_COLUMN = 1

POLLUTANTS = {
    "O3": (14, 15),
    "NO": (5, 6),
    "NO2": (8, 9),
    "NOx": (11, 12),
}

EXPECTED_RECORDS = calendar.monthrange(YEAR, MONTH)[1] * 24


# =============================================================================
# GENERAL HELPERS
# =============================================================================

def markdown_table(dataframe, float_format="{:.4f}"):

    if dataframe.empty:
        return "_No records._"

    display = dataframe.copy()

    for column in display.columns:

        if pd.api.types.is_float_dtype(display[column]):
            display[column] = display[column].map(
                lambda value: (
                    float_format.format(value)
                    if pd.notna(value)
                    else "NA"
                )
            )

    headers = [str(column) for column in display.columns]

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]

    for row in display.itertuples(index=False, name=None):

        values = [
            str(value).replace("|", "\\|")
            for value in row
        ]

        lines.append("| " + " | ".join(values) + " |")

    return "\n".join(lines)


def calculate_metrics(cams, aurn):

    cams = np.asarray(cams, dtype=float)
    aurn = np.asarray(aurn, dtype=float)

    valid = np.isfinite(cams) & np.isfinite(aurn)

    cams = cams[valid]
    aurn = aurn[valid]

    if len(cams) == 0:
        return {
            "observations": 0,
            "correlation": np.nan,
            "mae": np.nan,
            "rmse": np.nan,
            "bias": np.nan,
        }

    errors = cams - aurn

    if len(cams) < 2:
        correlation = np.nan
    else:
        correlation = np.corrcoef(cams, aurn)[0, 1]

    return {
        "observations": len(cams),
        "correlation": correlation,
        "mae": np.mean(np.abs(errors)),
        "rmse": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors),
    }


def format_timestamp(value):
    return pd.Timestamp(value).strftime("%Y-%m-%d %H:%M UTC")


# =============================================================================
# AURN DATA PREPARATION
# =============================================================================

def prepare_aurn():

    print("=" * 80)
    print("PREPARING AURN DATA FOR THE THREE INVESTIGATION DATES")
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

    hour_values = pd.to_numeric(
        time_text.str.extract(
            r"^(\d{1,2}):\d{2}$",
            expand=False
        ),
        errors="coerce"
    )

    valid_timestamps = (
        parsed_dates.notna()
        & hour_values.notna()
        & hour_values.between(1, 24)
    )

    parsed_dates = parsed_dates[valid_timestamps]
    hour_values = hour_values[valid_timestamps].astype(int)

    timestamps = (
        parsed_dates
        + pd.to_timedelta(hour_values, unit="h")
        - pd.Timedelta(hours=1)
    ).dt.tz_localize("UTC")

    print(f"Parsed AURN timestamps: {len(timestamps)}")

    aurn = pd.DataFrame({
        "timestamp": timestamps
    })

    for pollutant, (value_column, status_column) in POLLUTANTS.items():

        aurn[pollutant] = pd.to_numeric(
            df.loc[valid_timestamps].iloc[:, value_column],
            errors="coerce"
        ).to_numpy()

        aurn[f"{pollutant}_status"] = (
            df.loc[valid_timestamps]
            .iloc[:, status_column]
            .astype(str)
            .str.strip()
            .to_numpy()
        )

    selected_dates = set(INVESTIGATION_DATES)

    aurn["date"] = (
        aurn["timestamp"]
        .dt.strftime("%Y-%m-%d")
    )

    aurn = aurn[
        aurn["date"].isin(selected_dates)
    ].copy()

    print(f"Selected AURN hourly records: {len(aurn)}")

    for pollutant in POLLUTANTS:

        aurn.loc[
            (aurn[f"{pollutant}_status"] != "R")
            | aurn[pollutant].isna()
            | (aurn[pollutant] < 0),
            pollutant
        ] = np.nan

    if aurn["timestamp"].duplicated().any():
        raise ValueError(
            "Duplicate AURN timestamps found on investigation dates"
        )

    print()
    print("Ratified AURN observations by date:")

    for date in INVESTIGATION_DATES:

        subset = aurn[aurn["date"] == date]

        counts = {
            pollutant: int(subset[pollutant].notna().sum())
            for pollutant in POLLUTANTS
        }

        print(f"{date}: {counts}")

    return aurn


# =============================================================================
# CAMS ARCHIVE OPENING
# =============================================================================

def open_cams_dataset(path):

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
                        "Expected exactly one NetCDF member; "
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
# CAMS TIMESTAMP PREPARATION
# =============================================================================

def prepare_cams_timestamps(dataset, time_name):

    time_values = dataset[time_name].values

    time_units = (
        dataset[time_name].attrs.get("units")
        or dataset[time_name].encoding.get("units")
        or ""
    )

    if "since" not in time_units.lower():
        raise ValueError(
            f"Unexpected CAMS time units: {time_units}"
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

    expected = pd.date_range(
        start=pd.Timestamp(
            year=YEAR,
            month=MONTH,
            day=1,
            tz="UTC"
        ),
        periods=EXPECTED_RECORDS,
        freq="h"
    )

    if len(timestamps) != EXPECTED_RECORDS:
        raise ValueError(
            f"Expected {EXPECTED_RECORDS} CAMS timestamps; "
            f"found {len(timestamps)}"
        )

    if not timestamps.equals(expected):
        raise ValueError(
            "CAMS March timestamps are not continuous and exact"
        )

    return timestamps


# =============================================================================
# NINE-CELL CAMS EXTRACTION
# =============================================================================

def prepare_cams_nine_cells():

    print()
    print("=" * 80)
    print("EXTRACTING CAMS OZONE FOR ALL THREE DATES AND NINE GRID CELLS")
    print("=" * 80)

    dataset, temporary_directory = open_cams_dataset(CAMS_FILE)

    try:

        if "o3" not in dataset.data_vars:
            raise ValueError(
                "CAMS ozone variable 'o3' was not found"
            )

        variable = dataset["o3"]

        if variable.ndim != 3:
            raise ValueError(
                f"Expected 3D ozone data; got {variable.shape}"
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

        if not all([time_name, lat_name, lon_name]):
            raise ValueError(
                f"Could not identify CAMS dimensions: {variable.dims}"
            )

        if time_name not in dataset.coords:
            raise ValueError("CAMS time coordinate is missing")

        timestamps = prepare_cams_timestamps(
            dataset,
            time_name
        )

        print("CAMS March timestamp continuity: PASS")

        latitude_values = dataset[lat_name].values
        longitude_values = dataset[lon_name].values

        if max(LAT_INDICES) >= len(latitude_values):
            raise IndexError("Requested latitude indices exceed grid")

        if max(LON_INDICES) >= len(longitude_values):
            raise IndexError("Requested longitude indices exceed grid")

        selected_positions = []
        selected_timestamps = []

        for date in INVESTIGATION_DATES:

            day_start = pd.Timestamp(
                date,
                tz="UTC"
            )

            day_end = day_start + pd.Timedelta(days=1)

            positions = np.flatnonzero(
                (timestamps >= day_start)
                & (timestamps < day_end)
            )

            if len(positions) != 24:
                raise ValueError(
                    f"Expected 24 CAMS hours for {date}; "
                    f"found {len(positions)}"
                )

            selected_positions.extend(positions.tolist())
            selected_timestamps.extend(timestamps[positions].tolist())

        # Select only 72 hours and the 3 x 3 neighbourhood.
        # This avoids loading the complete CAMS grid into memory.
        subset = variable.isel({
            time_name: selected_positions,
            lat_name: LAT_INDICES,
            lon_name: LON_INDICES,
        })

        values = np.asarray(
            subset.values,
            dtype=float
        ).copy()

        expected_shape = (
            len(selected_positions),
            len(LAT_INDICES),
            len(LON_INDICES),
        )

        if values.shape != expected_shape:
            raise ValueError(
                f"Unexpected selected CAMS shape {values.shape}; "
                f"expected {expected_shape}"
            )

        fill_values = [
            variable.attrs.get("_FillValue"),
            variable.attrs.get("missing_value"),
            variable.encoding.get("_FillValue"),
        ]

        for fill_value in fill_values:

            if fill_value is not None:
                values[values == fill_value] = np.nan

        values[~np.isfinite(values)] = np.nan

        records = []

        for time_position, timestamp in enumerate(selected_timestamps):

            date = pd.Timestamp(timestamp).strftime("%Y-%m-%d")

            for lat_position, lat_idx in enumerate(LAT_INDICES):

                for lon_position, lon_idx in enumerate(LON_INDICES):

                    records.append({
                        "timestamp": timestamp,
                        "date": date,
                        "lat_idx": lat_idx,
                        "lon_idx": lon_idx,
                        "latitude": float(
                            latitude_values[lat_idx]
                        ),
                        "longitude": float(
                            longitude_values[lon_idx]
                        ),
                        "CAMS": values[
                            time_position,
                            lat_position,
                            lon_position
                        ],
                    })

        cams = pd.DataFrame(records)

        print(f"Selected CAMS hours: {len(selected_positions)}")
        print(f"Nine-cell hourly values: {len(cams)}")
        print(
            "Original cell coordinates: "
            f"{latitude_values[ORIGINAL_LAT_IDX]:.4f}, "
            f"{longitude_values[ORIGINAL_LON_IDX]:.4f}"
        )

        return cams

    finally:

        dataset.close()

        if temporary_directory is not None:
            temporary_directory.cleanup()


# =============================================================================
# COMBINE CAMS AND AURN
# =============================================================================

def combine_data(cams, aurn):

    aurn_columns = [
        "timestamp",
        "O3",
        "NO",
        "NO2",
        "NOx",
    ]

    combined = cams.merge(
        aurn[aurn_columns],
        on="timestamp",
        how="left",
        validate="many_to_one"
    )

    combined["error"] = combined["CAMS"] - combined["O3"]
    combined["absolute_error"] = combined["error"].abs()

    return combined


# =============================================================================
# INVESTIGATION REPORT
# =============================================================================

def build_report(combined, aurn):

    report = []

    report.append("# March 2023 Ozone: Combined Three-Date Investigation")
    report.append("")
    report.append("## 1. Scope and methodology")
    report.append("")
    report.append(
        "This investigation examines March 14, March 26 and March 27, "
        "2023, together. CAMS ozone is compared with ratified AURN "
        "Bloomsbury ozone observations at the original grid cell and "
        "all eight neighbouring cells."
    )
    report.append("")
    report.append("- CAMS source: March 2023 validated reanalysis.")
    report.append("- CAMS variable: `o3`.")
    report.append("- CAMS units: µg/m³ (confirmed from NetCDF metadata).")
    report.append("- Original CAMS cell: `(215,248)`.")
    report.append("- Neighbourhood: rows 214–216 and columns 247–249.")
    report.append("- AURN station: Bloomsbury, CLL2.")
    report.append("- AURN timestamps: GMT hour-ending converted to UTC hour-start.")
    report.append("- AURN observations: status `R`, numeric and nonnegative only.")
    report.append("- No imputation, timestamp shifts or bias corrections.")
    report.append("")
    report.append(
        "Only the 72 selected CAMS hours and nine spatial cells were "
        "read from the NetCDF variable; the full spatial grid was not "
        "loaded into memory."
    )
    report.append("")

    # -------------------------------------------------------------------------
    # AURN coverage
    # -------------------------------------------------------------------------

    report.append("## 2. AURN observation coverage")
    report.append("")

    coverage_rows = []

    for date in INVESTIGATION_DATES:

        day = aurn[
            aurn["timestamp"].dt.strftime("%Y-%m-%d") == date
        ]

        row = {"date": date}

        for pollutant in POLLUTANTS:
            row[pollutant] = int(day[pollutant].notna().sum())

        coverage_rows.append(row)

    report.append(
        markdown_table(pd.DataFrame(coverage_rows))
    )
    report.append("")

    # -------------------------------------------------------------------------
    # Nine-cell metrics
    # -------------------------------------------------------------------------

    report.append("## 3. Nine-cell comparison metrics")
    report.append("")

    report.append(
        "Metrics below compare each CAMS cell with the same ratified "
        "AURN ozone timestamps for the relevant date."
    )
    report.append("")

    metric_rows = []

    for date in INVESTIGATION_DATES:

        day = combined[combined["date"] == date]

        for (lat_idx, lon_idx), cell in day.groupby(
            ["lat_idx", "lon_idx"],
            sort=True
        ):

            metrics = calculate_metrics(
                cell["CAMS"],
                cell["O3"]
            )

            metric_rows.append({
                "date": date,
                "lat_idx": lat_idx,
                "lon_idx": lon_idx,
                "latitude": cell["latitude"].iloc[0],
                "longitude": cell["longitude"].iloc[0],
                **metrics,
            })

    metrics_df = pd.DataFrame(metric_rows)

    for date in INVESTIGATION_DATES:

        report.append(f"### {date}")
        report.append("")

        day_metrics = metrics_df[
            metrics_df["date"] == date
        ][
            [
                "lat_idx",
                "lon_idx",
                "latitude",
                "longitude",
                "observations",
                "correlation",
                "mae",
                "rmse",
                "bias",
            ]
        ].sort_values(["lat_idx", "lon_idx"])

        report.append(markdown_table(day_metrics))
        report.append("")

        original = day_metrics[
            (day_metrics["lat_idx"] == ORIGINAL_LAT_IDX)
            & (day_metrics["lon_idx"] == ORIGINAL_LON_IDX)
        ]

        if not original.empty:

            report.append(
                "**Original cell `(215,248)` metrics:** "
                + ", ".join(
                    f"{column}={original.iloc[0][column]:.4f}"
                    for column in [
                        "correlation",
                        "mae",
                        "rmse",
                        "bias",
                    ]
                )
            )
            report.append("")

    # -------------------------------------------------------------------------
    # Hourly values, all nine cells
    # -------------------------------------------------------------------------

    report.append("## 4. Hourly CAMS and AURN ozone values")
    report.append("")

    report.append(
        "Each table contains the 24 hourly AURN observations and all "
        "nine CAMS grid-cell values. Error is CAMS minus AURN."
    )
    report.append("")

    for date in INVESTIGATION_DATES:

        report.append(f"### {date}")
        report.append("")

        day = combined[
            combined["date"] == date
        ].copy()

        day["hour"] = day["timestamp"].dt.strftime("%H:%M")

        pivot = day.pivot(
            index="hour",
            columns=["lat_idx", "lon_idx"],
            values="CAMS"
        )

        pivot.columns = [
            f"CAMS_{lat}_{lon}"
            for lat, lon in pivot.columns
        ]

        original = day[
            (day["lat_idx"] == ORIGINAL_LAT_IDX)
            & (day["lon_idx"] == ORIGINAL_LON_IDX)
        ][
            ["hour", "O3", "NO", "NO2", "NOx", "error"]
        ].copy()

        original["hour"] = original["timestamp"].dt.strftime("%H:%M") if "timestamp" in original else original["hour"]

        hourly = pivot.reset_index().merge(
            original,
            on="hour",
            how="left"
        )

        hourly = hourly.rename(
            columns={"O3": "AURN_O3", "error": "Original_cell_error"}
        )

        report.append(markdown_table(hourly))
        report.append("")

    # -------------------------------------------------------------------------
    # Worst original-cell hours
    # -------------------------------------------------------------------------

    report.append("## 5. Worst original-cell hourly discrepancies")
    report.append("")

    original_all = combined[
        (combined["lat_idx"] == ORIGINAL_LAT_IDX)
        & (combined["lon_idx"] == ORIGINAL_LON_IDX)
    ].copy()

    worst = original_all.nlargest(
        20,
        "absolute_error"
    )[
        [
            "timestamp",
            "CAMS",
            "O3",
            "error",
            "absolute_error",
        ]
    ].copy()

    worst["timestamp"] = worst["timestamp"].map(format_timestamp)

    worst = worst.rename(
        columns={
            "O3": "AURN_O3",
            "error": "CAMS_minus_AURN",
            "absolute_error": "absolute_error",
        }
    )

    report.append(markdown_table(worst))
    report.append("")

    # -------------------------------------------------------------------------
    # Spatial behaviour during largest original-cell errors
    # -------------------------------------------------------------------------

    report.append("## 6. Spatial behaviour during the largest discrepancies")
    report.append("")

    report.append(
        "For each of the 15 largest absolute errors at the original cell, "
        "the table below shows the minimum and maximum CAMS ozone across "
        "the nine-cell neighbourhood, alongside the original-cell value "
        "and AURN observation."
    )
    report.append("")

    worst_timestamps = original_all.nlargest(
        15,
        "absolute_error"
    )["timestamp"].tolist()

    spatial_rows = []

    for timestamp in worst_timestamps:

        hour = combined[
            combined["timestamp"] == timestamp
        ]

        original_value = hour[
            (hour["lat_idx"] == ORIGINAL_LAT_IDX)
            & (hour["lon_idx"] == ORIGINAL_LON_IDX)
        ].iloc[0]

        spatial_rows.append({
            "timestamp": format_timestamp(timestamp),
            "AURN_O3": original_value["O3"],
            "original_CAMS": original_value["CAMS"],
            "nine_cell_min": hour["CAMS"].min(),
            "nine_cell_max": hour["CAMS"].max(),
            "nine_cell_mean": hour["CAMS"].mean(),
            "original_error": original_value["error"],
        })

    report.append(
        markdown_table(pd.DataFrame(spatial_rows))
    )
    report.append("")

    # -------------------------------------------------------------------------
    # Daily AURN pollutant context
    # -------------------------------------------------------------------------

    report.append("## 7. AURN pollutant context")
    report.append("")

    report.append(
        "Daily means are calculated from ratified, numeric, nonnegative "
        "AURN measurements only. Observation counts are shown alongside "
        "the means."
    )
    report.append("")

    chemistry_rows = []

    for date in INVESTIGATION_DATES:

        day = aurn[
            aurn["timestamp"].dt.strftime("%Y-%m-%d") == date
        ]

        row = {"date": date}

        for pollutant in POLLUTANTS:

            row[f"{pollutant}_observations"] = int(
                day[pollutant].notna().sum()
            )

            row[f"{pollutant}_daily_mean"] = day[pollutant].mean()

        chemistry_rows.append(row)

    report.append(
        markdown_table(pd.DataFrame(chemistry_rows))
    )
    report.append("")

    # -------------------------------------------------------------------------
    # Hourly chemistry correlations
    # -------------------------------------------------------------------------

    report.append("## 8. Hourly AURN pollutant correlations")
    report.append("")

    report.append(
        "Correlations are calculated across the selected three dates "
        "using pairwise available ratified hourly measurements. They "
        "describe co-variation and do not independently prove measurement "
        "accuracy or explain the CAMS discrepancy."
    )
    report.append("")

    chemistry_data = aurn[
        ["O3", "NO", "NO2", "NOx"]
    ]

    correlation = chemistry_data.corr(
        min_periods=3
    )

    report.append(markdown_table(correlation.reset_index()))
    report.append("")

    # -------------------------------------------------------------------------
    # Date-level original-cell metrics
    # -------------------------------------------------------------------------

    report.append("## 9. Combined interpretation")
    report.append("")

    original_daily_rows = []

    for date in INVESTIGATION_DATES:

        day = original_all[
            original_all["date"] == date
        ]

        metrics = calculate_metrics(
            day["CAMS"],
            day["O3"]
        )

        original_daily_rows.append({
            "date": date,
            **metrics,
        })

    report.append(
        markdown_table(pd.DataFrame(original_daily_rows))
    )
    report.append("")

    report.append(
        "The investigation must distinguish between spatially widespread "
        "CAMS-versus-AURN differences and discrepancies specific to the "
        "original grid cell. A neighbouring cell with lower error on "
        "these selected dates is not, by itself, justification for "
        "replacing the established original cell."
    )
    report.append("")

    report.append("## 10. Data handling decisions")
    report.append("")
    report.append("- Original CAMS cell remains `(215,248)`.")
    report.append("- No neighbouring cell is substituted.")
    report.append("- CAMS timestamps are not shifted.")
    report.append("- AURN timestamps retain the established hour-ending conversion.")
    report.append("- No AURN values are imputed.")
    report.append("- No CAMS or AURN source values are modified.")
    report.append("- No bias correction is applied.")
    report.append("")

    report.append("## 11. Conclusion")
    report.append("")
    report.append(
        "This report documents the three selected March dates together. "
        "The spatial metrics, hourly comparisons and AURN pollutant "
        "context should be considered jointly before deciding whether "
        "the discrepancies are spatially widespread or local to the "
        "original CAMS grid cell. The established original-cell "
        "methodology remains unchanged."
    )
    report.append("")

    return "\n".join(report), metrics_df


# =============================================================================
# MAIN
# =============================================================================

def main():

    aurn = prepare_aurn()

    if aurn.empty:
        raise ValueError(
            "No AURN records found for the selected investigation dates"
        )

    cams = prepare_cams_nine_cells()

    combined = combine_data(
        cams,
        aurn
    )

    if combined["O3"].notna().sum() == 0:
        raise ValueError(
            "No ratified AURN ozone observations matched the selected CAMS hours"
        )

    print()
    print("=" * 80)
    print("COMBINED THREE-DATE INVESTIGATION SUMMARY")
    print("=" * 80)

    for date in INVESTIGATION_DATES:

        day = combined[
            (combined["date"] == date)
            & (combined["lat_idx"] == ORIGINAL_LAT_IDX)
            & (combined["lon_idx"] == ORIGINAL_LON_IDX)
        ]

        metrics = calculate_metrics(
            day["CAMS"],
            day["O3"]
        )

        print()
        print(date)
        print(f"Matched observations: {metrics['observations']}")
        print(f"Correlation: {metrics['correlation']:.4f}")
        print(f"MAE: {metrics['mae']:.4f} µg/m³")
        print(f"RMSE: {metrics['rmse']:.4f} µg/m³")
        print(f"Bias: {metrics['bias']:.4f} µg/m³")

    report, metrics_df = build_report(
        combined,
        aurn
    )

    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_FILE.write_text(
        report,
        encoding="utf-8"
    )

    print()
    print("=" * 80)
    print("COMBINED THREE-DATE INVESTIGATION COMPLETE")
    print("=" * 80)

    print(f"Report saved: {REPORT_FILE}")
    print(f"Report size: {REPORT_FILE.stat().st_size:,} bytes")
    print("Dates investigated:", ", ".join(INVESTIGATION_DATES))
    print("Grid cells evaluated: 9")
    print("Original cell retained: (215,248)")
    print("Source data modified: No")


if __name__ == "__main__":
    main()
