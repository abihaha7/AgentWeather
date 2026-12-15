
import platform
from collections import namedtuple

# ---------------------------------------------------------
# WINDOWS COMPATIBILITY WORKAROUND
# ---------------------------------------------------------

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

# ---------------------------------------------------------
# IMPORTS
# ---------------------------------------------------------

import tempfile
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

YEAR = 2023

LAT_INDEX = 215
LON_INDEX = 248

CAMS_ARCHIVE = Path(
    "data/raw/cams_test/cams_pm25_2023_10_ranged.nc"
)

AURN_FILES = {
    "Bloomsbury": {
        "file": Path(
            "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
        ),
        "value_col": 17,
        "status_col": 18
    },
    "Camden Kerbside": {
        "file": Path(
            "data/raw/uk_air_historical/CA1_2023.csv"
        ),
        "value_col": 14,
        "status_col": 15
    },
    "Marylebone Road": {
        "file": Path(
            "data/raw/uk_air_historical/MY1_2023.csv"
        ),
        "value_col": 20,
        "status_col": 21
    }
}

OUTPUT_DIR = Path("data/processed")

# Investigate two specific dates only.
INVESTIGATION_DATES = {
    "2023-10-12",
    "2023-10-27"
}

# Broad boundaries; exact dates are filtered separately.
START_DATE = pd.Timestamp(
    "2023-10-12 00:00:00",
    tz="UTC"
)

END_DATE = pd.Timestamp(
    "2023-10-28 00:00:00",
    tz="UTC"
)


# ---------------------------------------------------------
# DATE FILTER HELPER
# ---------------------------------------------------------

def filter_investigation_dates(frame):

    dates = frame["timestamp"].dt.strftime("%Y-%m-%d")

    return frame[
        dates.isin(INVESTIGATION_DATES)
    ].copy()


# ---------------------------------------------------------
# LOAD CAMS
# ---------------------------------------------------------

def load_cams():

    print("\nLoading October CAMS data...")

    with zipfile.ZipFile(CAMS_ARCHIVE, "r") as archive:

        members = [
            name for name in archive.namelist()
            if name.endswith(".nc")
        ]

        if len(members) != 1:
            raise ValueError(
                f"Expected one NetCDF member, found: {members}"
            )

        member = members[0]

        print("NetCDF member:", member)

        # Extract to temporary disk storage.
        with tempfile.TemporaryDirectory(
            prefix="cams_oct_investigation_"
        ) as temp_dir:

            netcdf_path = archive.extract(
                member,
                path=temp_dir
            )

            with xr.open_dataset(netcdf_path) as dataset:

                values = dataset["pm2p5"].isel(
                    lat=LAT_INDEX,
                    lon=LON_INDEX
                ).values

                timestamps = pd.to_datetime(
                    dataset["time"].values,
                    utc=True
                )

                cams = pd.DataFrame({
                    "timestamp": timestamps,
                    "cams_pm25": np.asarray(
                        values,
                        dtype=float
                    )
                })

    cams = cams.dropna(
        subset=["cams_pm25"]
    ).copy()

    cams = cams[
        (cams["timestamp"] >= START_DATE) &
        (cams["timestamp"] < END_DATE)
    ].copy()

    # Retain October 12 and October 27 only.
    cams = filter_investigation_dates(cams)

    cams = cams.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    print("CAMS observations:", len(cams))

    print(
        "CAMS period:",
        cams["timestamp"].min(),
        "to",
        cams["timestamp"].max()
    )

    print("\nCAMS observations by investigation date:")

    print(
        cams.groupby(
            cams["timestamp"].dt.strftime("%Y-%m-%d")
        ).size().to_string()
    )

    return cams


# ---------------------------------------------------------
# LOAD ONE AURN STATION
# ---------------------------------------------------------

def load_aurn_station(station_name, config):

    file_path = config["file"]

    print(f"\nLoading {station_name}...")

    if not file_path.exists():
        raise FileNotFoundError(file_path)

    raw = pd.read_csv(
        file_path,
        skiprows=4
    )

    dates = raw.iloc[:, 0].astype(str).str.strip()
    times = raw.iloc[:, 1].astype(str).str.strip()

    # AURN 24:00 handling.
    is_24 = times.eq("24:00")

    normalized_times = times.where(
        ~is_24,
        "00:00"
    )

    timestamps = pd.to_datetime(
        dates + " " + normalized_times,
        format="%d-%m-%Y %H:%M",
        errors="coerce"
    )

    # Convert 24:00 to next midnight.
    timestamps = timestamps + pd.to_timedelta(
        is_24.astype(int),
        unit="D"
    )

    # Convert hour-ending timestamp to hour-start.
    timestamps = timestamps - pd.Timedelta(hours=1)

    values = pd.to_numeric(
        raw.iloc[:, config["value_col"]],
        errors="coerce"
    )

    status = raw.iloc[:, config["status_col"]].astype(
        str
    ).str.strip()

    station = pd.DataFrame({
        "timestamp": timestamps,
        "aurn_pm25": values,
        "status": status
    })

    raw_count = len(station)

    station = station.dropna(
        subset=["timestamp", "aurn_pm25"]
    )

    numeric_count = len(station)

    # Keep ratified, non-negative measurements.
    station = station[
        (station["status"] == "R") &
        (station["aurn_pm25"] >= 0)
    ].copy()

    ratified_count = len(station)

    station["timestamp"] = (
        station["timestamp"].dt.tz_localize("UTC")
    )

    station = station[
        (station["timestamp"] >= START_DATE) &
        (station["timestamp"] < END_DATE)
    ].copy()

    # Retain October 12 and October 27 only.
    station = filter_investigation_dates(station)

    station = station.drop(
        columns=["status"]
    )

    station = station.sort_values(
        "timestamp"
    )

    station = station.drop_duplicates(
        subset=["timestamp"],
        keep="first"
    ).reset_index(drop=True)

    print("Raw source rows:", raw_count)
    print(
        "Numeric observations before ratification:",
        numeric_count
    )
    print(
        "Ratified observations in full source:",
        ratified_count
    )
    print(
        "Ratified observations on investigation dates:",
        len(station)
    )

    print("\nStation observations by date:")

    if not station.empty:
        print(
            station.groupby(
                station["timestamp"].dt.strftime("%Y-%m-%d")
            ).size().to_string()
        )
    else:
        print("No ratified observations found.")

    return station


# ---------------------------------------------------------
# CALCULATE METRICS
# ---------------------------------------------------------

def calculate_metrics(frame):

    if len(frame) == 0:

        return {
            "observations": 0,
            "cams_mean": np.nan,
            "aurn_mean": np.nan,
            "correlation": np.nan,
            "MAE": np.nan,
            "RMSE": np.nan,
            "bias": np.nan
        }

    cams = frame["cams_pm25"].to_numpy(dtype=float)

    aurn = frame["aurn_pm25"].to_numpy(dtype=float)

    errors = cams - aurn

    # Correlation is undefined if either series is constant.
    correlation = (
        np.corrcoef(cams, aurn)[0, 1]
        if len(frame) > 1
        and np.std(cams) > 0
        and np.std(aurn) > 0
        else np.nan
    )

    return {
        "observations": len(frame),
        "cams_mean": np.mean(cams),
        "aurn_mean": np.mean(aurn),
        "correlation": correlation,
        "MAE": np.mean(np.abs(errors)),
        "RMSE": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors)
    }


# ---------------------------------------------------------
# MAIN INVESTIGATION
# ---------------------------------------------------------

def main():

    print("=" * 70)

    print(
        "OCTOBER 12 AND 27, 2023 "
        "PM2.5 MULTI-STATION INVESTIGATION"
    )

    print("=" * 70)

    print(
        "Investigation dates:",
        ", ".join(sorted(INVESTIGATION_DATES))
    )

    if not CAMS_ARCHIVE.exists():
        raise FileNotFoundError(CAMS_ARCHIVE)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    cams = load_cams()

    if cams.empty:
        raise ValueError(
            "No CAMS observations found for the investigation dates."
        )

    all_matches = []

    daily_rows = []

    # -----------------------------------------------------
    # PROCESS EACH STATION
    # -----------------------------------------------------

    for station_name, config in AURN_FILES.items():

        aurn = load_aurn_station(
            station_name,
            config
        )

        matched = cams.merge(
            aurn,
            on="timestamp",
            how="inner"
        )

        matched["station"] = station_name

        matched["date"] = (
            matched["timestamp"].dt.strftime("%Y-%m-%d")
        )

        matched["hour"] = (
            matched["timestamp"].dt.hour
        )

        matched["error"] = (
            matched["cams_pm25"] -
            matched["aurn_pm25"]
        )

        matched["absolute_error"] = (
            matched["error"].abs()
        )

        print("\n" + "-" * 70)

        print(station_name.upper())

        print("-" * 70)

        print("Matched observations:", len(matched))

        # Overall station metrics.
        overall = calculate_metrics(matched)

        print("\nOverall station metrics:")

        for key, value in overall.items():
            print(f"{key}: {value}")

        # Daily metrics.
        for date in sorted(INVESTIGATION_DATES):

            group = matched[
                matched["date"] == date
            ]

            metrics = calculate_metrics(group)

            daily_rows.append({
                "station": station_name,
                "date": date,
                **metrics
            })

        # Save detailed hourly matched observations.
        all_matches.append(matched)

    # -----------------------------------------------------
    # COMBINE AND EXPORT RESULTS
    # -----------------------------------------------------

    if not all_matches:
        raise ValueError(
            "No station results were produced."
        )

    combined = pd.concat(
        all_matches,
        ignore_index=True
    )

    combined_file = OUTPUT_DIR / (
        "oct2023_pm25_oct12_27_matched_station_observations.csv"
    )

    combined.to_csv(
        combined_file,
        index=False
    )

    daily = pd.DataFrame(
        daily_rows
    )

    daily_file = OUTPUT_DIR / (
        "oct2023_pm25_oct12_27_daily_station_metrics.csv"
    )

    daily.to_csv(
        daily_file,
        index=False
    )

    # -----------------------------------------------------
    # DAILY METRICS TABLE
    # -----------------------------------------------------

    print("\n" + "=" * 70)

    print("DAILY CAMS-AURN METRICS BY STATION")

    print("=" * 70)

    print(
        daily.to_string(index=False)
    )

    # -----------------------------------------------------
    # HOURLY MEANS BY STATION AND DATE
    # -----------------------------------------------------

    hourly = combined.groupby(
        ["station", "date", "hour"]
    ).agg(
        observations=("error", "count"),
        cams_pm25=("cams_pm25", "mean"),
        aurn_pm25=("aurn_pm25", "mean"),
        MAE=("absolute_error", "mean"),
        bias=("error", "mean")
    ).reset_index()

    hourly_file = OUTPUT_DIR / (
        "oct2023_pm25_oct12_27_hourly_station_comparison.csv"
    )

    hourly.to_csv(
        hourly_file,
        index=False
    )

    print("\n" + "=" * 70)

    print("HOURLY COMPARISON — OCTOBER 12 AND 27")

    print("=" * 70)

    print(
        hourly.to_string(index=False)
    )

    # -----------------------------------------------------
    # CAMS DAILY MEANS
    # -----------------------------------------------------

    cams_daily = cams.copy()

    cams_daily["date"] = (
        cams_daily["timestamp"].dt.strftime("%Y-%m-%d")
    )

    cams_daily_summary = cams_daily.groupby(
        "date"
    ).agg(
        cams_observations=("cams_pm25", "count"),
        cams_mean=("cams_pm25", "mean"),
        cams_min=("cams_pm25", "min"),
        cams_max=("cams_pm25", "max")
    ).reset_index()

    print("\n" + "=" * 70)

    print("CAMS DAILY SUMMARY")

    print("=" * 70)

    print(
        cams_daily_summary.to_string(index=False)
    )

    # -----------------------------------------------------
    # STATION COVERAGE SUMMARY
    # -----------------------------------------------------

    print("\n" + "=" * 70)

    print("STATION COVERAGE BY DATE")

    print("=" * 70)

    coverage = combined.groupby(
        ["station", "date"]
    ).size().unstack(
        fill_value=0
    )

    print(
        coverage.to_string()
    )

    # -----------------------------------------------------
    # EXPORT SUMMARY
    # -----------------------------------------------------

    print("\nSaved investigation files:")

    print(combined_file)

    print(daily_file)

    print(hourly_file)

    print(
        "\nOCTOBER 12 AND 27 INVESTIGATION COMPLETE"
    )


if __name__ == "__main__":
    main()
