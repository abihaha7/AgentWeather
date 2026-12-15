
import os
import numpy as np
import pandas as pd

INPUT_PATH = (
    "data/processed/"
    "cams_aurn_pm25_jun2023_spatial_hourly.csv"
)

OUTPUT_DIR = "data/processed"

ORIGINAL_CELL = (215, 248)
COMPARISON_CELL = (216, 247)

print("\n========== DAILY SPATIAL COMPARISON ==========")

df = pd.read_csv(INPUT_PATH)

df["cams_timestamp"] = pd.to_datetime(
    df["cams_timestamp"],
    utc=True
)

df["date"] = df["cams_timestamp"].dt.strftime("%Y-%m-%d")

# Keep the original cell and the best-performing comparison cell.
df = df[
    (
        (df["lat_idx"] == ORIGINAL_CELL[0])
        & (df["lon_idx"] == ORIGINAL_CELL[1])
    )
    |
    (
        (df["lat_idx"] == COMPARISON_CELL[0])
        & (df["lon_idx"] == COMPARISON_CELL[1])
    )
].copy()

# Compare the two timestamp conventions.
df = df[df["offset_hours"].isin([-1, 0])].copy()

df["error"] = (
    df["cams_pm25"] - df["aurn_pm25"]
)

df["absolute_error"] = df["error"].abs()

daily = df.groupby(
    [
        "date",
        "lat_idx",
        "lon_idx",
        "offset_hours"
    ]
).agg(
    matched=("aurn_pm25", "count"),
    MAE=("absolute_error", "mean"),
    RMSE=(
        "error",
        lambda x: np.sqrt(
            (x.dropna() ** 2).mean()
        )
    ),
    bias=("error", "mean")
).reset_index()

daily["cell"] = (
    daily["lat_idx"].astype(str)
    + ","
    + daily["lon_idx"].astype(str)
)

print("\n========== DAILY MAE: ORIGINAL CELL VS COMPARISON CELL ==========")

pivot = daily.pivot_table(
    index="date",
    columns=["cell", "offset_hours"],
    values="MAE"
)

print(
    pivot.to_string(
        float_format=lambda x: f"{x:.3f}"
    )
)

print("\n========== MONTHLY DAILY-MAE AVERAGE ==========")

monthly_daily = daily.groupby(
    ["cell", "offset_hours"]
).agg(
    days=("date", "nunique"),
    average_daily_MAE=("MAE", "mean"),
    worst_daily_MAE=("MAE", "max"),
    average_daily_bias=("bias", "mean")
).reset_index()

print(
    monthly_daily.to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}"
    )
)

# Save detailed results.
daily_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_jun2023_daily_cell_comparison.csv"
)

pivot_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_jun2023_daily_cell_mae_pivot.csv"
)

daily.to_csv(daily_path, index=False)
pivot.to_csv(pivot_path)

print("\nSaved:", daily_path)
print("Saved:", pivot_path)

print("\n========== DAILY COMPARISON COMPLETE ==========")
