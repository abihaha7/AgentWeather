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

from pathlib import Path
import calendar
import os
import tempfile
import zipfile
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import numpy as np
import pandas as pd
import xarray as xr


YEAR = 2023
LAT_IDX = 215
LON_IDX = 248
AURN_FILE = Path("data/raw/uk_air_historical/CLL2_2023_hourly_site.csv")
OUTPUT_DIR = Path("data/processed")


def metrics(frame, predicted, observed):
    cams = frame[predicted].to_numpy(dtype=float)
    aurn = frame[observed].to_numpy(dtype=float)
    errors = cams - aurn
    correlation = (
        np.corrcoef(cams, aurn)[0, 1]
        if len(frame) >= 2 and np.std(cams) > 0 and np.std(aurn) > 0
        else np.nan
    )
    return {
        "matched_records": len(frame),
        "correlation": correlation,
        "mae": np.mean(np.abs(errors)),
        "rmse": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors),
    }


def prepare_aurn(month, value_col, status_col):
    raw = pd.read_csv(AURN_FILE, skiprows=4)
    date_text = raw.iloc[:, 0].astype(str).str.strip()
    time_text = raw.iloc[:, 1].astype(str).str.strip()
    midnight_24 = time_text.isin(["24:00", "24:00:00"])
    normalized = time_text.mask(midnight_24, "00:00")
    parsed = pd.to_datetime(
        date_text + " " + normalized,
        format="%d-%m-%Y %H:%M",
        errors="coerce",
    )
    parsed.loc[midnight_24] += pd.Timedelta(days=1)
    timestamps = (parsed - pd.Timedelta(hours=1)).dt.tz_localize("UTC")
    values = pd.to_numeric(raw.iloc[:, value_col], errors="coerce")
    statuses = raw.iloc[:, status_col].astype(str).str.strip().str.upper()
    frame = pd.DataFrame({
        "timestamp": timestamps,
        "AURN": values,
        "status": statuses,
    })
    frame = frame[
        (frame["timestamp"].dt.year == YEAR)
        & (frame["timestamp"].dt.month == month)
        & (frame["status"] == "R")
        & frame["AURN"].notna()
        & (frame["AURN"] >= 0)
    ].copy()
    if frame["timestamp"].duplicated().any():
        raise ValueError("Duplicate ratified AURN timestamps detected")
    return frame[["timestamp", "AURN"]].sort_values("timestamp")


def open_cams(path, variable, month):
    if not path.exists():
        raise FileNotFoundError(path)
    print(f"Reading CAMS archive: {path}", flush=True)
    with tempfile.TemporaryDirectory() as temp_dir:
        extracted = path
        if zipfile.is_zipfile(path):
            print("CAMS archive type: ZIP", flush=True)
            with zipfile.ZipFile(path) as archive:
                if archive.testzip() is not None:
                    raise ValueError("CAMS ZIP integrity check failed")
                nc_members = [
                    name for name in archive.namelist()
                    if name.lower().endswith(".nc")
                ]
                if len(nc_members) != 1:
                    raise ValueError(
                        f"Expected one NetCDF member, found {nc_members}"
                    )
                print(f"CAMS NetCDF member: {nc_members[0]}", flush=True)
                extracted = archive.extract(nc_members[0], temp_dir)
                print("CAMS NetCDF extracted", flush=True)
        else:
            print("CAMS archive type: direct NetCDF", flush=True)
        print("Opening CAMS NetCDF with xarray/h5netcdf", flush=True)
        with xr.open_dataset(
            extracted,
            engine="h5netcdf",
            decode_times=False,
        ) as dataset:
            if variable not in dataset.data_vars:
                raise KeyError(
                    f"CAMS variable '{variable}' not found; "
                    f"available: {list(dataset.data_vars)}"
                )
            var = dataset[variable]
            print(
                f"CAMS {variable} units:",
                var.attrs.get("units", "not specified"),
                flush=True,
            )
            lat_name = next(
                (name for name in var.dims if name.lower() in ("lat", "latitude")),
                None,
            )
            lon_name = next(
                (name for name in var.dims if name.lower() in ("lon", "longitude")),
                None,
            )
            time_name = next(
                (name for name in var.dims if "time" in name.lower()),
                None,
            )
            if lat_name is None or lon_name is None or time_name is None:
                raise ValueError(f"Unexpected CAMS dimensions: {var.dims}")

            cell = var.isel({lat_name: LAT_IDX, lon_name: LON_IDX})
            values = np.asarray(
                cell.transpose(time_name).values,
                dtype=float,
            ).copy()
            for metadata in (var.attrs, var.encoding):
                for attr in ("_FillValue", "missing_value"):
                    if attr in metadata:
                        marker = np.asarray(metadata[attr]).item()
                        if np.isfinite(marker):
                            values[values == marker] = np.nan
            values[~np.isfinite(values)] = np.nan

            time_coordinate = dataset[time_name]
            time_values = np.asarray(time_coordinate.values)
            time_units = (
                time_coordinate.attrs.get("units")
                or time_coordinate.encoding.get("units")
                or ""
            )
            if "since" not in time_units.lower():
                raise ValueError(f"Unexpected CAMS time units: {time_units}")
            unit_text = time_units.split("since", 1)[0].strip().lower()
            if unit_text not in ("hour", "hours", "h"):
                raise ValueError(
                    f"Expected hourly CAMS time units, got {time_units}"
                )
            origin = pd.Timestamp(time_units.split("since", 1)[1].strip())
            if origin.tzinfo is None:
                origin = origin.tz_localize("UTC")
            timestamps = origin + pd.to_timedelta(time_values, unit="h")
    expected = calendar.monthrange(YEAR, month)[1] * 24
    if len(values) != expected:
        raise ValueError(
            f"Expected {expected} CAMS {variable} records, found {len(values)}"
        )
    cams = pd.DataFrame({"timestamp": timestamps, "CAMS": values})
    start = pd.Timestamp(YEAR, month, 1, tz="UTC")
    end = start + pd.offsets.MonthBegin(1)
    cams = cams[
        (cams["timestamp"] >= start) & (cams["timestamp"] < end)
    ].sort_values("timestamp")
    expected_times = pd.date_range(start=start, end=end - pd.Timedelta(hours=1), freq="h")
    if not pd.DatetimeIndex(cams["timestamp"]).equals(expected_times):
        raise ValueError("CAMS timestamps are not a continuous monthly hourly sequence")
    return cams


def concentration_bands(frame, variable):
    if variable == "o3":
        bands = [(0, 40), (40, 80), (80, 120), (120, 160), (160, 200), (200, np.inf)]
    else:
        bands = [(0, 10), (10, 20), (20, 30), (30, 50), (50, 75), (75, np.inf)]
    rows = []
    for lower, upper in bands:
        subset = frame[
            (frame["AURN"] >= lower)
            & ((frame["AURN"] < upper) if np.isfinite(upper) else (frame["AURN"] >= lower))
        ]
        if subset.empty:
            continue
        errors = subset["CAMS"] - subset["AURN"]
        rows.append({
            "AURN band": f"{lower}-{int(upper)}" if np.isfinite(upper) else f"{lower}+",
            "observations": len(subset),
            "mae": np.mean(np.abs(errors)),
            "bias": np.mean(errors),
        })
    return pd.DataFrame(rows)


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


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: script.py <o3|so2> <month>")
    variable = sys.argv[1].lower()
    month = int(sys.argv[2])
    if variable not in ("o3", "so2"):
        raise SystemExit("Pollutant must be o3 or so2")
    if not 1 <= month <= 12:
        raise SystemExit("Month must be from 1 to 12")

    label = "Ozone" if variable == "o3" else "Sulphur dioxide"
    month_name = calendar.month_name[month]
    value_col = 14 if variable == "o3" else 20
    status_col = 15 if variable == "o3" else 21
    cams_file = Path(
        f"data/raw/cams_test/cams_{variable}_2023_{month:02d}_ranged.nc"
    )
    stem = f"cams_aurn_{variable}_validation_{month_name.lower()}{YEAR}"
    validation_file = OUTPUT_DIR / f"{stem}.csv"
    report_file = Path("reports") / f"{variable}_{month_name.lower()}{YEAR}_validation.md"

    print("Parsing AURN 2023 hourly source", flush=True)
    aurn = prepare_aurn(month, value_col, status_col)
    print(f"Ratified AURN records: {len(aurn)}", flush=True)
    print("Opening and reading CAMS monthly archive", flush=True)
    cams = open_cams(cams_file, variable, month)
    print(f"CAMS hourly records: {len(cams)}", flush=True)

    print("Matching CAMS and AURN by exact UTC timestamps", flush=True)
    matched = cams.merge(aurn, on="timestamp", how="inner", validate="one_to_one")
    matched = matched.dropna(subset=["CAMS", "AURN"]).copy()
    if matched.empty:
        raise ValueError("No exact CAMS-AURN matches")
    matched["error"] = matched["CAMS"] - matched["AURN"]
    matched["absolute_error"] = matched["error"].abs()
    matched["hour"] = matched["timestamp"].dt.hour
    matched["date"] = matched["timestamp"].dt.date

    hourly = matched.groupby("hour").agg(
        observations=("error", "count"),
        mae=("absolute_error", "mean"),
        bias=("error", "mean"),
    ).reset_index()
    daily = matched.groupby("date").agg(
        observations=("error", "count"),
        mae=("absolute_error", "mean"),
        rmse=("error", lambda x: np.sqrt(np.mean(x ** 2))),
        bias=("error", "mean"),
    ).reset_index()
    bands = concentration_bands(matched, variable)
    worst = matched.nlargest(15, "absolute_error")[
        ["timestamp", "CAMS", "AURN", "error", "absolute_error"]
    ]
    result = metrics(matched, "CAMS", "AURN")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    matched[["timestamp", "CAMS", "AURN", "error", "absolute_error"]].to_csv(
        validation_file, index=False
    )
    matched.to_csv(OUTPUT_DIR / f"{stem}_hourly.csv", index=False)
    daily.to_csv(OUTPUT_DIR / f"{stem}_daily.csv", index=False)
    bands.to_csv(OUTPUT_DIR / f"{stem}_concentration_bands.csv", index=False)
    worst.to_csv(OUTPUT_DIR / f"{stem}_worst_errors.csv", index=False)

    cams_times = set(cams["timestamp"])
    aurn_times = set(aurn["timestamp"])
    common = cams_times & aurn_times
    shift_rows = []
    for shift in (-1, 0, 1):
        shifted = cams.copy()
        shifted["timestamp"] = shifted["timestamp"] + pd.Timedelta(hours=shift)
        common_aurn = set(aurn["timestamp"])
        common_times = set(shifted["timestamp"]) & common_aurn
        alt = shifted[shifted["timestamp"].isin(common_times)].merge(
            aurn, on="timestamp", how="inner"
        )
        alt = alt.dropna(subset=["CAMS", "AURN"])
        shift_metrics = metrics(alt, "CAMS", "AURN") if not alt.empty else {}
        shift_rows.append({
            "shift_hours": shift,
            "common_records": len(alt),
            "correlation": shift_metrics.get("correlation", np.nan),
            "mae": shift_metrics.get("mae", np.nan),
            "rmse": shift_metrics.get("rmse", np.nan),
            "bias": shift_metrics.get("bias", np.nan),
        })
    alignment = pd.DataFrame(shift_rows)
    alignment.to_csv(OUTPUT_DIR / f"{stem}_alignment_summary.csv", index=False)

    report_file.parent.mkdir(parents=True, exist_ok=True)
    report = [
        f"# {month_name} {YEAR} {label} CAMS-AURN Validation",
        "",
        "## Method",
        f"- CAMS variable: `{variable}`",
        "- CAMS timestamps remain unchanged.",
        "- AURN observations are ratified (`R`), numeric and nonnegative.",
        "- AURN hour-ending timestamps were converted to UTC hour-start by subtracting one hour.",
        "- No imputation, timestamp-shift baseline change or bias correction was applied.",
        "",
        "## Coverage",
        f"- Expected CAMS hours: {len(cams)}",
        f"- Ratified AURN hours: {len(aurn)}",
        f"- Exact matched hours: {len(matched)}",
        f"- CAMS unmatched hours: {len(cams_times - aurn_times)}",
        f"- AURN unmatched hours: {len(aurn_times - cams_times)}",
        f"- Exact-match coverage of CAMS: {len(common) / len(cams) * 100:.2f}%"
        if cams_times else "- Exact-match coverage: 0.00%",
        "",
        "## Original-cell metrics",
        f"- Original cell: `({LAT_IDX},{LON_IDX})`",
        f"- Matched records: {result['matched_records']}",
        f"- Correlation: {result['correlation']:.4f}",
        f"- MAE: {result['mae']:.4f} µg/m³",
        f"- RMSE: {result['rmse']:.4f} µg/m³",
        f"- Bias (CAMS - AURN): {result['bias']:.4f} µg/m³",
        "",
        "## Hourly bias",
        "",
        markdown_table(hourly.round(4)),
        "",
        "## Concentration bands",
        "",
        markdown_table(bands.round(4)),
        "",
        "## Worst 15 matched hours",
        "",
        markdown_table(worst.round(4)),
        "",
        "## Daily diagnostics",
        "",
        markdown_table(daily.round(4)),
        "",
        "## Timestamp alignment alternatives",
        "The original 0-hour alignment is the official baseline.",
        "",
        markdown_table(alignment.round(4)),
        "",
        "## Outputs",
        f"- [{validation_file.as_posix()}](../{validation_file.as_posix()})",
        f"- [{report_file.as_posix()}](./{report_file.name})",
    ]
    report_file.write_text("\n".join(report), encoding="utf-8")

    print("=" * 80)
    print(f"{month_name} {YEAR} {label} validation complete")
    print(f"CAMS records: {len(cams)}")
    print(f"Ratified AURN records: {len(aurn)}")
    print(f"Matched records: {len(matched)}")
    print(result)
    print(f"Validation CSV: {validation_file}")
    print(f"Markdown report: {report_file}")


if __name__ == "__main__":
    main()
