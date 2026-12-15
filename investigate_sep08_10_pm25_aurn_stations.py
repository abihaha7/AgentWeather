
import platform
from collections import namedtuple

# Windows compatibility workaround: must run before scientific imports.
platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import pandas as pd
import numpy as np
from pathlib import Path


# ------------------------------------------------------------
# CONFIGURATION
# ------------------------------------------------------------

CAMS_FILE = Path(
    "data/processed/cams_aurn_pm25_validation_sep2023.csv"
)

STATIONS = {
    "Bloomsbury": {
        "file": Path(
            "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
        ),
        "value_col": 17,
        "status_col": 18,
    },
    "Camden": {
        "file": Path(
            "data/raw/uk_air_historical/CA1_2023.csv"
        ),
        "value_col": 14,
        "status_col": 15,
    },
    "Marylebone": {
        "file": Path(
            "data/raw/uk_air_historical/MY1_2023.csv"
        ),
        "value_col": 20,
        "status_col": 21,
    },
}

INVESTIGATION_DATES = [
    "2023-09-06",
    "2023-09-07",
]

OUTPUT_DIR = Path("data/processed")

SUMMARY_OUTPUT = (
    OUTPUT_DIR
    / "cams_aurn_pm25_sep06_07_three_station_summary.csv"
)

HOURLY_OUTPUT = (
    OUTPUT_DIR
    / "cams_aurn_pm25_sep06_07_three_station_hourly.csv"
)


# ------------------------------------------------------------
# LOAD CAMS VALIDATION DATA
# ------------------------------------------------------------

def find_column(dataframe, possible_names, description):
    """Find a column using case-insensitive candidate names."""

    column_lookup = {
        str(column).strip().lower(): column
        for column in dataframe.columns
    }

    for name in possible_names:
        if name.lower() in column_lookup:
            return column_lookup[name.lower()]

    raise ValueError(
        f"Could not identify the {description} column.\n"
        f"Available columns: {list(dataframe.columns)}"
    )


def load_cams_data():

    if not CAMS_FILE.exists():
        raise FileNotFoundError(
            f"CAMS validation file not found: {CAMS_FILE}"
        )

    cams = pd.read_csv(CAMS_FILE)

    timestamp_col = find_column(
        cams,
        [
            "timestamp",
            "cams_timestamp",
            "datetime",
            "time",
        ],
        "timestamp",
    )

    cams_value_col = find_column(
        cams,
        [
            "cams_pm25",
            "cams_value",
            "cams",
            "pm2p5",
        ],
        "CAMS PM2.5",
    )

    cams = cams[[timestamp_col, cams_value_col]].copy()

    cams.columns = ["timestamp", "cams_pm25"]

    cams["timestamp"] = pd.to_datetime(
        cams["timestamp"],
        errors="coerce",
        utc=True,
    )

    cams["cams_pm25"] = pd.to_numeric(
        cams["cams_pm25"],
        errors="coerce",
    )

    cams = cams.dropna(
        subset=["timestamp", "cams_pm25"]
    )

    cams = cams[cams["cams_pm25"] >= 0]

    cams = cams.drop_duplicates(
        subset=["timestamp"],
        keep="first",
    )

    cams = cams.sort_values("timestamp")

    return cams


# ------------------------------------------------------------
# LOAD AND PROCESS AURN STATION DATA
# ------------------------------------------------------------

def load_aurn_station(station_name, config):

    file_path = config["file"]

    if not file_path.exists():
        raise FileNotFoundError(
            f"{station_name} file not found: {file_path}"
        )

    raw = pd.read_csv(
        file_path,
        skiprows=4,
        low_memory=False,
    )

    value_col = config["value_col"]
    status_col = config["status_col"]

    if max(value_col, status_col) >= len(raw.columns):
        raise ValueError(
            f"Expected columns {value_col} and {status_col} "
            f"for {station_name}, but the file only has "
            f"{len(raw.columns)} columns."
        )

    # AURN date is DD-MM-YYYY.
    dates = pd.to_datetime(
        raw.iloc[:, 0].astype(str).str.strip(),
        format="%d-%m-%Y",
        errors="coerce",
    )

    times = raw.iloc[:, 1].astype(str).str.strip()

    # Handle AURN's 24:00 hour-ending notation.
    is_24 = times.eq("24:00")

    times = times.where(~is_24, "00:00")

    timestamps = pd.to_datetime(
        dates.dt.strftime("%Y-%m-%d")
        + " "
        + times,
        format="%Y-%m-%d %H:%M",
        errors="coerce",
    )

    # 24:00 belongs to midnight of the following day.
    timestamps = timestamps + pd.to_timedelta(
        is_24.astype(int),
        unit="D",
    )

    # Subtract exactly one hour using the established convention.
    timestamps = timestamps - pd.Timedelta(hours=1)

    timestamps = timestamps.dt.tz_localize("UTC")

    values = pd.to_numeric(
        raw.iloc[:, value_col],
        errors="coerce",
    )

    statuses = (
        raw.iloc[:, status_col]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    station = pd.DataFrame({
        "timestamp": timestamps,
        "aurn_pm25": values,
        "status": statuses,
    })

    # Keep ratified observations with valid,
    # nonnegative PM2.5 measurements.
    station = station[
        (station["status"] == "R")
        & station["timestamp"].notna()
        & station["aurn_pm25"].notna()
        & (station["aurn_pm25"] >= 0)
    ].copy()

    station = station[
        ["timestamp", "aurn_pm25"]
    ]

    station = station.drop_duplicates(
        subset=["timestamp"],
        keep="first",
    )

    station = station.sort_values("timestamp")

    return station


# ------------------------------------------------------------
# MAIN INVESTIGATION
# ------------------------------------------------------------

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 75)
    print(
        "SEPTEMBER 6-7, 2023: "
        "CAMS PM2.5 THREE-STATION INVESTIGATION"
    )
    print("=" * 75)

    cams = load_cams_data()

    print("\nCAMS data loaded.")
    print(f"Total CAMS observations: {len(cams)}")
    print(f"First timestamp: {cams['timestamp'].min()}")
    print(f"Last timestamp:  {cams['timestamp'].max()}")

    # Restrict CAMS to September 6 and 7.
    cams["date"] = (
        cams["timestamp"]
        .dt.strftime("%Y-%m-%d")
    )

    cams = cams[
        cams["date"].isin(INVESTIGATION_DATES)
    ].copy()

    print(
        f"\nCAMS observations across investigation dates: "
        f"{len(cams)}"
    )

    station_data = {}

    for station_name, config in STATIONS.items():

        station = load_aurn_station(
            station_name,
            config,
        )

        station["date"] = (
            station["timestamp"]
            .dt.strftime("%Y-%m-%d")
        )

        station = station[
            station["date"].isin(INVESTIGATION_DATES)
        ].copy()

        station_data[station_name] = station

        print(
            f"{station_name}: "
            f"{len(station)} ratified observations "
            f"across the two dates"
        )

    summary_rows = []
    hourly_rows = []

    # --------------------------------------------------------
    # COMPARE EACH DATE AND STATION
    # --------------------------------------------------------

    for date in INVESTIGATION_DATES:

        print("\n" + "=" * 75)
        print(f"DATE: {date}")
        print("=" * 75)

        cams_day = cams[
            cams["date"] == date
        ][["timestamp", "cams_pm25"]].copy()

        print(
            f"CAMS observations for date: {len(cams_day)}"
        )

        for station_name, station in station_data.items():

            station_day = station[
                station["date"] == date
            ][["timestamp", "aurn_pm25"]].copy()

            merged = pd.merge(
                cams_day,
                station_day,
                on="timestamp",
                how="inner",
            )

            merged = merged.sort_values("timestamp")

            merged["error"] = (
                merged["cams_pm25"]
                - merged["aurn_pm25"]
            )

            merged["absolute_error"] = (
                merged["error"].abs()
            )

            merged["squared_error"] = (
                merged["error"] ** 2
            )

            matched = len(merged)

            if matched > 0:

                correlation = merged[
                    ["cams_pm25", "aurn_pm25"]
                ].corr().iloc[0, 1]

                mae = merged["absolute_error"].mean()

                rmse = np.sqrt(
                    merged["squared_error"].mean()
                )

                bias = merged["error"].mean()

                cams_mean = merged["cams_pm25"].mean()

                aurn_mean = merged["aurn_pm25"].mean()

            else:

                correlation = np.nan
                mae = np.nan
                rmse = np.nan
                bias = np.nan
                cams_mean = np.nan
                aurn_mean = np.nan

            summary_rows.append({
                "date": date,
                "station": station_name,
                "matched_observations": matched,
                "cams_mean": cams_mean,
                "aurn_mean": aurn_mean,
                "correlation": correlation,
                "MAE": mae,
                "RMSE": rmse,
                "bias": bias,
            })

            print(f"\n{station_name}")
            print("-" * 45)
            print(f"Matched observations: {matched}")

            if matched > 0:
                print(f"CAMS mean:            {cams_mean:.3f}")
                print(f"AURN mean:            {aurn_mean:.3f}")
                print(f"Correlation:          {correlation:.4f}")
                print(f"MAE:                  {mae:.4f}")
                print(f"RMSE:                 {rmse:.4f}")
                print(f"Bias:                 {bias:+.4f}")
            else:
                print("No matched observations for this station and date.")

            # Store every matched hourly observation.
            for _, row in merged.iterrows():

                hourly_rows.append({
                    "date": date,
                    "timestamp": row["timestamp"],
                    "station": station_name,
                    "cams_pm25": row["cams_pm25"],
                    "aurn_pm25": row["aurn_pm25"],
                    "error": row["error"],
                    "absolute_error": row["absolute_error"],
                })

    # --------------------------------------------------------
    # SAVE OUTPUT FILES
    # --------------------------------------------------------

    summary = pd.DataFrame(summary_rows)

    hourly = pd.DataFrame(hourly_rows)

    summary.to_csv(
        SUMMARY_OUTPUT,
        index=False,
    )

    hourly.to_csv(
        HOURLY_OUTPUT,
        index=False,
    )

    print("\n" + "=" * 75)
    print("FINAL SEPTEMBER 6-7 SUMMARY")
    print("=" * 75)

    if not summary.empty:
        print(
            summary.to_string(
                index=False,
                float_format=lambda value: f"{value:.4f}",
            )
        )

    print("\nOutput files saved:")
    print(SUMMARY_OUTPUT)
    print(HOURLY_OUTPUT)

    print("\nInvestigation completed.")


if __name__ == "__main__":
    main()
