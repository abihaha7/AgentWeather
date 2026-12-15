import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import platform
platform.system = lambda: "Windows"
platform.uname = lambda: platform.uname_result(
    "Windows", "DESKTOP", "10", "10.0", "AMD64"
)

from pathlib import Path
import zipfile
import tempfile
import shutil
import warnings

import numpy as np
import pandas as pd
import xarray as xr

warnings.filterwarnings("ignore", category=FutureWarning)

CAM_DIR = Path("data/raw/cams_test")
OUT_DIR = Path("data/processed")
REPORT_DIR = Path("reports")

PREPARED = OUT_DIR / "aurn_so2_cll2_2024_timestamp_prepared.csv"
MONTHLY_MATCHED = OUT_DIR / "cams_aurn_so2_2024_hourly_matched.csv"

OFFICIAL_ROW = 215
OFFICIAL_COL = 248

ROWS = range(214, 217)
COLS = range(247, 250)

OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def calculate_metrics(frame, cams_col):
    """Calculate metrics using exact matched CAMS-AURN pairs."""
    n = len(frame)

    if n == 0:
        return {
            "n": 0,
            "correlation": np.nan,
            "mae_ug_m3": np.nan,
            "rmse_ug_m3": np.nan,
            "bias_ug_m3": np.nan,
        }

    cams = frame[cams_col].to_numpy(dtype=float)
    aurn = frame["aurn_so2"].to_numpy(dtype=float)

    difference = cams - aurn

    correlation = (
        np.corrcoef(cams, aurn)[0, 1]
        if n >= 2 and np.std(cams) > 0 and np.std(aurn) > 0
        else np.nan
    )

    return {
        "n": n,
        "correlation": correlation,
        "mae_ug_m3": float(np.mean(np.abs(difference))),
        "rmse_ug_m3": float(np.sqrt(np.mean(difference ** 2))),
        "bias_ug_m3": float(np.mean(difference)),
    }


# ------------------------------------------------------------
# LOAD AND VERIFY AURN
# ------------------------------------------------------------

if not PREPARED.exists():
    raise FileNotFoundError(PREPARED)

if not MONTHLY_MATCHED.exists():
    raise FileNotFoundError(MONTHLY_MATCHED)

aurn = pd.read_csv(
    PREPARED,
    parse_dates=["timestamp_utc"]
)

if not {"timestamp_utc", "valid_ratified"}.issubset(aurn.columns):
    raise ValueError(
        f"Unexpected prepared AURN columns: {list(aurn.columns)}"
    )

aurn["timestamp_utc"] = pd.to_datetime(
    aurn["timestamp_utc"], utc=True
)

value_candidates = [
    "aurn_so2", "so2_ug_m3", "SO2", "so2",
    "value", "concentration"
]

value_col = next(
    (c for c in value_candidates if c in aurn.columns),
    None
)

if value_col is None:
    numeric_candidates = [
        c for c in aurn.columns
        if c not in {
            "timestamp_utc", "valid_ratified",
            "year", "month", "day", "hour"
        }
        and pd.api.types.is_numeric_dtype(aurn[c])
    ]

    if len(numeric_candidates) == 1:
        value_col = numeric_candidates[0]
    else:
        raise ValueError(
            f"Cannot identify SO2 column. Columns: {list(aurn.columns)}"
        )

aurn[value_col] = pd.to_numeric(
    aurn[value_col], errors="coerce"
)

valid_flag = (
    aurn["valid_ratified"].astype(str).str.lower()
    .isin(["true", "1"])
)

aurn_valid = aurn.loc[
    valid_flag
    & aurn[value_col].notna()
    & (aurn[value_col] >= 0),
    ["timestamp_utc", value_col]
].copy()

aurn_valid = aurn_valid.rename(
    columns={value_col: "aurn_so2"}
)

if aurn_valid["timestamp_utc"].duplicated().any():
    raise ValueError("Duplicate valid AURN timestamps.")

if len(aurn_valid) != 7382:
    raise ValueError(
        f"Expected 7382 valid AURN observations; found {len(aurn_valid)}"
    )

# Verify the monthly validator's official-cell matched timestamps.
previous_matched = pd.read_csv(
    MONTHLY_MATCHED,
    parse_dates=["timestamp_utc"]
)

previous_matched["timestamp_utc"] = pd.to_datetime(
    previous_matched["timestamp_utc"], utc=True
)

if len(previous_matched) != 7382:
    raise ValueError(
        f"Monthly validation file has {len(previous_matched)} rows, "
        "not 7382."
    )

previous_times = set(previous_matched["timestamp_utc"])
aurn_times = set(aurn_valid["timestamp_utc"])

if previous_times != aurn_times:
    raise ValueError(
        "The monthly validation timestamps do not match "
        "the prepared valid AURN timestamps."
    )

print("=" * 75)
print("2024 SO2 FULL-YEAR 3x3 GRID ANALYSIS")
print("=" * 75)
print(f"Valid AURN observations: {len(aurn_valid)}")
print(f"Previous monthly matched rows: {len(previous_matched)}")
print("AURN timestamp verification: PASSED")


# ------------------------------------------------------------
# EXTRACT ALL NINE CELLS, ONE MONTH AT A TIME
# ------------------------------------------------------------

monthly_frames = []

for month in range(1, 13):
    mm = f"{month:02d}"
    archive = CAM_DIR / f"cams_so2_2024_{mm}_ranged.nc"

    print(f"\nProcessing CAMS month {mm}...")

    if not archive.exists():
        raise FileNotFoundError(archive)

    with zipfile.ZipFile(archive, "r") as zf:
        members = [
            name for name in zf.namelist()
            if name.lower().endswith(".nc")
        ]

        if len(members) != 1:
            raise ValueError(
                f"{archive.name}: expected one NetCDF member; "
                f"found {members}"
            )

        member = members[0]

        with tempfile.TemporaryDirectory(
            prefix=f"so2_grid_2024_{mm}_"
        ) as temp_dir:

            nc_path = Path(temp_dir) / Path(member).name

            with zf.open(member) as source:
                with open(nc_path, "wb") as destination:
                    shutil.copyfileobj(source, destination)

            with xr.open_dataset(
                nc_path, engine="h5netcdf"
            ) as ds:

                if "so2" not in ds.data_vars:
                    raise ValueError(
                        f"'so2' not found in {archive.name}"
                    )

                if not {"time", "lat", "lon"}.issubset(
                    set(ds["so2"].dims)
                ):
                    raise ValueError(
                        f"Unexpected dimensions: {ds['so2'].dims}"
                    )

                # Extract only the 3x3 London neighbourhood.
                grid = ds["so2"].isel(
                    lat=slice(214, 217),
                    lon=slice(247, 250)
                ).transpose("time", "lat", "lon").values

                times = pd.to_datetime(
                    ds["time"].values, utc=True
                )

                expected_hours = (
                    pd.Timestamp(
                        f"2024-{mm}-01", tz="UTC"
                    ).days_in_month * 24
                )

                if len(times) != expected_hours:
                    raise ValueError(
                        f"{mm}: expected {expected_hours} CAMS hours, "
                        f"found {len(times)}"
                    )

                if grid.shape != (expected_hours, 3, 3):
                    raise ValueError(
                        f"Unexpected extracted grid shape: {grid.shape}"
                    )

                month_frame = pd.DataFrame({
                    "timestamp_utc": times
                })

                for row in ROWS:
                    for col in COLS:
                        column = f"cams_so2_r{row}_c{col}"

                        month_frame[column] = grid[
                            :, row - 214, col - 247
                        ]

    # Exact timestamp match with valid CLL2 AURN only.
    merged = month_frame.merge(
        aurn_valid,
        on="timestamp_utc",
        how="inner",
        validate="one_to_one"
    )

    if merged["timestamp_utc"].duplicated().any():
        raise ValueError(f"Duplicate matched timestamps in month {mm}.")

    merged["month"] = month
    monthly_frames.append(merged)

    print(
        f"Month {mm}: CAMS hours={len(month_frame)}, "
        f"exact matches={len(merged)}"
    )


# ------------------------------------------------------------
# COMBINE AND VERIFY MATCHED DATA
# ------------------------------------------------------------

matched = pd.concat(
    monthly_frames,
    ignore_index=True
)

matched = matched.sort_values(
    "timestamp_utc"
).reset_index(drop=True)

if matched["timestamp_utc"].duplicated().any():
    raise ValueError("Duplicate timestamps in combined matched dataset.")

if len(matched) != 7382:
    raise ValueError(
        f"Expected 7382 matched hours; found {len(matched)}"
    )

if set(matched["timestamp_utc"]) != previous_times:
    raise ValueError(
        "3x3 analysis timestamps differ from monthly validation."
    )

if not np.allclose(
    matched["aurn_so2"].to_numpy(),
    previous_matched.sort_values("timestamp_utc")[
        "aurn_so2"
    ].to_numpy(),
    equal_nan=True
):
    raise ValueError(
        "AURN concentrations differ from monthly validation."
    )

print("\nExact timestamp verification: PASSED")
print(f"Total matched observations: {len(matched)}")


# ------------------------------------------------------------
# ANNUAL METRICS: ALL NINE CELLS
# ------------------------------------------------------------

annual_results = []

for row in ROWS:
    for col in COLS:
        cams_col = f"cams_so2_r{row}_c{col}"

        result = calculate_metrics(matched, cams_col)

        annual_results.append({
            "row": row,
            "col": col,
            "is_official_cell": (
                row == OFFICIAL_ROW and col == OFFICIAL_COL
            ),
            **result
        })

annual = pd.DataFrame(annual_results)


# ------------------------------------------------------------
# MONTHLY METRICS: ALL NINE CELLS
# ------------------------------------------------------------

monthly_results = []

for month in range(1, 13):
    month_data = matched.loc[
        matched["month"] == month
    ]

    for row in ROWS:
        for col in COLS:
            cams_col = f"cams_so2_r{row}_c{col}"

            result = calculate_metrics(
                month_data, cams_col
            )

            monthly_results.append({
                "month": month,
                "row": row,
                "col": col,
                "is_official_cell": (
                    row == OFFICIAL_ROW and col == OFFICIAL_COL
                ),
                **result
            })

monthly_grid = pd.DataFrame(monthly_results)


# ------------------------------------------------------------
# SEASONAL METRICS: ALL NINE CELLS
# ------------------------------------------------------------

def season_for_month(month):
    if month in (12, 1, 2):
        return "DJF"
    if month in (3, 4, 5):
        return "MAM"
    if month in (6, 7, 8):
        return "JJA"
    return "SON"


matched["season"] = matched["month"].map(season_for_month)

seasonal_results = []

for season in ["DJF", "MAM", "JJA", "SON"]:
    season_data = matched.loc[
        matched["season"] == season
    ]

    for row in ROWS:
        for col in COLS:
            cams_col = f"cams_so2_r{row}_c{col}"

            result = calculate_metrics(
                season_data, cams_col
            )

            seasonal_results.append({
                "season": season,
                "row": row,
                "col": col,
                "is_official_cell": (
                    row == OFFICIAL_ROW and col == OFFICIAL_COL
                ),
                **result
            })

seasonal = pd.DataFrame(seasonal_results)


# ------------------------------------------------------------
# DAILY OFFICIAL-CELL DATA
# ------------------------------------------------------------

official_col = (
    f"cams_so2_r{OFFICIAL_ROW}_c{OFFICIAL_COL}"
)

daily_source = matched[
    ["timestamp_utc", official_col, "aurn_so2"]
].copy()

daily_source["date_utc"] = (
    daily_source["timestamp_utc"].dt.floor("D")
)

daily = (
    daily_source.groupby("date_utc")
    .agg(
        matched_hours=("timestamp_utc", "count"),
        cams_so2_mean=(official_col, "mean"),
        aurn_so2_mean=("aurn_so2", "mean"),
        cams_so2_min=(official_col, "min"),
        cams_so2_max=(official_col, "max"),
        aurn_so2_min=("aurn_so2", "min"),
        aurn_so2_max=("aurn_so2", "max")
    )
    .reset_index()
)


# ------------------------------------------------------------
# SAVE OUTPUTS
# ------------------------------------------------------------

matched_path = (
    OUT_DIR / "cams_aurn_so2_grid_2024_hourly_matched_3x3.csv"
)

annual_path = (
    OUT_DIR / "cams_aurn_so2_2024_annual_grid_metrics.csv"
)

monthly_path = (
    OUT_DIR / "cams_aurn_so2_2024_monthly_grid_metrics.csv"
)

seasonal_path = (
    OUT_DIR / "cams_aurn_so2_2024_seasonal_grid_metrics.csv"
)

daily_path = (
    OUT_DIR / "cams_aurn_so2_2024_daily_original.csv"
)

report_path = (
    REPORT_DIR / "so2_full_year_grid_neighbourhood_2024.md"
)

matched.to_csv(matched_path, index=False)
annual.to_csv(annual_path, index=False)
monthly_grid.to_csv(monthly_path, index=False)
seasonal.to_csv(seasonal_path, index=False)
daily.to_csv(daily_path, index=False)


# ------------------------------------------------------------
# REPORT
# ------------------------------------------------------------

official_annual = annual.loc[
    (annual["row"] == OFFICIAL_ROW)
    & (annual["col"] == OFFICIAL_COL)
].iloc[0]

best_rmse = annual.loc[
    annual["rmse_ug_m3"].idxmin()
]

official_monthly = monthly_grid.loc[
    (monthly_grid["row"] == OFFICIAL_ROW)
    & (monthly_grid["col"] == OFFICIAL_COL)
].copy()

official_seasonal = seasonal.loc[
    (seasonal["row"] == OFFICIAL_ROW)
    & (seasonal["col"] == OFFICIAL_COL)
].copy()

with open(report_path, "w", encoding="utf-8") as f:
    f.write("# 2024 SO2 Full-Year CAMS-AURN Grid Neighbourhood Analysis\n\n")

    f.write("## Methodology\n\n")
    f.write(
        "- CAMS Europe air-quality validated reanalysis, ensemble SO2.\n"
        "- AURN CLL2 Bloomsbury ratified observations only.\n"
        "- AURN status R, numeric and nonnegative values only.\n"
        "- Exact UTC hour-start timestamp matching.\n"
        "- No imputation, timestamp shifting or station substitution.\n"
        "- Official CAMS cell: row 215, column 248.\n"
        "- Neighbourhood: rows 214-216, columns 247-249.\n"
        "- Units: µg/m³.\n"
        "- Neighbouring cells are sensitivity diagnostics only.\n\n"
    )

    f.write("## Coverage\n\n")
    f.write(f"- Total 2024 calendar hours: 8,784\n")
    f.write(f"- Valid CLL2 AURN SO2 observations: {len(aurn_valid)}\n")
    f.write(f"- Exact matched hours: {len(matched)}\n")
    f.write(
        f"- Matched coverage: {len(matched) / 8784 * 100:.2f}%\n"
    )
    f.write("- December: zero valid CLL2 SO2 observations; zero matches.\n\n")

    f.write("## Annual metrics: all nine cells\n\n")
    f.write(annual.to_markdown(index=False))
    f.write("\n\n")

    f.write("## Official cell annual result: (215,248)\n\n")
    f.write(f"- Matched observations: {int(official_annual['n'])}\n")
    f.write(
        f"- Correlation: {official_annual['correlation']:.6f}\n"
    )
    f.write(
        f"- MAE: {official_annual['mae_ug_m3']:.6f} µg/m³\n"
    )
    f.write(
        f"- RMSE: {official_annual['rmse_ug_m3']:.6f} µg/m³\n"
    )
    f.write(
        f"- Bias: {official_annual['bias_ug_m3']:.6f} µg/m³\n\n"
    )

    f.write("## Best RMSE cell (diagnostic only)\n\n")
    f.write(
        f"- Cell: ({int(best_rmse['row'])},{int(best_rmse['col'])})\n"
    )
    f.write(
        f"- RMSE: {best_rmse['rmse_ug_m3']:.6f} µg/m³\n"
    )
    f.write(
        "- This does not replace the predefined official cell (215,248).\n\n"
    )

    f.write("## Monthly metrics: official cell\n\n")
    f.write(official_monthly.to_markdown(index=False))
    f.write("\n\n")

    f.write("## Seasonal metrics: official cell\n\n")
    f.write(official_seasonal.to_markdown(index=False))
    f.write("\n\n")

    f.write("## Interpretation notes\n\n")
    f.write(
        "Metrics are calculated only on exact matched observations. "
        "December is retained as a zero-match month and is not imputed. "
        "The low correlation observed in the monthly validation should be "
        "reported as a validation finding rather than corrected through "
        "timestamp changes, station substitution or post-hoc adjustment.\n"
    )

print("\n" + "=" * 75)
print("2024 SO2 FULL-YEAR 3x3 ANALYSIS COMPLETED")
print("=" * 75)

print("\nANNUAL 3x3 METRICS")
print(annual.to_string(index=False))

print("\nOFFICIAL CELL MONTHLY METRICS")
print(official_monthly.to_string(index=False))

print("\nOFFICIAL CELL SEASONAL METRICS")
print(official_seasonal.to_string(index=False))

print("\nDAILY OFFICIAL-CELL ROWS:", len(daily))

print("\nSAVED")
for path in [
    matched_path,
    annual_path,
    monthly_path,
    seasonal_path,
    daily_path,
    report_path
]:
    print(path)

print("\nSO2 full-year 3x3 grid analysis completed.")
