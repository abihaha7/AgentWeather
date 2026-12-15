
import platform
from collections import namedtuple

# ============================================================
# WINDOWS COMPATIBILITY FIX
# Must run before importing NumPy, pandas, or xarray.
# Prevents the Windows WMI system-information call from hanging.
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
import sys
import re

import numpy as np
import pandas as pd
import xarray as xr


# ============================================================
# CONFIGURATION
# ============================================================

YEAR = 2023

MONTH_NAMES = {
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

EXPECTED_MONTHLY_METRICS = {
    4: {
        "observations": 716,
        "correlation": 0.7172,
        "mae": 13.3879,
        "rmse": 18.1160,
        "bias": -5.3719,
    },
    5: {
        "observations": 743,
        "correlation": 0.7178,
        "mae": 10.5473,
        "rmse": 13.8973,
        "bias": -0.1426,
    },
    6: {
        "observations": 720,
        "correlation": 0.8706,
        "mae": 11.2679,
        "rmse": 15.0402,
        "bias": -5.8577,
    },
    7: {
        "observations": 742,
        "correlation": 0.7724,
        "mae": 8.2658,
        "rmse": 10.6135,
        "bias": -1.1552,
    },
    8: {
        "observations": 717,
        "correlation": 0.7457479507507887,
        "mae": 10.040737357194121,
        "rmse": 13.79148505585872,
        "bias": -5.415522340230264,
    },
    9: {
        "observations": 719,
        "correlation": 0.8637175275427655,
        "mae": 13.316574242128418,
        "rmse": 17.432656309919846,
        "bias": -9.186103189256055,
    },
    10: {
        "observations": 727,
        "correlation": 0.7922268897606985,
        "mae": 10.790204693746432,
        "rmse": 14.069470273130351,
        "bias": -5.59318136863004,
    },
    11: {
        "observations": 120,
        "correlation": 0.8573758313618869,
        "mae": 7.241489866958618,
        "rmse": 9.406206924435045,
        "bias": 0.032054229624430296,
    },
    12: {
        "observations": 742,
        "correlation": 0.9065783873018272,
        "mae": 7.434069535941777,
        "rmse": 9.842819462870475,
        "bias": 1.1972123533395853,
    },
}

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

VARIABLE = "o3"

ORIGINAL_LAT_IDX = 215
ORIGINAL_LON_IDX = 248

LAT_INDICES = [214, 215, 216]
LON_INDICES = [247, 248, 249]

AURN_VALUE_COLUMN = 14
AURN_STATUS_COLUMN = 15

CHUNK_SIZE = 1024 * 1024


def get_month():
    if len(sys.argv) != 2:
        raise ValueError(
            "Provide exactly one month argument: "
            "4, 5, 6, 7, 8, 9, 10, 11, or 12."
        )

    try:
        month = int(sys.argv[1])
    except ValueError:
        raise ValueError(
            "Month must be an integer: "
            "4, 5, 6, 7, 8, 9, 10, 11, or 12."
        )

    if month not in MONTH_NAMES:
        raise ValueError(
            "Supported months are April (4), May (5), June (6), "
            "July (7), August (8), September (9), "
            "October (10), November (11), and December (12)."
        )

    return month


MONTH = get_month()
MONTH_NAME = MONTH_NAMES[MONTH]

EXPECTED_HOURS = (
    pd.Period(f"{YEAR}-{MONTH:02d}").days_in_month * 24
)

CAMS_FILE = Path(
    f"data/raw/cams_test/cams_o3_{YEAR}_{MONTH:02d}_ranged.nc"
)

REPORT_FILE = Path(
    f"reports/o3_{MONTH_NAME.lower()}{YEAR}_grid_neighbourhood.md"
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
    print(f"PREPARING {MONTH_NAME.upper()} {YEAR} AURN OZONE DATA", flush=True)
    print("=" * 80, flush=True)

    raw = pd.read_csv(AURN_FILE, skiprows=4)

    print(f"Raw AURN rows: {len(raw)}", flush=True)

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
        timestamps.notna().sum(),
        flush=True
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

    print(f"{MONTH_NAME} AURN records: {len(aurn)}", flush=True)

    aurn = aurn[
        (aurn["status"] == "R")
        & aurn["AURN_O3"].notna()
        & (aurn["AURN_O3"] >= 0)
    ].copy()

    print(
        f"Ratified {MONTH_NAME} AURN ozone observations:",
        len(aurn),
        flush=True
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
    print("Extracting NetCDF member in 1 MB chunks...", flush=True)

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

    return total_bytes


# ============================================================
# CAMS EXTRACTION
# ============================================================

def prepare_cams():
    print()
    print("=" * 80, flush=True)
    print(
        f"EXTRACTING {MONTH_NAME.upper()} {YEAR} "
        "CAMS OZONE NINE-CELL GRID",
        flush=True
    )
    print("=" * 80, flush=True)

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

        print("NetCDF member:", member, flush=True)

        with tempfile.TemporaryDirectory() as temp_dir:

            extracted = Path(temp_dir) / Path(member).name

            extract_netcdf_in_chunks(
                archive,
                member,
                extracted
            )

            print("Opening NetCDF dataset...", flush=True)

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

            print("NetCDF dataset opened successfully.", flush=True)

            try:
                if VARIABLE not in dataset:
                    raise KeyError(
                        f"CAMS variable '{VARIABLE}' not found."
                    )

                variable = dataset[VARIABLE]

                print("CAMS ozone shape:", variable.shape, flush=True)

                units = variable.attrs.get(
                    "units",
                    "not specified"
                )

                print("CAMS ozone units:", units, flush=True)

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

                time_coordinate = dataset[time_name]

                time_units = time_coordinate.attrs.get("units")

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
                        f"indices from 0 to {EXPECTED_HOURS - 1}."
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
                    month=MONTH,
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
                    periods=EXPECTED_HOURS,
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
                    f"CAMS {MONTH_NAME} timestamp continuity: PASS",
                    flush=True
                )

                print("Loading selected nine grid cells...", flush=True)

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
                    selected.shape[0],
                    flush=True
                )

                print(
                    "Nine-cell hourly values:",
                    selected.size,
                    flush=True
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
                    "51.5500, -0.1500",
                    flush=True
                )

                return cams

            finally:
                dataset.close()


# ============================================================
# NINE-CELL ANALYSIS
# ============================================================

def analyse_grid(cams, aurn):
    print()
    print("=" * 80, flush=True)
    print("MATCHING CAMS AND AURN", flush=True)
    print("=" * 80, flush=True)

    merged = cams.merge(
        aurn,
        on="timestamp",
        how="inner",
        validate="many_to_one"
    )

    print(
        "Ratified AURN observations:",
        len(aurn),
        flush=True
    )

    original_matches = merged[
        (merged["lat_idx"] == ORIGINAL_LAT_IDX)
        & (merged["lon_idx"] == ORIGINAL_LON_IDX)
    ].drop_duplicates("timestamp")

    print(
        "Matched original-cell observations:",
        len(original_matches),
        flush=True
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

def build_report(aurn, results, original, daily):

    report = []

    report.append(
        f"# {MONTH_NAME} {YEAR} Ozone: "
        "Nine-Cell Grid-Neighbourhood Analysis"
    )

    report.append("")
    report.append("## 1. Scope and methodology")
    report.append("")

    report.append(
        f"This analysis compares {MONTH_NAME} {YEAR} CAMS ozone "
        "with ratified AURN Bloomsbury observations at the original "
        "CAMS grid cell and its eight neighbouring cells."
    )

    report.append("")

    report.append(
        f"- CAMS source: {MONTH_NAME} {YEAR} validated reanalysis."
    )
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
        f"The nine-cell analysis documents the spatial sensitivity "
        f"of {MONTH_NAME} {YEAR} CAMS ozone comparison against "
        "ratified AURN Bloomsbury measurements. The original grid "
        "cell is retained for consistency with the established "
        "project methodology."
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

    print(f"Selected month: {MONTH_NAME} {YEAR}", flush=True)
    print(f"Expected CAMS hours: {EXPECTED_HOURS}", flush=True)
    print(f"CAMS file: {CAMS_FILE}", flush=True)
    print(f"Report file: {REPORT_FILE}", flush=True)

    aurn = prepare_aurn()

    cams = prepare_cams()

    merged, results, original = analyse_grid(
        cams,
        aurn
    )

    daily = calculate_daily_metrics(merged)

    print()
    print("=" * 80, flush=True)
    print(f"{MONTH_NAME.upper()} {YEAR} NINE-CELL RESULTS", flush=True)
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
        "correlation",
        "mae",
        "rmse",
        "bias",
    ]:
        print(f"{key}: {original[key]}", flush=True)

    print()
    print("DAILY ORIGINAL-CELL METRICS", flush=True)

    print(
        daily.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}"
        ),
        flush=True
    )

    expected = EXPECTED_MONTHLY_METRICS[MONTH]

    print()
    print("=" * 80, flush=True)
    print("CHECKING ORIGINAL CELL AGAINST MONTHLY VALIDATION", flush=True)
    print("=" * 80, flush=True)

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
            f"{'PASS' if passed else 'CHECK'}",
            flush=True
        )

    if not checks_passed:
        raise ValueError(
            f"Original-cell metrics do not match the established "
            f"{MONTH_NAME} monthly validation. Report was not generated."
        )

    report_path = build_report(
        aurn,
        results,
        original,
        daily
    )

    print()
    print("=" * 80, flush=True)
    print(f"{MONTH_NAME.upper()} {YEAR} NINE-CELL ANALYSIS COMPLETE", flush=True)
    print("=" * 80, flush=True)

    print(f"Report saved: {report_path}", flush=True)
    print(
        f"Report size: {report_path.stat().st_size:,} bytes",
        flush=True
    )
    print("Grid cells evaluated:", len(results), flush=True)
    print("Original cell retained: (215,248)", flush=True)
    print("Original-cell metric checks: ALL PASS", flush=True)
    print("Source data modified: No", flush=True)


if __name__ == "__main__":
    main()
