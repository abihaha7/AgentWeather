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
CAMS_DIR = Path("data/raw/cams_test")
AURN_FILE = Path("data/raw/uk_air_historical/CLL2_2023_hourly_site.csv")
LAT_INDICES = [214, 215, 216]
LON_INDICES = [247, 248, 249]
ORIGINAL_LAT = 215
ORIGINAL_LON = 248
SEASONS = {"DJF": [12, 1, 2], "MAM": [3, 4, 5], "JJA": [6, 7, 8], "SON": [9, 10, 11]}


def calculate_metrics(frame, cell):
    valid = frame[["AURN", cell]].replace([np.inf, -np.inf], np.nan).dropna()
    if valid.empty:
        return {"matched_records": 0, "correlation": np.nan, "mae": np.nan, "rmse": np.nan, "bias": np.nan}
    observed = valid["AURN"].to_numpy(dtype=float)
    predicted = valid[cell].to_numpy(dtype=float)
    errors = predicted - observed
    correlation = (
        np.corrcoef(observed, predicted)[0, 1]
        if len(valid) >= 2 and np.std(observed) > 0 and np.std(predicted) > 0
        else np.nan
    )
    return {
        "matched_records": len(valid),
        "correlation": correlation,
        "mae": np.mean(np.abs(errors)),
        "rmse": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors),
    }


def prepare_aurn(variable):
    value_col = 14 if variable == "o3" else 20
    status_col = 15 if variable == "o3" else 21
    raw = pd.read_csv(AURN_FILE, skiprows=4)
    date_text = raw.iloc[:, 0].astype(str).str.strip()
    time_text = raw.iloc[:, 1].astype(str).str.strip()
    is_24 = time_text.isin(["24:00", "24:00:00"])
    normalized = time_text.mask(is_24, "00:00")
    parsed = pd.to_datetime(
        date_text + " " + normalized,
        format="%d-%m-%Y %H:%M",
        errors="coerce",
    )
    parsed.loc[is_24] += pd.Timedelta(days=1)
    timestamp = (parsed - pd.Timedelta(hours=1)).dt.tz_localize("UTC")
    frame = pd.DataFrame({
        "timestamp": timestamp,
        "AURN": pd.to_numeric(raw.iloc[:, value_col], errors="coerce"),
        "status": raw.iloc[:, status_col].astype(str).str.strip().str.upper(),
    })
    frame = frame[
        (frame["timestamp"].dt.year == YEAR)
        & (frame["status"] == "R")
        & frame["AURN"].notna()
        & (frame["AURN"] >= 0)
    ].copy()
    if frame["timestamp"].duplicated().any():
        raise ValueError("Duplicate ratified AURN timestamps detected")
    return frame[["timestamp", "AURN"]].sort_values("timestamp")


def extract_month(path, variable):
    if not path.exists():
        raise FileNotFoundError(path)
    print(f"Opening CAMS archive: {path}", flush=True)
    with tempfile.TemporaryDirectory() as temp_dir:
        extracted = path
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as archive:
                if archive.testzip() is not None:
                    raise ValueError("CAMS ZIP integrity check failed")
                members = [
                    name for name in archive.namelist()
                    if name.lower().endswith(".nc")
                ]
                if len(members) != 1:
                    raise ValueError(
                        f"Expected one NetCDF member, found {members}"
                    )
                extracted = archive.extract(members[0], temp_dir)
        print("Opening CAMS NetCDF with xarray/h5netcdf", flush=True)
        with xr.open_dataset(
            extracted,
            engine="h5netcdf",
            decode_times=False,
        ) as ds:
            if variable not in ds.data_vars:
                raise KeyError(
                    f"{variable} not found; available {list(ds.data_vars)}"
                )
            var = ds[variable]
            units = var.attrs.get("units", "not specified")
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
            time_coordinate = ds[time_name]
            time_units = (
                time_coordinate.attrs.get("units")
                or time_coordinate.encoding.get("units")
                or ""
            )
            origin = pd.Timestamp(time_units.split("since", 1)[1].strip())
            if origin.tzinfo is None:
                origin = origin.tz_localize("UTC")
            timestamps = origin + pd.to_timedelta(
                np.asarray(time_coordinate.values),
                unit="h",
            )
            data = {}
            coords = {}
            for lat in LAT_INDICES:
                for lon in LON_INDICES:
                    cell = var.isel({
                        lat_name: lat,
                        lon_name: lon,
                    })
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
                    data[f"{lat},{lon}"] = values
            if lat_name in ds.coords:
                coords["lat"] = np.asarray(ds[lat_name].values)
            if lon_name in ds.coords:
                coords["lon"] = np.asarray(ds[lon_name].values)
    frame = pd.DataFrame({"timestamp": timestamps})
    for cell, values in data.items():
        frame[cell] = values
    return frame, units, coords


def period_metrics(frame, date_filter, column_names):
    subset = frame[date_filter(frame)].copy()
    return [(column, calculate_metrics(subset, column)) for column in column_names]


def main():
    if len(sys.argv) != 2 or sys.argv[1].lower() not in ("o3", "so2"):
        raise SystemExit("Usage: script.py <o3|so2>")
    variable = sys.argv[1].lower()
    label = "Ozone" if variable == "o3" else "Sulphur dioxide"
    aurn = prepare_aurn(variable)
    expected_hours = 366 * 24 if calendar.isleap(YEAR) else 8760
    combined = []
    monthly_cams_hours = 0
    units = "not specified"
    coords = {}

    print("=" * 100)
    print(f"{label.upper()} 2023 FULL-YEAR 3x3 GRID-NEIGHBOURHOOD ANALYSIS")
    print("=" * 100)
    print(f"Expected calendar hours: {expected_hours}")
    print(f"Ratified AURN observations: {len(aurn)}")

    for month in range(1, 13):
        path = CAMS_DIR / f"cams_{variable}_2023_{month:02d}_ranged.nc"
        month_frame, units, coords = extract_month(path, variable)
        expected_month = calendar.monthrange(YEAR, month)[1] * 24
        if len(month_frame) != expected_month:
            raise ValueError(
                f"{month:02d}: expected {expected_month} CAMS hours, found {len(month_frame)}"
            )
        monthly_cams_hours += len(month_frame)
        combined.append(month_frame)

    cams = pd.concat(combined, ignore_index=True)
    if cams["timestamp"].duplicated().any():
        raise ValueError("Duplicate CAMS timestamps across monthly archives")
    cams = cams.sort_values("timestamp")
    print(f"CAMS available hours: {len(cams)}")
    print(f"CAMS units: {units}")
    if len(cams) != expected_hours:
        raise ValueError(f"Expected {expected_hours} CAMS hours, found {len(cams)}")

    start = pd.Timestamp(YEAR, 1, 1, tz="UTC")
    end = pd.Timestamp(YEAR + 1, 1, 1, tz="UTC")
    expected_times = pd.date_range(start, end - pd.Timedelta(hours=1), freq="h")
    if not pd.DatetimeIndex(cams["timestamp"]).equals(expected_times):
        raise ValueError("CAMS full-year hourly sequence is incomplete or shifted")

    comparison = cams.merge(aurn, on="timestamp", how="inner", validate="one_to_one")
    comparison = comparison.dropna(subset=["AURN"]).copy()
    cell_names = [f"{lat},{lon}" for lat in LAT_INDICES for lon in LON_INDICES]
    print(f"Matched observations: {len(comparison)}")
    print(f"Matched coverage of CAMS: {len(comparison) / expected_hours * 100:.2f}%")
    print(f"Matched coverage of ratified AURN: {len(comparison) / len(aurn) * 100:.2f}%")

    annual = []
    for cell in cell_names:
        row = {"cell": cell, "original": cell == f"{ORIGINAL_LAT},{ORIGINAL_LON}"}
        row.update(calculate_metrics(comparison, cell))
        annual.append(row)
    annual_df = pd.DataFrame(annual)

    seasonal_rows = []
    for season, months in SEASONS.items():
        subset = comparison[comparison["timestamp"].dt.month.isin(months)]
        for cell in cell_names:
            row = {"season": season, "cell": cell}
            row.update(calculate_metrics(subset, cell))
            seasonal_rows.append(row)
    seasonal_df = pd.DataFrame(seasonal_rows)

    monthly_rows = []
    for month in range(1, 13):
        subset = comparison[comparison["timestamp"].dt.month == month]
        for cell in cell_names:
            row = {"month": calendar.month_abbr[month], "cell": cell}
            row.update(calculate_metrics(subset, cell))
            monthly_rows.append(row)
    monthly_df = pd.DataFrame(monthly_rows)

    report = Path("reports") / f"{variable}_full_year_grid_neighbourhood_2023.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    text = [
        f"# {YEAR} {label} Full-Year 3x3 Grid-Neighbourhood Analysis",
        "",
        "## Scope and methodology",
        f"- CAMS variable: `{variable}`",
        f"- CAMS units: {units}",
        "- Original CAMS cell: (215,248), approximately 51.55°N, 0.15°W.",
        "- Nine cells: latitude indices 214–216 and longitude indices 247–249.",
        "- AURN source: CLL2 2023 hourly site.",
        "- Only status `R`, numeric and nonnegative AURN observations are used.",
        "- AURN hour-ending timestamps are converted to UTC hour-start.",
        "- CAMS timestamps remain unchanged; exact timestamp matching is used.",
        "- No imputation or bias correction is applied.",
        "",
        "## Coverage",
        f"- Expected hours: {expected_hours}",
        f"- Available CAMS hours: {len(cams)}",
        f"- Available ratified AURN hours: {len(aurn)}",
        f"- Matched hours: {len(comparison)}",
        f"- CAMS coverage: {len(comparison) / len(cams) * 100:.2f}%",
        f"- Ratified AURN coverage: {len(comparison) / len(aurn) * 100:.2f}%",
        "",
        "## Annual nine-cell metrics",
        "",
        annual_df.round(4).to_string(index=False),
        "",
        "## Seasonal metrics",
        "",
        seasonal_df.round(4).to_string(index=False),
        "",
        "## Monthly metrics",
        "",
        monthly_df.round(4).to_string(index=False),
        "",
        "## Data handling",
        "- The original cell (215,248) remains the official reference.",
        "- Better-performing neighbours are diagnostic only and are not substituted.",
    ]
    report.write_text("\n".join(text).encode("utf-8", errors="replace").decode("utf-8"), encoding="utf-8")

    print("\nANNUAL METRICS")
    print(annual_df.round(4).to_string(index=False))
    print("\nSEASONAL METRICS")
    print(seasonal_df.round(4).to_string(index=False))
    print("\nMONTHLY METRICS")
    print(monthly_df.round(4).to_string(index=False))
    print(f"Report: {report}")


if __name__ == "__main__":
    main()
