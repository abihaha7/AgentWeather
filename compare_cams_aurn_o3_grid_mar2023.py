
from pathlib import Path
from zipfile import ZipFile, is_zipfile
import tempfile
import platform

import numpy as np
import pandas as pd
import xarray as xr


# ============================================================
# CONFIGURATION
# ============================================================

YEAR = 2023
MONTH = 3

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

CAMS_FILE = Path(
    "data/raw/cams_test/cams_o3_2023_03_ranged.nc"
)

REPORT_FILE = Path(
    "reports/o3_mar2023_grid_neighbourhood.md"
)

VARIABLE = "o3"

ORIGINAL_LAT_IDX = 215
ORIGINAL_LON_IDX = 248

LAT_INDICES = [214, 215, 216]
LON_INDICES = [247, 248, 249]

EXPECTED_HOURS = 744

AURN_VALUE_COLUMN = 14
AURN_STATUS_COLUMN = 15

CHUNK_SIZE = 1024 * 1024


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
    print("=" * 80)
    print("PREPARING MARCH 2023 AURN OZONE DATA")
    print("=" * 80)

    raw = pd.read_csv(AURN_FILE, skiprows=4)

    print(f"Raw AURN rows: {len(raw)}")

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

    timestamps = (
        dates
        + pd.to_timedelta(hours, unit="h")
        - pd.Timedelta(hours=1)
    )

    timestamps = timestamps.dt.tz_localize("UTC")

    print(
        "Parsed AURN timestamps:",
        timestamps.notna().sum()
    )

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
        "AURN_O3": values,
        "status": statuses,
    })

    aurn = aurn[
        (aurn["timestamp"].dt.year == YEAR)
        & (aurn["timestamp"].dt.month == MONTH)
    ].copy()

    print(f"March AURN records: {len(aurn)}")

    aurn = aurn[
        (aurn["status"] == "R")
        & aurn["AURN_O3"].notna()
        & (aurn["AURN_O3"] >= 0)
    ].copy()

    print(
        "Ratified March AURN ozone observations:",
        len(aurn)
    )

    if aurn["timestamp"].duplicated().any():
        raise ValueError(
            "Duplicate AURN timestamps detected."
        )

    return aurn[
        ["timestamp", "AURN_O3"]
    ].sort_values("timestamp")


# ============================================================
# CHUNKED NETCDF EXTRACTION
# ============================================================

def extract_netcdf_in_chunks(archive, member, destination):
    print("Extracting NetCDF member in 1 MB chunks...")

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
        f"NetCDF extraction complete: {total_bytes:,} bytes"
    )

    return total_bytes


# ============================================================
# CAMS EXTRACTION
# ============================================================

def prepare_cams():
    print()
    print("=" * 80)
    print("EXTRACTING MARCH 2023 CAMS OZONE NINE-CELL GRID")
    print("=" * 80)

    if not CAMS_FILE.exists():
        raise FileNotFoundError(
            f"CAMS archive not found: {CAMS_FILE}"
        )

    if not is_zipfile(CAMS_FILE):
        raise ValueError(
            f"CAMS archive is not a valid ZIP file: {CAMS_FILE}"
        )

    with ZipFile(CAMS_FILE) as archive:

        members = [
            name for name in archive.namelist()
            if name.lower().endswith(".nc")
        ]

        if len(members) != 1:
            raise ValueError(
                f"Expected exactly one NetCDF member; found {members}"
            )

        member = members[0]

        print("NetCDF member:", member)

        with tempfile.TemporaryDirectory() as temp_dir:

            extracted = Path(temp_dir) / Path(member).name

            extract_netcdf_in_chunks(
                archive,
                member,
                extracted
            )

            if platform.system() == "Windows":
                dataset = xr.open_dataset(
                    extracted,
                    engine="h5netcdf",
                    decode_times=False
                )
            else:
                dataset = xr.open_dataset(
                    extracted,
                    decode_times=False
                )

            try:
                if VARIABLE not in dataset:
                    raise KeyError(
                        f"CAMS variable '{VARIABLE}' not found."
                    )

                variable = dataset[VARIABLE]

                print("CAMS ozone shape:", variable.shape)

                units = variable.attrs.get(
                    "units",
                    "not specified"
                )

                print("CAMS ozone units:", units)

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

                if not all([
                    time_name,
                    lat_name,
                    lon_name
                ]):
                    raise ValueError(
                        f"Unexpected CAMS dimensions: {variable.dims}"
                    )

                # Validate the actual CAMS time coordinate.

                time_coordinate = dataset[time_name]

                time_units = time_coordinate.attrs.get(
                    "units"
                )

                if not time_units:
                    raise ValueError(
                        "CAMS time coordinate has no units attribute."
                    )

                time_values = np.asarray(
                    time_coordinate.values
                )

                if len(time_values) != EXPECTED_HOURS:
                    raise ValueError(
                        f"Expected {EXPECTED_HOURS} CAMS hours, "
                        f"found {len(time_values)}"
                    )

                if not np.all(np.isfinite(time_values)):
                    raise ValueError(
                        "CAMS time coordinate contains non-finite values."
                    )

                if not np.array_equal(
                    time_values,
                    np.arange(EXPECTED_HOURS)
                ):
                    raise ValueError(
                        "CAMS time values are not continuous hourly "
                        "indices from 0 to 743."
                    )

                if "2023-3-1 00:00:00" not in time_units:
                    raise ValueError(
                        f"Unexpected CAMS time units: {time_units}"
                    )

                expected_timestamps = pd.date_range(
                    "2023-03-01 00:00:00",
                    periods=EXPECTED_HOURS,
                    freq="h",
                    tz="UTC"
                )

                print(
                    "CAMS timestamp range:",
                    expected_timestamps[0],
                    "to",
                    expected_timestamps[-1]
                )

                print(
                    "CAMS March timestamp continuity: PASS"
                )

                # Read only nine cells for all 744 hours.

                selected = variable.isel({
                    time_name: slice(0, EXPECTED_HOURS),
                    lat_name: LAT_INDICES,
                    lon_name: LON_INDICES,
                }).values

                expected_shape = (
                    EXPECTED_HOURS,
                    len(LAT_INDICES),
                    len(LON_INDICES)
                )

                if selected.shape != expected_shape:
                    raise ValueError(
                        f"Unexpected selected grid shape: "
                        f"{selected.shape}; expected {expected_shape}"
                    )

                print(
                    "Selected CAMS hours:",
                    selected.shape[0]
                )

                print(
                    "Nine-cell hourly values:",
                    selected.size
                )

                records = []

                for lat_position, lat_idx in enumerate(
                    LAT_INDICES
                ):
                    for lon_position, lon_idx in enumerate(
                        LON_INDICES
                    ):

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
                                "lat_idx": lat_idx,
                                "lon_idx": lon_idx,
                                "latitude": latitude,
                                "longitude": longitude,
                                "CAMS_O3": selected[
                                    hour_index,
                                    lat_position,
                                    lon_position
                                ],
                            })

                cams = pd.DataFrame(records)

                print(
                    "Original cell coordinates:",
                    "51.5500, -0.1500"
                )

                return cams

            finally:
                dataset.close()


# ============================================================
# NINE-CELL ANALYSIS
# ============================================================

def analyse_grid(cams, aurn):
    print()
    print("=" * 80)
    print("MATCHING CAMS AND AURN")
    print("=" * 80)

    merged = cams.merge(
        aurn,
        on="timestamp",
        how="inner",
        validate="many_to_one"
    )

    print(
        "Ratified AURN observations:",
        len(aurn)
    )

    original_matches = merged[
        (merged["lat_idx"] == ORIGINAL_LAT_IDX)
        & (merged["lon_idx"] == ORIGINAL_LON_IDX)
    ].drop_duplicates("timestamp")

    print(
        "Matched original-cell observations:",
        len(original_matches)
    )

    results = []

    for (lat_idx, lon_idx), group in merged.groupby(
        ["lat_idx", "lon_idx"]
    ):

        metrics = calculate_metrics(
            group["CAMS_O3"],
            group["AURN_O3"]
        )

        results.append({
            "lat_idx": lat_idx,
            "lon_idx": lon_idx,
            "latitude": group["latitude"].iloc[0],
            "longitude": group["longitude"].iloc[0],
            **metrics,
        })

    results = pd.DataFrame(results).sort_values(
        ["lat_idx", "lon_idx"]
    )

    if len(results) != 9:
        raise ValueError(
            f"Expected nine grid cells, found {len(results)}"
        )

    original_rows = results[
        (results["lat_idx"] == ORIGINAL_LAT_IDX)
        & (results["lon_idx"] == ORIGINAL_LON_IDX)
    ]

    if len(original_rows) != 1:
        raise ValueError(
            "Could not identify exactly one original grid cell."
        )

    original = original_rows.iloc[0]

    return merged, results, original


# ============================================================
# DAILY DIAGNOSTICS
# ============================================================

def calculate_daily_metrics(merged):
    original = merged[
        (merged["lat_idx"] == ORIGINAL_LAT_IDX)
        & (merged["lon_idx"] == ORIGINAL_LON_IDX)
    ].copy()

    original["date"] = (
        original["timestamp"].dt.strftime("%Y-%m-%d")
    )

    rows = []

    for date, group in original.groupby("date"):

        metrics = calculate_metrics(
            group["CAMS_O3"],
            group["AURN_O3"]
        )

        rows.append({
            "date": date,
            **metrics,
        })

    return pd.DataFrame(rows).sort_values("date")


# ============================================================
# REPORT HELPERS
# ============================================================

def markdown_table(dataframe):
    """
    Create a Markdown table without the optional tabulate package.
    Uses pandas and Python only.
    """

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
        "| "
        + " | ".join(str(column) for column in columns)
        + " |"
    )

    separator = (
        "| "
        + " | ".join(["---"] * len(columns))
        + " |"
    )

    rows = []

    for _, row in dataframe.iterrows():

        formatted = [
            format_value(row[column])
            for column in columns
        ]

        rows.append(
            "| " + " | ".join(formatted) + " |"
        )

    return "\n".join(
        [header, separator] + rows
    )


# ============================================================
# REPORT GENERATION
# ============================================================

def build_report(aurn, merged, results, original, daily):

    report = []

    report.append(
        "# March 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis"
    )

    report.append("")
    report.append("## 1. Scope and methodology")
    report.append("")

    report.append(
        "This analysis compares March 2023 CAMS ozone with ratified "
        "AURN Bloomsbury observations at the original CAMS grid cell "
        "and its eight neighbouring cells."
    )

    report.append("")

    report.append("- CAMS source: March 2023 validated reanalysis.")
    report.append("- CAMS variable: `o3`.")
    report.append("- CAMS units: µg/m³.")
    report.append("- Original cell: `(215,248)`.")
    report.append("- Neighbourhood: rows 214–216 and columns 247–249.")
    report.append("- AURN station: Bloomsbury, CLL2.")
    report.append("- AURN observations: ratified (`R`), numeric and nonnegative.")
    report.append("- Matching: exact UTC hour-start timestamps.")
    report.append("- No imputation, timestamp shifts or bias correction.")
    report.append("- NetCDF member extracted in 1 MB chunks.")
    report.append("- Only the nine selected grid cells were loaded.")

    report.append("")
    report.append("## 2. Source coverage and matching")
    report.append("")

    report.append(
        f"- CAMS hourly records: {EXPECTED_HOURS}"
    )

    report.append(
        f"- Ratified AURN observations: {len(aurn)}"
    )

    report.append(
        f"- Original-cell matched observations: "
        f"{int(original['observations'])}"
    )

    report.append(
        f"- Original-cell coverage: "
        f"{original['observations'] / EXPECTED_HOURS * 100:.2f}%"
    )

    report.append("")
    report.append("## 3. Nine-cell comparison metrics")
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
                    "correlation",
                    "mae",
                    "rmse",
                    "bias",
                ]
            ]
        )
    )

    report.append("")
    report.append("## 4. Original-cell daily diagnostics")
    report.append("")

    report.append(markdown_table(daily))

    report.append("")
    report.append("## 5. Original-cell monthly summary")
    report.append("")

    report.append(
        markdown_table(
            pd.DataFrame([{
                "observations": original["observations"],
                "correlation": original["correlation"],
                "mae": original["mae"],
                "rmse": original["rmse"],
                "bias": original["bias"],
            }])
        )
    )

    report.append("")
    report.append("## 6. Interpretation")
    report.append("")

    best_rmse = results.loc[
        results["rmse"].idxmin()
    ]

    best_mae = results.loc[
        results["mae"].idxmin()
    ]

    report.append(
        f"- Lowest RMSE: cell "
        f"({int(best_rmse['lat_idx'])},"
        f"{int(best_rmse['lon_idx'])}), "
        f"{best_rmse['rmse']:.4f} µg/m³."
    )

    report.append(
        f"- Lowest MAE: cell "
        f"({int(best_mae['lat_idx'])},"
        f"{int(best_mae['lon_idx'])}), "
        f"{best_mae['mae']:.4f} µg/m³."
    )

    report.append(
        "- Neighbouring-cell metrics are diagnostic only; "
        "they do not justify replacing the established original cell."
    )

    report.append("")
    report.append("## 7. Data handling decisions")
    report.append("")

    report.append("- Original CAMS cell remains `(215,248)`.")
    report.append("- No neighbouring cell is substituted.")
    report.append("- CAMS timestamps are unchanged.")
    report.append("- AURN timestamps retain the established conversion.")
    report.append("- No values are imputed or modified.")
    report.append("- No bias correction is applied.")

    report.append("")
    report.append("## 8. Conclusion")
    report.append("")

    report.append(
        "The nine-cell analysis documents the spatial sensitivity of "
        "March 2023 CAMS ozone comparison against ratified AURN Bloomsbury "
        "measurements. The original grid cell is retained for consistency "
        "with the established project methodology."
    )

    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_FILE.write_text(
        "\n".join(report) + "\n",
        encoding="utf-8"
    )

    return REPORT_FILE


# ============================================================
# MAIN
# ============================================================

def main():

    aurn = prepare_aurn()

    cams = prepare_cams()

    merged, results, original = analyse_grid(
        cams,
        aurn
    )

    daily = calculate_daily_metrics(merged)

    print()
    print("=" * 80)
    print("MARCH 2023 NINE-CELL RESULTS")
    print("=" * 80)

    print(
        results.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}"
        )
    )

    print()
    print("ORIGINAL CELL (215,248)")

    for key in [
        "observations",
        "correlation",
        "mae",
        "rmse",
        "bias",
    ]:
        print(f"{key}: {original[key]}")

    print()
    print("DAILY ORIGINAL-CELL METRICS")

    print(
        daily.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}"
        )
    )

    expected = {
        "observations": 744,
        "correlation": 0.7686,
        "mae": 10.0127,
        "rmse": 13.4847,
        "bias": 0.4233,
    }

    print()
    print("=" * 80)
    print("CHECKING ORIGINAL CELL AGAINST MONTHLY VALIDATION")
    print("=" * 80)

    checks_passed = True

    for key, expected_value in expected.items():

        actual = original[key]

        if key == "observations":
            passed = int(actual) == expected_value
        else:
            passed = np.isclose(
                actual,
                expected_value,
                atol=0.0002
            )

        if not passed:
            checks_passed = False

        print(
            f"{key}: actual={actual}, "
            f"expected={expected_value}, "
            f"{'PASS' if passed else 'CHECK'}"
        )

    if not checks_passed:
        raise ValueError(
            "Original-cell metrics do not match the established "
            "March monthly validation. Report was not generated."
        )

    report_path = build_report(
        aurn,
        merged,
        results,
        original,
        daily
    )

    print()
    print("=" * 80)
    print("MARCH 2023 NINE-CELL ANALYSIS COMPLETE")
    print("=" * 80)

    print(f"Report saved: {report_path}")

    print(
        f"Report size: {report_path.stat().st_size:,} bytes"
    )

    print("Grid cells evaluated:", len(results))
    print("Original cell retained: (215,248)")
    print("Original-cell metric checks: ALL PASS")
    print("Source data modified: No")


if __name__ == "__main__":
    main()
