
import platform
from collections import namedtuple

# Windows compatibility workaround: run before scientific imports.
platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)
platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import pandas as pd
from pathlib import Path

BASE = Path("data/raw/uk_air_historical")
OUTPUT = Path("data/processed")

OUTPUT.mkdir(parents=True, exist_ok=True)

STATIONS = {
    "Bloomsbury": {
        "file": BASE / "CLL2_2023_hourly_site.csv",
        "value_col": 17,
        "status_col": 18,
    },
    "Camden_Kerbside": {
        "file": BASE / "CA1_2023.csv",
        "value_col": 14,
        "status_col": 15,
    },
    "Marylebone_Road": {
        "file": BASE / "MY1_2023.csv",
        "value_col": 20,
        "status_col": 21,
    },
}

START = pd.Timestamp("2023-06-11 00:00:00")
END = pd.Timestamp("2023-06-14 00:00:00")


def load_station(name, config):
    path = config["file"]

    if not path.exists():
        raise FileNotFoundError(f"Missing station file: {path}")

    df = pd.read_csv(path, skiprows=4, low_memory=False)

    values = pd.to_numeric(
        df.iloc[:, config["value_col"]],
        errors="coerce"
    )

    status = (
        df.iloc[:, config["status_col"]]
        .astype(str)
        .str.strip()
    )

    dates = pd.to_datetime(
        df["Date"],
        format="%d-%m-%Y",
        errors="coerce"
    )

    times = df["time"].astype(str).str.strip()
    is_24 = times.eq("24:00")

    # Convert 24:00 to 00:00 on the following date.
    normalized_times = times.where(~is_24, "00:00")

    timestamps = pd.to_datetime(
        dates.dt.strftime("%Y-%m-%d") + " " + normalized_times,
        errors="coerce"
    )

    timestamps.loc[is_24] += pd.Timedelta(days=1)

    # AURN timestamps are hour-ending: convert to hour-start.
    timestamps = timestamps - pd.Timedelta(hours=1)

    result = pd.DataFrame({
        "timestamp": timestamps,
        "station": name,
        "pm25": values,
        "status": status,
    })

    # Retain only valid ratified measurements.
    result = result[
        result["timestamp"].notna()
        & result["pm25"].notna()
        & (result["pm25"] >= 0)
        & (result["status"] == "R")
    ].copy()

    result = result[
        (result["timestamp"] >= START)
        & (result["timestamp"] < END)
    ]

    result = result.sort_values("timestamp")

    if result["timestamp"].duplicated().any():
        raise ValueError(f"Duplicate timestamps found for {name}")

    print(f"\n{name}")
    print(f"Ratified June 11–13 observations: {len(result)}")
    print(f"Missing hours: {72 - len(result)}")

    return result[["timestamp", "station", "pm25"]]


# Load all three monitoring stations.
station_data = []

for name, config in STATIONS.items():
    station_data.append(load_station(name, config))

combined = pd.concat(station_data, ignore_index=True)

# One row per timestamp, one column per station.
hourly = combined.pivot(
    index="timestamp",
    columns="station",
    values="pm25"
).reset_index()

station_columns = list(STATIONS.keys())

print("\n" + "=" * 75)
print("JUNE 11–13 HOURLY COMPARISON")
print("=" * 75)

print(hourly.to_string(index=False))

# Overall station statistics.
print("\n" + "=" * 75)
print("OVERALL STATION SUMMARY")
print("=" * 75)

for station in station_columns:
    series = hourly[station].dropna()

    print(f"\n{station}")
    print(f"Valid hours: {len(series)}")
    print(f"Mean: {series.mean():.3f}")
    print(f"Median: {series.median():.3f}")
    print(f"Minimum: {series.min():.3f}")
    print(f"Maximum: {series.max():.3f}")

# Daily station summaries.
hourly["date"] = hourly["timestamp"].dt.date

daily = (
    hourly.groupby("date")[station_columns]
    .agg(["count", "mean", "min", "max"])
)

print("\n" + "=" * 75)
print("DAILY STATION SUMMARY")
print("=" * 75)

print(daily.to_string())

# Compare June 12 hourly patterns.
june12 = hourly[
    hourly["timestamp"].dt.date == pd.Timestamp("2023-06-12").date()
].copy()

print("\n" + "=" * 75)
print("JUNE 12 HOURLY PATTERN")
print("=" * 75)

print(june12[["timestamp"] + station_columns].to_string(index=False))

# Save outputs.
hourly_path = OUTPUT / "aurn_pm25_june11_13_three_stations.csv"
daily_path = OUTPUT / "aurn_pm25_june11_13_daily_summary.csv"
june12_path = OUTPUT / "aurn_pm25_june12_three_stations.csv"

hourly.to_csv(hourly_path, index=False)
daily.to_csv(daily_path)
june12.to_csv(june12_path, index=False)

print("\nSaved:")
print(hourly_path)
print(daily_path)
print(june12_path)

print("\nStation comparison completed.")
