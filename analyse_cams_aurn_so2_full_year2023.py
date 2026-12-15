
import platform
from collections import namedtuple

# ============================================================
# WINDOWS COMPATIBILITY FIX
# Must run before importing NumPy, pandas, or xarray.
# ============================================================

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

# ============================================================
# IMPORTS
# ============================================================

from pathlib import Path
from zipfile import ZipFile, is_zipfile
import tempfile
import re

import numpy as np
import pandas as pd
import xarray as xr


# ============================================================
# CONFIGURATION
# ============================================================

YEAR = 2023

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

CAMS_DIRECTORY = Path("data/raw/cams_test")

OUTPUT_HOURLY = Path(
    "data/processed/cams_aurn_so2_grid_annual2023_hourly.csv"
)

OUTPUT_METRICS = Path(
    "data/processed/cams_aurn_so2_grid_annual2023_metrics.csv"
)

OUTPUT_DAILY = Path(
    "data/processed/cams_aurn_so2_grid_annual2023_daily_original.csv"
)

OUTPUT_REPORT = Path(
    "reports/so2_full_year_pooled_grid_analysis_2023.md"
)

VARIABLE = "so2"

ORIGINAL_LAT_IDX = 215
ORIGINAL_LON_IDX = 248

LAT_INDICES = [214, 215, 216]
LON_INDICES = [247, 248, 249]

AURN_VALUE_COLUMN = 20
AURN_STATUS_COLUMN = 21

CHUNK_SIZE = 1024 * 1024

EXPECTED_HOURS = 8760

MONTH_NAMES = {
    1: "January",
    2: "February",
    3: "March",
    4: "April",
    5: "May",
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
    11: "November",
    12: "December",
}


# ============================================================
# SAFETY CHECKS
# ============================================================

def check_inputs_and_outputs():

    if not AURN_FILE.exists():
        raise FileNotFoundError(AURN_FILE)

    for month in range(1, 13):
        path = CAMS_DIRECTORY / (
            f"cams_so2_{YEAR}_{month:02d}_ranged.nc"
        )

        if not path.exists():
            raise FileNotFoundError(
                f"Missing CAMS archive: {path}"
            )

    outputs = [
        OUTPUT_HOURLY,
        OUTPUT_METRICS,
        OUTPUT_DAILY,
        OUTPUT_REPORT,
    ]

    existing = [str(path) for path in outputs if path.exists()]

    if existing:
        raise FileExistsError(
            "Refusing to overwrite existing outputs:\n"
            + "\n".join(existing)
        )


# ============================================================
# METRICS
# ============================================================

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

    correlation = (
        np.corrcoef(cams, aurn)[0, 1]
        if len(cams) > 1
        and np.std(cams) > 0
        and np.std(aurn) > 0
        else np.nan
    )

    return {
        "observations": len(cams),
        "correlation": correlation,
        "mae": np.mean(np.abs(errors)),
        "rmse": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors),
    }


# ============================================================
# AURN PREPARATION
# ============================================================

def prepare_aurn():

    print("=" * 80, flush=True)
    print("PREPARING FULL-YEAR AURN SULPHUR DIOXIDE DATA", flush=True)
    print("=" * 80, flush=True)

    raw = pd.read_csv(AURN_FILE, skiprows=4)

    print("Raw AURN rows:", len(raw), flush=True)

    date_text = raw.iloc[:, 0].astype(str).str.strip()
    time_text = raw.iloc[:, 1].astype(str).str.strip()

    dates = pd.to_datetime(
        date_text,
        format="%d-%m-%Y",
        errors="coerce"
    )

    hours = pd.to_numeric(
        time_text.str.extract(
            r"^(\d{1,2}):\d{2}$",
            expand=False
        ),
        errors="coerce"
    )

    # AURN source records are hour-ending.
    # Convert to UTC hour-start exactly as in monthly validation.

    timestamps = (
        dates
        + pd.to_timedelta(hours, unit="h")
        - pd.Timedelta(hours=1)
    )

    timestamps = timestamps.dt.tz_localize("UTC")

    values = pd.to_numeric(
        raw.iloc[:, AURN_VALUE_COLUMN],
        errors="coerce"
    )

    statuses = (
        raw.iloc[:, AURN_STATUS_COLUMN]
        .astype(str)
        .str.strip()
    )

    aurn = pd.DataFrame({
        "timestamp": timestamps,
        "AURN_SO2": values,
        "status": statuses,
    })

    aurn = aurn[
        aurn["timestamp"].notna()
        & (aurn["timestamp"].dt.year == YEAR)
    ].copy()

    print(
        "Parsed annual AURN records:",
        len(aurn),
        flush=True
    )

    ratified = aurn[
        (aurn["status"] == "R")
        & aurn["AURN_SO2"].notna()
        & (aurn["AURN_SO2"] >= 0)
    ].copy()

    if ratified["timestamp"].duplicated().any():
        duplicates = ratified[
            ratified["timestamp"].duplicated(keep=False)
        ]

        raise ValueError(
            "Duplicate ratified AURN timestamps detected:\n"
            + duplicates.to_string(index=False)
        )

    ratified = ratified[
        ["timestamp", "AURN_SO2"]
    ].sort_values("timestamp")

    print(
        "Ratified usable annual AURN observations:",
        len(ratified),
        flush=True
    )

    return ratified


# ============================================================
# CHUNKED NETCDF EXTRACTION
# ============================================================

def extract_netcdf_in_chunks(archive, member, destination):

    print(
        "Extracting NetCDF member in 1 MB chunks...",
        flush=True
    )

    total_bytes = 0

    with archive.open(member) as source:
        with open(destination, "wb") as output:

            while True:
                chunk = source.read(CHUNK_SIZE)

                if not chunk:
                    break

                output.write(chunk)
                total_bytes += len(chunk)

    print(
        f"NetCDF extraction complete: {total_bytes:,} bytes",
        flush=True
    )


# ============================================================
# MONTHLY CAMS EXTRACTION
# ============================================================

def prepare_month_cams(month):

    month_name = MONTH_NAMES[month]

    cams_file = CAMS_DIRECTORY / (
        f"cams_so2_{YEAR}_{month:02d}_ranged.nc"
    )

    expected_hours = (
        pd.Period(f"{YEAR}-{month:02d}").days_in_month * 24
    )

    print()
    print("=" * 80, flush=True)
    print(
        f"PROCESSING CAMS SO2: {month_name.upper()} {YEAR}",
        flush=True
    )
    print("Archive:", cams_file, flush=True)
    print("Expected hours:", expected_hours, flush=True)
    print("=" * 80, flush=True)

    if not is_zipfile(cams_file):
        raise ValueError(
            f"Archive is not a valid ZIP file: {cams_file}"
        )

    with ZipFile(cams_file) as archive:

        members = [
            name for name in archive.namelist()
            if name.lower().endswith(".nc")
        ]

        if len(members) != 1:
            raise ValueError(
                f"Expected exactly one NetCDF member; found {members}"
            )

        member = members[0]

        print("NetCDF member:", member, flush=True)

        with tempfile.TemporaryDirectory() as temp_dir:

            extracted = Path(temp_dir) / Path(member).name

            extract_netcdf_in_chunks(
                archive,
                member,
                extracted
            )

            print("Opening NetCDF dataset...", flush=True)

            dataset = xr.open_dataset(
                extracted,
                engine="h5netcdf",
                decode_times=False
            )

            print(
                "NetCDF dataset opened successfully.",
                flush=True
            )

            try:

                if VARIABLE not in dataset:
                    raise KeyError(
                        f"CAMS variable '{VARIABLE}' not found."
                    )

                variable = dataset[VARIABLE]

                print(
                    "CAMS variable shape:",
                    variable.shape,
                    flush=True
                )

                print(
                    "CAMS units:",
                    variable.attrs.get("units", "not specified"),
                    flush=True
                )

                time_name = next(
                    (
                        name for name in variable.dims
                        if "time" in name.lower()
                    ),
                    None
                )

                lat_name = next(
                    (
                        name for name in variable.dims
                        if "lat" in name.lower()
                    ),
                    None
                )

                lon_name = next(
                    (
                        name for name in variable.dims
                        if "lon" in name.lower()
                    ),
                    None
                )

                if not all([time_name, lat_name, lon_name]):
                    raise ValueError(
                        f"Unexpected CAMS dimensions: {variable.dims}"
                    )

                time_coordinate = dataset[time_name]

                time_units = time_coordinate.attrs.get("units")

                if not time_units:
                    raise ValueError(
                        "CAMS time coordinate has no units attribute."
                    )

                time_values = np.asarray(
                    time_coordinate.values
                )

                if len(time_values) != expected_hours:
                    raise ValueError(
                        f"Expected {expected_hours} CAMS hours; "
                        f"found {len(time_values)}"
                    )

                if not np.all(np.isfinite(time_values)):
                    raise ValueError(
                        "CAMS time coordinate contains non-finite values."
                    )

                if not np.array_equal(
                    time_values,
                    np.arange(expected_hours)
                ):
                    raise ValueError(
                        "CAMS time values are not continuous hourly "
                        "indices from zero."
                    )

                match = re.search(
                    r"since\s+(.+)$",
                    time_units,
                    flags=re.IGNORECASE
                )

                if not match:
                    raise ValueError(
                        f"Could not parse CAMS time units: {time_units}"
                    )

                actual_origin = pd.to_datetime(
                    match.group(1).strip(),
                    errors="coerce"
                )

                expected_start = pd.Timestamp(
                    year=YEAR,
                    month=month,
                    day=1
                )

                if pd.isna(actual_origin):
                    raise ValueError(
                        f"Could not parse CAMS time origin: {time_units}"
                    )

                if actual_origin.tzinfo is not None:
                    actual_origin = actual_origin.tz_localize(None)

                if actual_origin != expected_start:
                    raise ValueError(
                        f"Unexpected CAMS time origin: {actual_origin}; "
                        f"expected {expected_start}"
                    )

                expected_timestamps = pd.date_range(
                    expected_start,
                    periods=expected_hours,
                    freq="h",
                    tz="UTC"
                )

                print(
                    "CAMS timestamp range:",
                    expected_timestamps[0],
                    "to",
                    expected_timestamps[-1],
                    flush=True
                )

                print(
                    "CAMS hourly continuity: PASS",
                    flush=True
                )

                # Transpose explicitly to ensure time, latitude,
                # longitude order before extracting the nine cells.

                selected = variable.transpose(
                    time_name,
                    lat_name,
                    lon_name
                ).isel({
                    time_name: slice(0, expected_hours),
                    lat_name: LAT_INDICES,
                    lon_name: LON_INDICES,
                }).values

                expected_shape = (
                    expected_hours,
                    3,
                    3
                )

                if selected.shape != expected_shape:
                    raise ValueError(
                        f"Unexpected selected grid shape: "
                        f"{selected.shape}; expected {expected_shape}"
                    )

                print(
                    "Selected nine-cell values:",
                    selected.shape,
                    flush=True
                )

                records = []

                for lat_position, lat_idx in enumerate(LAT_INDICES):

                    for lon_position, lon_idx in enumerate(LON_INDICES):

                        latitude = 51.55 + (
                            lat_idx - ORIGINAL_LAT_IDX
                        ) * 0.1

                        longitude = -0.15 + (
                            lon_idx - ORIGINAL_LON_IDX
                        ) * 0.1

                        for hour_index, timestamp in enumerate(
                            expected_timestamps
                        ):

                            records.append({
                                "timestamp": timestamp,
                                "year": YEAR,
                                "month": month,
                                "lat_idx": lat_idx,
                                "lon_idx": lon_idx,
                                "latitude": latitude,
                                "longitude": longitude,
                                "CAMS_SO2": selected[
                                    hour_index,
                                    lat_position,
                                    lon_position
                                ],
                            })

                cams = pd.DataFrame(records)

                print(
                    f"{month_name} CAMS extraction complete: "
                    f"{len(cams):,} grid-hour rows",
                    flush=True
                )

                return cams

            finally:
                dataset.close()


# ============================================================
# FULL-YEAR GRID ANALYSIS
# ============================================================

def analyse_full_year(cams, aurn):

    print()
    print("=" * 80, flush=True)
    print("MATCHING FULL-YEAR CAMS AND AURN", flush=True)
    print("=" * 80, flush=True)

    merged = cams.merge(
        aurn,
        on="timestamp",
        how="inner",
        validate="many_to_one"
    )

    print(
        "Matched grid-hour rows:",
        len(merged),
        flush=True
    )

    original = merged[
        (merged["lat_idx"] == ORIGINAL_LAT_IDX)
        & (merged["lon_idx"] == ORIGINAL_LON_IDX)
    ].copy()

    print()
    print("MONTHLY ORIGINAL-CELL EXACT TIMESTAMP CROSS-CHECK", flush=True)

    for month in range(1, 13):
        month_name = MONTH_NAMES[month].lower()
        validation_path = Path("data/processed") / (
            f"cams_aurn_so2_validation_{month_name}2023.csv"
        )

        if not validation_path.is_file():
            raise FileNotFoundError(
                f"Required monthly validation file is missing: {validation_path}"
            )

        validation = pd.read_csv(validation_path)
        if "timestamp" not in validation.columns:
            raise ValueError(
                f"Missing timestamp column in {validation_path}"
            )

        validation_times = pd.to_datetime(
            validation["timestamp"], utc=True, errors="coerce"
        )
        if validation_times.isna().any():
            raise ValueError(
                f"Invalid timestamps in {validation_path}"
            )

        expected_set = set(validation_times)
        actual_set = set(
            original.loc[original["month"] == month, "timestamp"]
        )

        if expected_set != actual_set:
            raise ValueError(
                f"Exact timestamp mismatch for {MONTH_NAMES[month]} 2023: "
                f"monthly validation={len(expected_set)}, "
                f"annual original cell={len(actual_set)}. "
                "No annual outputs have been written."
            )

        print(
            f"{MONTH_NAMES[month]:10s} "
            f"matched={len(actual_set):4d} "
            "exact timestamp set: PASS",
            flush=True
        )

    print("All 12 monthly exact timestamp checks: PASS", flush=True)

    # Calculate pooled annual metrics independently for each cell.

    rows = []

    for (lat_idx, lon_idx), group in merged.groupby(
        ["lat_idx", "lon_idx"]
    ):

        metrics = calculate_metrics(
            group["CAMS_SO2"],
            group["AURN_SO2"]
        )

        rows.append({
            "lat_idx": int(lat_idx),
            "lon_idx": int(lon_idx),
            "latitude": float(group["latitude"].iloc[0]),
            "longitude": float(group["longitude"].iloc[0]),
            "coverage_percent": (
                metrics["observations"] / EXPECTED_HOURS * 100
            ),
            **metrics,
        })

    results = pd.DataFrame(rows).sort_values(
        ["lat_idx", "lon_idx"]
    )

    if len(results) != 9:
        raise ValueError(
            f"Expected nine grid cells; found {len(results)}"
        )

    original_result = results[
        (results["lat_idx"] == ORIGINAL_LAT_IDX)
        & (results["lon_idx"] == ORIGINAL_LON_IDX)
    ]

    if len(original_result) != 1:
        raise ValueError(
            "Could not identify exactly one original grid cell."
        )

    # Daily original-cell diagnostics.

    original["date"] = (
        original["timestamp"].dt.strftime("%Y-%m-%d")
    )

    daily_rows = []

    for date, group in original.groupby("date"):

        metrics = calculate_metrics(
            group["CAMS_SO2"],
            group["AURN_SO2"]
        )

        daily_rows.append({
            "date": date,
            **metrics,
        })

    daily = pd.DataFrame(daily_rows).sort_values("date")

    return merged, results, original_result.iloc[0], daily


# ============================================================
# REPORT HELPERS
# ============================================================

def markdown_table(dataframe):

    columns = list(dataframe.columns)

    def format_value(value):

        if pd.isna(value):
            return ""

        if isinstance(value, (float, np.floating)):
            return f"{value:.4f}"

        if isinstance(value, (int, np.integer)):
            return str(value)

        return str(value).replace("|", "\\|").replace("\n", " ")

    header = (
        "| " + " | ".join(str(column) for column in columns) + " |"
    )

    separator = (
        "| " + " | ".join(["---"] * len(columns)) + " |"
    )

    rows = []

    for _, row in dataframe.iterrows():

        formatted = [
            format_value(row[column])
            for column in columns
        ]

        rows.append("| " + " | ".join(formatted) + " |")

    return "\n".join([header, separator] + rows)


# ============================================================
# ANNUAL REPORT
# ============================================================

def build_report(aurn, results, original, daily):

    monthly_rows = []

    for month in range(1, 13):

        month_data = results  # Annual results remain unchanged.

        validation_path = Path("data/processed") / (
            f"cams_aurn_so2_validation_{MONTH_NAMES[month].lower()}2023.csv"
        )
        matched = len(pd.read_csv(validation_path))

        expected = (
            pd.Period(f"{YEAR}-{month:02d}").days_in_month * 24
        )

        monthly_rows.append({
            "month": MONTH_NAMES[month],
            "expected_hours": expected,
            "matched_original_cell": matched,
            "coverage_percent": matched / expected * 100,
        })

    monthly_coverage = pd.DataFrame(monthly_rows)

    best_rmse = results.loc[results["rmse"].idxmin()]
    best_mae = results.loc[results["mae"].idxmin()]

    report = []

    report.append(
        "# Full-Year 2023 Sulphur dioxide: Nine-Cell Grid-Neighbourhood Analysis"
    )

    report.append("")
    report.append("## 1. Scope and methodology")
    report.append("")

    report.append(
        "This analysis pools hourly CAMS sulphur dioxide and ratified AURN "
        "Bloomsbury observations across January–December 2023. "
        "All nine cells in the established 3×3 CAMS neighbourhood "
        "are evaluated independently."
    )

    report.append("")
    report.append("- CAMS variable: `so2`.")
    report.append("- CAMS units: µg/m³.")
    report.append("- Original reference cell: `(215,248)`.")
    report.append("- Neighbourhood: rows 214–216 and columns 247–249.")
    report.append("- AURN station: Bloomsbury, CLL2.")
    report.append("- AURN filter: ratified (`R`), numeric, nonnegative.")
    report.append("- Matching: exact UTC hour-start timestamps.")
    report.append("- AURN source hour-ending timestamps are shifted back exactly one hour.")
    report.append("- CAMS timestamps are not shifted.")
    report.append("- No imputation or bias correction.")
    report.append("- Annual metrics are calculated from pooled hourly observations.")
    report.append("- No monthly metric averaging is used.")

    report.append("")
    report.append("## 2. Annual source coverage")
    report.append("")

    report.append(f"- Expected CAMS hours: {EXPECTED_HOURS:,}.")
    report.append(f"- Ratified usable AURN observations: {len(aurn):,}.")
    report.append(
        f"- Original-cell matched observations: "
        f"{int(original['observations']):,}."
    )
    report.append(
        f"- Original-cell annual coverage: "
        f"{original['coverage_percent']:.2f}%."
    )

    report.append("")
    report.append("### Monthly original-cell coverage")
    report.append("")
    report.append(markdown_table(monthly_coverage))

    report.append("")
    report.append("## 3. Pooled annual nine-cell metrics")
    report.append("")

    report.append(
        markdown_table(
            results[
                [
                    "lat_idx",
                    "lon_idx",
                    "latitude",
                    "longitude",
                    "observations",
                    "coverage_percent",
                    "correlation",
                    "mae",
                    "rmse",
                    "bias",
                ]
            ]
        )
    )

    report.append("")
    report.append("## 4. Original-cell annual metrics")
    report.append("")

    report.append(
        markdown_table(
            pd.DataFrame([{
                "observations": original["observations"],
                "coverage_percent": original["coverage_percent"],
                "correlation": original["correlation"],
                "mae": original["mae"],
                "rmse": original["rmse"],
                "bias": original["bias"],
            }])
        )
    )

    report.append("")
    report.append("## 5. Original-cell daily diagnostics")
    report.append("")

    report.append(
        "Daily metrics are supplementary diagnostics. "
        "They are not averaged to obtain the annual metrics."
    )

    report.append("")
    report.append(
        f"- Days represented: {len(daily)}."
    )
    report.append(
        f"- Days in 2023: 365."
    )

    report.append("")
    report.append("## 6. Spatial sensitivity")
    report.append("")

    report.append(
        f"- Lowest annual RMSE: cell "
        f"({int(best_rmse['lat_idx'])},"
        f"{int(best_rmse['lon_idx'])}), "
        f"{best_rmse['rmse']:.4f} µg/m³."
    )

    report.append(
        f"- Lowest annual MAE: cell "
        f"({int(best_mae['lat_idx'])},"
        f"{int(best_mae['lon_idx'])}), "
        f"{best_mae['mae']:.4f} µg/m³."
    )

    report.append(
        "- Neighbouring-cell results are sensitivity diagnostics only. "
        "The original cell remains the official reference."
    )

    report.append("")
    report.append("## 7. Data quality and interpretation")
    report.append("")

    report.append(
        "- All 12 monthly original-cell match counts were checked "
        "against the existing monthly validation CSV record counts."
    )

    report.append(
        "- The annual original-cell matched count is the sum of "
        "the monthly matched observations."
    )

    report.append(
        "- Missing or unratified AURN observations were not imputed."
    )

    report.append(
        "- Monthly coverage differences are retained as observed; "
        "missing or unratified observations are not imputed."
    )

    report.append(
        "- Correlation, MAE, RMSE and bias are pooled from hourly "
        "records separately for each grid cell."
    )

    report.append("")
    report.append("## 8. Conclusion")
    report.append("")

    report.append(
        "This report provides a full-year 2023 comparison of CAMS "
        "sulphur dioxide against ratified AURN Bloomsbury observations across "
        "the established nine-cell neighbourhood. The original "
        "CAMS cell `(215,248)` remains the official reference; "
        "neighbouring cells are retained for spatial sensitivity "
        "analysis and are not substituted."
    )

    return "\n".join(report) + "\n"


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 80, flush=True)
    print("FULL-YEAR 2023 CAMS/AURN SO2 GRID ANALYSIS", flush=True)
    print("=" * 80, flush=True)

    check_inputs_and_outputs()

    aurn = prepare_aurn()

    monthly_frames = []

    for month in range(1, 13):

        month_cams = prepare_month_cams(month)

        monthly_frames.append(month_cams)

        del month_cams

    cams = pd.concat(
        monthly_frames,
        ignore_index=True
    )

    del monthly_frames

    print()
    print(
        "Total CAMS grid-hour rows:",
        f"{len(cams):,}",
        flush=True
    )

    if len(cams) != EXPECTED_HOURS * 9:
        raise ValueError(
            f"Expected {EXPECTED_HOURS * 9:,} CAMS grid-hour rows; "
            f"found {len(cams):,}"
        )

    merged, results, original, daily = analyse_full_year(
        cams,
        aurn
    )

    report = build_report(
        aurn,
        results,
        original,
        daily
    )

    # Final safety check before writing any output.

    outputs = [
        OUTPUT_HOURLY,
        OUTPUT_METRICS,
        OUTPUT_DAILY,
        OUTPUT_REPORT,
    ]

    existing = [str(path) for path in outputs if path.exists()]

    if existing:
        raise FileExistsError(
            "Output appeared during processing; refusing to overwrite:\n"
            + "\n".join(existing)
        )

    for path in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)

    print()
    print("=" * 80, flush=True)
    print("ANNUAL NINE-CELL METRICS", flush=True)
    print("=" * 80, flush=True)

    print(
        results.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}"
        ),
        flush=True
    )

    print()
    print("ORIGINAL CELL (215,248)", flush=True)

    for key in [
        "observations",
        "coverage_percent",
        "correlation",
        "mae",
        "rmse",
        "bias",
    ]:
        print(f"{key}: {original[key]}", flush=True)

    # Write outputs only after all validations pass.

    merged.to_csv(OUTPUT_HOURLY, index=False)
    results.to_csv(OUTPUT_METRICS, index=False)
    daily.to_csv(OUTPUT_DAILY, index=False)
    OUTPUT_REPORT.write_text(report, encoding="utf-8")

    print()
    print("=" * 80, flush=True)
    print("ANNUAL SO2 ANALYSIS COMPLETED", flush=True)
    print("=" * 80, flush=True)

    for path in outputs:
        print(f"Created: {path}", flush=True)


if __name__ == "__main__":
    main()
