
import platform
from collections import namedtuple

# Windows compatibility workaround: run before pandas/NumPy imports.
platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import numpy as np
import pandas as pd
from pathlib import Path


# ------------------------------------------------------------
# CONFIGURATION
# ------------------------------------------------------------

DATE_TO_CHECK = "2023-08-24"

CAMS_FILE = Path(
    "data/processed/cams_aurn_pm25_validation_aug2023.csv"
)

STATIONS = {
    "Bloomsbury": {
        "file": "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv",
        "value_col": 17,
        "status_col": 18,
    },
    "Camden": {
        "file": "data/raw/uk_air_historical/CA1_2023.csv",
        "value_col": 14,
        "status_col": 15,
    },
    "Marylebone": {
        "file": "data/raw/uk_air_historical/MY1_2023.csv",
        "value_col": 20,
        "status_col": 21,
    },
}


# ------------------------------------------------------------
# LOAD CAMS AUGUST 24
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("AUGUST 24, 2023 — CAMS VS THREE AURN STATIONS")
print("=" * 70)

if not CAMS_FILE.exists():
    raise FileNotFoundError(CAMS_FILE)

cams = pd.read_csv(CAMS_FILE)

cams["timestamp"] = pd.to_datetime(
    cams["timestamp"],
    utc=True
)

cams = cams[
    cams["timestamp"].dt.strftime("%Y-%m-%d") == DATE_TO_CHECK
][["timestamp", "cams_pm25"]].copy()

cams = cams.sort_values("timestamp")

print("\nCAMS observations:", len(cams))

if len(cams) == 0:
    raise RuntimeError("No CAMS observations found for August 24.")


# ------------------------------------------------------------
# LOAD AND PREPARE AURN STATIONS
# ------------------------------------------------------------

station_data = {}

for station_name, config in STATIONS.items():

    path = Path(config["file"])

    if not path.exists():
        raise FileNotFoundError(path)

    raw = pd.read_csv(
        path,
        skiprows=4,
        low_memory=False
    )

    data = pd.DataFrame({
        "date_raw": raw.iloc[:, 0].astype(str).str.strip(),
        "time_raw": raw.iloc[:, 1].astype(str).str.strip(),
        "aurn_pm25": pd.to_numeric(
            raw.iloc[:, config["value_col"]],
            errors="coerce"
        ),
        "status": raw.iloc[:, config["status_col"]]
            .astype(str)
            .str.strip()
    })

    # Convert hour-ending 24:00 into next-day 00:00.
    is_24 = data["time_raw"].str.match(
        r"^24:00(?::00)?$",
        na=False
    )

    data["time_clean"] = data["time_raw"].where(
        ~is_24,
        "00:00"
    )

    data["timestamp"] = pd.to_datetime(
        data["date_raw"] + " " + data["time_clean"],
        format="%d-%m-%Y %H:%M",
        errors="coerce"
    )

    data.loc[is_24, "timestamp"] = (
        data.loc[is_24, "timestamp"]
        + pd.Timedelta(days=1)
    )

    # Established AURN hour-ending to hour-starting conversion.
    data["timestamp"] = (
        data["timestamp"] - pd.Timedelta(hours=1)
    )

    data["timestamp"] = (
        data["timestamp"].dt.tz_localize("UTC")
    )

    # Keep ratified, numeric, non-negative observations.
    data = data.dropna(
        subset=["timestamp", "aurn_pm25"]
    )

    data = data[
        (data["status"] == "R")
        & (data["aurn_pm25"] >= 0)
    ].copy()

    data = data[
        data["timestamp"].dt.strftime("%Y-%m-%d")
        == DATE_TO_CHECK
    ].copy()

    if data["timestamp"].duplicated().any():
        raise ValueError(
            f"Duplicate timestamps in {station_name}."
        )

    data = data.sort_values("timestamp")

    station_data[station_name] = data[
        ["timestamp", "aurn_pm25"]
    ]

    print(
        f"\n{station_name}: "
        f"{len(data)} ratified observations"
    )

    if len(data):
        print(
            "  Mean PM2.5:",
            f"{data['aurn_pm25'].mean():.3f} µg/m³"
        )


# ------------------------------------------------------------
# COMPARE CAMS WITH EACH AURN STATION
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("STATION COMPARISON")
print("=" * 70)

for station_name, station in station_data.items():

    comparison = cams.merge(
        station,
        on="timestamp",
        how="inner",
        validate="one_to_one"
    )

    if comparison.empty:
        print(f"\n{station_name}: no matched observations")
        continue

    comparison["error"] = (
        comparison["cams_pm25"]
        - comparison["aurn_pm25"]
    )

    comparison["absolute_error"] = (
        comparison["error"].abs()
    )

    print(f"\n{station_name}")
    print("-" * 50)
    print("Matched observations:", len(comparison))
    print(
        "CAMS mean:",
        f"{comparison['cams_pm25'].mean():.3f}"
    )
    print(
        "AURN mean:",
        f"{comparison['aurn_pm25'].mean():.3f}"
    )
    print(
        "Correlation:",
        f"{comparison['cams_pm25'].corr(comparison['aurn_pm25']):.4f}"
    )
    print(
        "MAE:",
        f"{comparison['absolute_error'].mean():.4f}"
    )
    print(
        "RMSE:",
        f"{np.sqrt(np.mean(comparison['error'] ** 2)):.4f}"
    )
    print(
        "Bias:",
        f"{comparison['error'].mean():.4f}"
    )


# ------------------------------------------------------------
# HOURLY COMPARISON
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("HOURLY CAMS AND AURN VALUES")
print("=" * 70)

hourly = cams.copy()

for station_name, station in station_data.items():

    hourly = hourly.merge(
        station.rename(
            columns={"aurn_pm25": station_name}
        ),
        on="timestamp",
        how="left",
        validate="one_to_one"
    )

columns = ["timestamp", "cams_pm25"] + list(STATIONS.keys())

print(
    hourly[columns].to_string(
        index=False,
        na_rep="MISSING"
    )
)

print("\nInvestigation complete.")
