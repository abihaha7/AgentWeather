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

BASE = Path(".")
PREPARED = BASE / "data/processed/aurn_so2_cll2_2024_timestamp_prepared.csv"
CAM_DIR = BASE / "data/raw/cams_test"
OUT_DIR = BASE / "data/processed"
REPORT_DIR = BASE / "reports"

OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

OFFICIAL_ROW = 215
OFFICIAL_COL = 248

# ------------------------------------------------------------
# LOAD PREPARED AURN DATA
# ------------------------------------------------------------

if not PREPARED.exists():
    raise FileNotFoundError(f"Missing prepared AURN file: {PREPARED}")

aurn = pd.read_csv(PREPARED, parse_dates=["timestamp_utc"])

required = {"timestamp_utc", "valid_ratified"}
missing = required - set(aurn.columns)
if missing:
    raise ValueError(f"Prepared AURN file is missing columns: {missing}")

# Identify the SO2 concentration column.
value_candidates = [
    "so2_ug_m3",
    "SO2",
    "so2",
    "aurn_so2",
    "value",
    "concentration",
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
            "Could not identify the SO2 value column. "
            f"Available columns: {list(aurn.columns)}"
        )

aurn["timestamp_utc"] = pd.to_datetime(
    aurn["timestamp_utc"], utc=True
)

aurn[value_col] = pd.to_numeric(
    aurn[value_col], errors="coerce"
)

aurn["valid_ratified"] = (
    aurn["valid_ratified"].astype(str).str.lower()
    .isin(["true", "1"])
)

aurn_valid = aurn.loc[
    aurn["valid_ratified"]
    & aurn[value_col].notna()
    & (aurn[value_col] >= 0),
    ["timestamp_utc", value_col]
].copy()

aurn_valid = aurn_valid.rename(
    columns={value_col: "aurn_so2"}
)

if aurn_valid["timestamp_utc"].duplicated().any():
    raise ValueError("Duplicate valid AURN timestamps detected.")

print("=" * 75)
print("2024 SO2 MONTHLY CAMS-AURN VALIDATION")
print("=" * 75)
print(f"Prepared AURN rows: {len(aurn)}")
print(f"Valid ratified AURN observations: {len(aurn_valid)}")
print(f"Detected AURN value column: {value_col}")

# ------------------------------------------------------------
# PROCESS CAMS MONTHS SEQUENTIALLY
# ------------------------------------------------------------

monthly_results = []
matched_frames = []
unmatched_cams_frames = []
unmatched_aurn_frames = []

for month in range(1, 13):
    month_text = f"{month:02d}"
    archive = CAM_DIR / f"cams_so2_2024_{month_text}_ranged.nc"

    print(f"\nProcessing month {month_text}...")

    if not archive.exists():
        raise FileNotFoundError(f"Missing CAMS archive: {archive}")

    with zipfile.ZipFile(archive, "r") as zf:
        members = [
            name for name in zf.namelist()
            if name.lower().endswith(".nc")
        ]

        if len(members) != 1:
            raise ValueError(
                f"{archive.name}: expected exactly one NetCDF member; "
                f"found {members}"
            )

        member = members[0]

        with tempfile.TemporaryDirectory(
            prefix=f"so2_2024_{month_text}_"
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
                        f"{archive.name}: variable 'so2' not found. "
                        f"Variables: {list(ds.data_vars)}"
                    )

                if not {"time", "lat", "lon"}.issubset(
                    set(ds["so2"].dims)
                ):
                    raise ValueError(
                        f"Unexpected SO2 dimensions: {ds['so2'].dims}"
                    )

                if OFFICIAL_ROW >= ds.sizes["lat"]:
                    raise IndexError("Official CAMS latitude index out of range.")

                if OFFICIAL_COL >= ds.sizes["lon"]:
                    raise IndexError("Official CAMS longitude index out of range.")

                cams_values = ds["so2"].isel(
                    lat=OFFICIAL_ROW,
                    lon=OFFICIAL_COL
                ).values

                cams_times = pd.to_datetime(
                    ds["time"].values, utc=True
                )

                cams_month = pd.DataFrame({
                    "timestamp_utc": cams_times,
                    "cams_so2": np.asarray(
                        cams_values, dtype="float64"
                    )
                })

    if cams_month["timestamp_utc"].duplicated().any():
        raise ValueError(f"Duplicate CAMS timestamps in month {month_text}.")

    expected_hours = (
        pd.Timestamp(f"2024-{month_text}-01", tz="UTC")
        .days_in_month
    ) * 24

    if len(cams_month) != expected_hours:
        raise ValueError(
            f"{month_text}: expected {expected_hours} CAMS hours, "
            f"found {len(cams_month)}"
        )

    # Keep the month restricted to its exact calendar period.
    month_start = pd.Timestamp(
        f"2024-{month_text}-01", tz="UTC"
    )
    month_end = month_start + pd.DateOffset(months=1)

    aurn_month = aurn_valid.loc[
        (aurn_valid["timestamp_utc"] >= month_start)
        & (aurn_valid["timestamp_utc"] < month_end)
    ].copy()

    merged = cams_month.merge(
        aurn_month,
        on="timestamp_utc",
        how="inner",
        validate="one_to_one"
    )

    unmatched_cams = cams_month.loc[
        ~cams_month["timestamp_utc"].isin(
            aurn_month["timestamp_utc"]
        )
    ].copy()

    unmatched_aurn = aurn_month.loc[
        ~aurn_month["timestamp_utc"].isin(
            cams_month["timestamp_utc"]
        )
    ].copy()

    n = len(merged)

    if n > 0:
        difference = (
            merged["cams_so2"] - merged["aurn_so2"]
        )

        corr = (
            merged["cams_so2"].corr(merged["aurn_so2"])
            if n >= 2 else np.nan
        )
        mae = float(np.mean(np.abs(difference)))
        rmse = float(np.sqrt(np.mean(difference ** 2)))
        bias = float(np.mean(difference))
    else:
        corr = np.nan
        mae = np.nan
        rmse = np.nan
        bias = np.nan

    monthly_results.append({
        "year": 2024,
        "month": month,
        "month_name": month_start.strftime("%B"),
        "cams_hours": len(cams_month),
        "valid_aurn_hours": len(aurn_month),
        "matched_hours": n,
        "cams_only_hours": len(unmatched_cams),
        "aurn_only_hours": len(unmatched_aurn),
        "correlation": corr,
        "mae_ug_m3": mae,
        "rmse_ug_m3": rmse,
        "bias_ug_m3": bias,
    })

    if n:
        merged["month"] = month
        matched_frames.append(merged)

    if len(unmatched_cams):
        unmatched_cams["month"] = month
        unmatched_cams_frames.append(unmatched_cams)

    if len(unmatched_aurn):
        unmatched_aurn["month"] = month
        unmatched_aurn_frames.append(unmatched_aurn)

    print(
        f"Month {month_text}: CAMS={len(cams_month)}, "
        f"AURN={len(aurn_month)}, matched={n}, "
        f"CAMS-only={len(unmatched_cams)}, "
        f"AURN-only={len(unmatched_aurn)}"
    )

    if n:
        print(
            f"  Corr={corr:.4f}, MAE={mae:.4f}, "
            f"RMSE={rmse:.4f}, Bias={bias:.4f} µg/m³"
        )
    else:
        print("  No exact matched observations; metrics recorded as NaN.")

# ------------------------------------------------------------
# SAVE OUTPUTS
# ------------------------------------------------------------

monthly = pd.DataFrame(monthly_results)

matched = (
    pd.concat(matched_frames, ignore_index=True)
    if matched_frames else
    pd.DataFrame(columns=[
        "timestamp_utc", "cams_so2", "aurn_so2", "month"
    ])
)

unmatched_cams = (
    pd.concat(unmatched_cams_frames, ignore_index=True)
    if unmatched_cams_frames else
    pd.DataFrame(columns=[
        "timestamp_utc", "cams_so2", "month"
    ])
)

unmatched_aurn = (
    pd.concat(unmatched_aurn_frames, ignore_index=True)
    if unmatched_aurn_frames else
    pd.DataFrame(columns=[
        "timestamp_utc", "aurn_so2", "month"
    ])
)

monthly_path = OUT_DIR / "cams_aurn_so2_2024_monthly_validation.csv"
matched_path = OUT_DIR / "cams_aurn_so2_2024_hourly_matched.csv"
cams_only_path = OUT_DIR / "cams_aurn_so2_2024_unmatched_cams_hours.csv"
aurn_only_path = OUT_DIR / "cams_aurn_so2_2024_unmatched_ratified_aurn_hours.csv"
report_path = REPORT_DIR / "so2_monthly_validation_2024.md"

monthly.to_csv(monthly_path, index=False)
matched.to_csv(matched_path, index=False)
unmatched_cams.to_csv(cams_only_path, index=False)
unmatched_aurn.to_csv(aurn_only_path, index=False)

total_cams = int(monthly["cams_hours"].sum())
total_aurn = int(monthly["valid_aurn_hours"].sum())
total_matched = int(monthly["matched_hours"].sum())
total_cams_only = int(monthly["cams_only_hours"].sum())
total_aurn_only = int(monthly["aurn_only_hours"].sum())

if total_matched:
    difference = matched["cams_so2"] - matched["aurn_so2"]
    annual_corr = (
        matched["cams_so2"].corr(matched["aurn_so2"])
        if total_matched >= 2 else np.nan
    )
    annual_mae = float(np.mean(np.abs(difference)))
    annual_rmse = float(np.sqrt(np.mean(difference ** 2)))
    annual_bias = float(np.mean(difference))
else:
    annual_corr = annual_mae = annual_rmse = annual_bias = np.nan

coverage = (
    total_matched / total_cams * 100
    if total_cams else 0
)

with open(report_path, "w", encoding="utf-8") as f:
    f.write("# 2024 SO2 Monthly CAMS-AURN Validation\n\n")
    f.write("## Method\n\n")
    f.write(
        "- CAMS Europe air-quality validated reanalysis, ensemble SO2.\n"
        "- AURN CLL2 Bloomsbury, ratified status R observations only.\n"
        "- Negative and non-numeric AURN values excluded.\n"
        "- Exact UTC hour-start timestamp matching only.\n"
        "- No imputation, timestamp shifting, or station substitution.\n"
        "- Official CAMS grid cell: row 215, column 248.\n"
        "- Units: µg/m³.\n\n"
    )
    f.write("## Annual coverage\n\n")
    f.write(f"- CAMS hours: {total_cams}\n")
    f.write(f"- Valid AURN observations: {total_aurn}\n")
    f.write(f"- Exact matched hours: {total_matched}\n")
    f.write(f"- Matched coverage of CAMS hours: {coverage:.2f}%\n")
    f.write(f"- CAMS-only hours: {total_cams_only}\n")
    f.write(f"- AURN-only hours: {total_aurn_only}\n\n")
    f.write("## Pooled official-cell metrics\n\n")
    f.write(f"- Correlation: {annual_corr:.6f}\n")
    f.write(f"- MAE: {annual_mae:.6f} µg/m³\n")
    f.write(f"- RMSE: {annual_rmse:.6f} µg/m³\n")
    f.write(f"- Bias (CAMS − AURN): {annual_bias:.6f} µg/m³\n\n")
    f.write("## Monthly results\n\n")
    f.write(monthly.to_markdown(index=False))
    f.write("\n\n## December coverage note\n\n")
    dec = monthly.loc[monthly["month"] == 12].iloc[0]
    f.write(
        f"December contains {int(dec['cams_hours'])} CAMS hours, "
        f"{int(dec['valid_aurn_hours'])} valid CLL2 AURN observations, "
        f"and {int(dec['matched_hours'])} exact matches. "
        "No missing December AURN observations were imputed or replaced "
        "with MY1 measurements.\n"
    )

print("\n" + "=" * 75)
print("2024 SO2 MONTHLY VALIDATION COMPLETED")
print("=" * 75)
print(monthly.to_string(index=False))
print("\nANNUAL TOTALS")
print(f"CAMS hours: {total_cams}")
print(f"Valid AURN hours: {total_aurn}")
print(f"Matched hours: {total_matched}")
print(f"CAMS-only hours: {total_cams_only}")
print(f"AURN-only hours: {total_aurn_only}")
print(f"Matched coverage: {coverage:.2f}%")
print(f"Annual correlation: {annual_corr:.6f}")
print(f"Annual MAE: {annual_mae:.6f} µg/m³")
print(f"Annual RMSE: {annual_rmse:.6f} µg/m³")
print(f"Annual bias: {annual_bias:.6f} µg/m³")

print("\nSAVED")
for path in [
    monthly_path, matched_path,
    cams_only_path, aurn_only_path, report_path
]:
    print(path)

print("\nSO2 monthly validation completed.")
