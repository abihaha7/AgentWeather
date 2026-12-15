
import os
import numpy as np
import pandas as pd

INPUT_PATH = (
    "data/processed/"
    "cams_aurn_pm25_jun2023_spatial_hourly.csv"
)

OUTPUT_DIR = "data/processed"

CELLS = {
    "original_215_248": (215, 248),
    "alternative_216_247": (216, 247)
}

OFFSETS = [-1, 0, 1]

print("\n========== JUNE 12 HOURLY CELL COMPARISON ==========")

df = pd.read_csv(INPUT_PATH)

df["cams_timestamp"] = pd.to_datetime(
    df["cams_timestamp"],
    utc=True
)

df["date"] = df["cams_timestamp"].dt.strftime("%Y-%m-%d")

# Select June 12 and the two cells under investigation.
df = df[
    (df["date"] == "2023-06-12")
    & df.apply(
        lambda row: (
            row["lat_idx"],
            row["lon_idx"]
        ) in CELLS.values(),
        axis=1
    )
    & df["offset_hours"].isin(OFFSETS)
].copy()

if df.empty:
    raise RuntimeError("No June 12 comparison records found.")

df["cell"] = df.apply(
    lambda row: next(
        name
        for name, indices in CELLS.items()
        if indices == (
            row["lat_idx"],
            row["lon_idx"]
        )
    ),
    axis=1
)

df["error"] = (
    df["cams_pm25"] - df["aurn_pm25"]
)

df["absolute_error"] = df["error"].abs()

# Each row represents one CAMS timestamp and one grid cell.
hourly = df.pivot_table(
    index=["cams_timestamp", "cell"],
    columns="offset_hours",
    values=[
        "cams_pm25",
        "aurn_pm25",
        "error",
        "absolute_error"
    ],
    aggfunc="first"
)

hourly.columns = [
    f"{metric}_offset_{offset:+d}h"
    for metric, offset in hourly.columns
]

hourly = hourly.reset_index()

# CAMS concentration is identical across offsets for a given cell.
# Keep one CAMS column for clarity.
for offset in [-1, 1]:
    column = f"cams_pm25_offset_{offset:+d}h"

    if column in hourly.columns:
        hourly = hourly.drop(columns=column)

hourly = hourly.rename(
    columns={"cams_pm25_offset_+0h": "cams_pm25"}
)

hourly = hourly.sort_values(
    ["cell", "cams_timestamp"]
)

print("\n========== HOURLY COMPARISON ==========")

with pd.option_context(
    "display.max_rows", 100,
    "display.max_columns", 30,
    "display.width", 240
):
    print(
        hourly.to_string(
            index=False,
            float_format=lambda x: f"{x:.3f}"
        )
    )

# Summarise the morning, afternoon and night periods.
hourly["hour"] = pd.to_datetime(
    hourly["cams_timestamp"],
    utc=True
).dt.hour

hourly["period"] = pd.cut(
    hourly["hour"],
    bins=[-1, 5, 11, 20, 23],
    labels=[
        "00:00-05:00",
        "06:00-11:00",
        "12:00-20:00",
        "21:00-23:00"
    ]
)

period_rows = []

for cell in CELLS:
    for offset in OFFSETS:

        error_column = f"error_offset_{offset:+d}h"

        part = hourly[
            hourly["cell"] == cell
        ].copy()

        for period, group in part.groupby(
            "period",
            observed=False
        ):

            errors = group[error_column].dropna()

            if errors.empty:
                continue

            period_rows.append({
                "cell": cell,
                "offset_hours": offset,
                "period": str(period),
                "matched": len(errors),
                "MAE": errors.abs().mean(),
                "RMSE": np.sqrt((errors ** 2).mean()),
                "bias": errors.mean()
            })

period_summary = pd.DataFrame(period_rows)

print("\n========== PERIOD-LEVEL ERROR SUMMARY ==========")

print(
    period_summary.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    )
)

# Save both outputs.
hourly_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_jun12_two_cells_hourly.csv"
)

period_path = os.path.join(
    OUTPUT_DIR,
    "cams_aurn_pm25_jun12_two_cells_period_summary.csv"
)

hourly.to_csv(hourly_path, index=False)
period_summary.to_csv(period_path, index=False)

print("\nSaved hourly comparison:", hourly_path)
print("Saved period summary:", period_path)

print("\n========== COMPARISON COMPLETE ==========")
print("Original source measurements were not modified.")
