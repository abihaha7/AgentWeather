
import platform
from collections import namedtuple

# ---------------------------------------------------------
# WINDOWS COMPATIBILITY WORKAROUND
# Must run before scientific imports.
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
MONTH = 10

CAMS_ARCHIVE = Path(
    "data/raw/cams_test/cams_pm25_2023_10_ranged.nc"
)

AURN_FILE = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

OUTPUT_DIR = Path("data/processed")

LAT_INDEX = 215
LON_INDEX = 248

OFFSETS = [-1, 0, 1]


# ---------------------------------------------------------
# METRIC CALCULATION
# ---------------------------------------------------------

def calculate_metrics(frame):

    cams = frame["cams_pm25"].to_numpy(dtype=float)
    aurn = frame["aurn_pm25"].to_numpy(dtype=float)

    errors = cams - aurn

    return {
        "observations": len(frame),
        "correlation": np.corrcoef(cams, aurn)[0, 1],
        "MAE": np.mean(np.abs(errors)),
        "RMSE": np.sqrt(np.mean(errors ** 2)),
        "bias": np.mean(errors)
    }


# ---------------------------------------------------------
# LOAD CAMS DATA
# Memory-safe extraction to temporary disk storage.
# ---------------------------------------------------------

def load_cams():

    print("\nLoading October CAMS archive...")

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

        # Extract NetCDF to temporary disk storage.
        # Avoid reading the entire compressed member into RAM.
        with tempfile.TemporaryDirectory(
            prefix="cams_oct2023_"
        ) as temp_dir:

            netcdf_path = archive.extract(
                member,
                path=temp_dir
            )

            print("Extracted NetCDF to temporary storage.")
            print("Opening NetCDF dataset...")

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
                    "cams_timestamp": timestamps,
                    "cams_pm25": np.asarray(
                        values,
                        dtype=float
                    )
                })

    cams = cams.dropna(
        subset=["cams_pm25"]
    ).copy()

    cams = cams.sort_values(
        "cams_timestamp"
    ).reset_index(drop=True)

    print("CAMS observations:", len(cams))

    print(
        "CAMS time range:",
        cams["cams_timestamp"].min(),
        "to",
        cams["cams_timestamp"].max()
    )

    return cams


# ---------------------------------------------------------
# LOAD FULL-YEAR AURN DATA
# ---------------------------------------------------------

def load_aurn():

    print("\nLoading full-year AURN Bloomsbury data...")

    raw = pd.read_csv(
        AURN_FILE,
        skiprows=4
    )

    # PM2.5 value column 17; status column 18.
    dates = raw.iloc[:, 0].astype(str).str.strip()
    times = raw.iloc[:, 1].astype(str).str.strip()

    # Handle AURN 24:00 convention.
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

    # AURN reports hour-ending timestamps.
    # Subtract one hour exactly once.
    timestamps = timestamps - pd.Timedelta(hours=1)

    values = pd.to_numeric(
        raw.iloc[:, 17],
        errors="coerce"
    )

    status = raw.iloc[:, 18].astype(str).str.strip()

    aurn = pd.DataFrame({
        "aurn_timestamp": timestamps,
        "aurn_pm25": values,
        "status": status
    })

    # Remove missing timestamps and pollutant values.
    aurn = aurn.dropna(
        subset=[
            "aurn_timestamp",
            "aurn_pm25"
        ]
    )

    # Retain only ratified, non-negative 2023 observations.
    aurn = aurn[
        (aurn["status"] == "R") &
        (aurn["aurn_pm25"] >= 0) &
        (aurn["aurn_timestamp"].dt.year == YEAR)
    ].copy()

    # Interpret AURN timestamps as UTC.
    aurn["aurn_timestamp"] = (
        aurn["aurn_timestamp"].dt.tz_localize("UTC")
    )

    aurn = aurn.drop(
        columns=["status"]
    )

    aurn = aurn.sort_values(
        "aurn_timestamp"
    )

    aurn = aurn.drop_duplicates(
        subset=["aurn_timestamp"],
        keep="first"
    ).reset_index(drop=True)

    print(
        "Full-year ratified AURN observations:",
        len(aurn)
    )

    print(
        "AURN time range:",
        aurn["aurn_timestamp"].min(),
        "to",
        aurn["aurn_timestamp"].max()
    )

    return aurn


# ---------------------------------------------------------
# MAIN ALIGNMENT ANALYSIS
# ---------------------------------------------------------

def main():

    print("=" * 65)
    print("OCTOBER 2023 PM2.5 TIMESTAMP ALIGNMENT SENSITIVITY")
    print("=" * 65)

    # Verify input files.
    if not CAMS_ARCHIVE.exists():
        raise FileNotFoundError(CAMS_ARCHIVE)

    if not AURN_FILE.exists():
        raise FileNotFoundError(AURN_FILE)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Load source data.
    cams = load_cams()
    aurn = load_aurn()

    # Restrict CAMS to October 2023.
    start = pd.Timestamp(
        f"{YEAR}-{MONTH:02d}-01",
        tz="UTC"
    )

    end = start + pd.offsets.MonthBegin(1)

    cams = cams[
        (cams["cams_timestamp"] >= start) &
        (cams["cams_timestamp"] < end)
    ].copy()

    print(
        "\nOctober CAMS observations:",
        len(cams)
    )

    # -----------------------------------------------------
    # CREATE THREE OFFSET COMPARISONS
    # -----------------------------------------------------

    comparisons = {}
    matched_counts = {}

    for offset in OFFSETS:

        shifted = aurn.copy()

        # Offset definition:
        # -1h: CAMS time t compared with AURN time t-1h.
        #  0h: CAMS time t compared with AURN time t.
        # +1h: CAMS time t compared with AURN time t+1h.
        #
        # Shift only the comparison key.
        # Preserve the original AURN timestamp.

        shifted["comparison_timestamp"] = (
            shifted["aurn_timestamp"] -
            pd.Timedelta(hours=offset)
        )

        merged = cams.merge(
            shifted,
            left_on="cams_timestamp",
            right_on="comparison_timestamp",
            how="inner"
        )

        merged = merged.sort_values(
            "cams_timestamp"
        ).reset_index(drop=True)

        comparisons[offset] = merged

        matched_counts[offset] = len(merged)

    # -----------------------------------------------------
    # COMMON TIMESTAMP INTERSECTION
    # -----------------------------------------------------

    common_timestamps = set(
        cams["cams_timestamp"]
    )

    for offset in OFFSETS:

        common_timestamps &= set(
            comparisons[offset]["cams_timestamp"]
        )

    common_timestamps = sorted(
        common_timestamps
    )

    print(
        "\nMatched observations before common intersection:"
    )

    for offset in OFFSETS:

        print(
            f"{offset:+d}h: {matched_counts[offset]}"
        )

    print(
        "\nCommon original CAMS timestamps across all offsets:",
        len(common_timestamps)
    )

    if not common_timestamps:
        raise ValueError(
            "No common timestamps across the three offsets."
        )

    # -----------------------------------------------------
    # METRICS AND THREE ALIGNMENT EXPORTS
    # -----------------------------------------------------

    diagnostic_rows = []

    for offset in OFFSETS:

        result = comparisons[offset]

        result = result[
            result["cams_timestamp"].isin(
                common_timestamps
            )
        ].copy()

        result = result.sort_values(
            "cams_timestamp"
        ).reset_index(drop=True)

        metrics = calculate_metrics(result)

        diagnostic_rows.append({
            "offset_hours": offset,
            **metrics
        })

        output_file = OUTPUT_DIR / (
            f"cams_aurn_alignment_oct2023_shift_{offset:+d}h.csv"
        )

        result.to_csv(
            output_file,
            index=False
        )

        print(
            f"\nSaved {output_file} "
            f"({len(result)} rows)"
        )

    # -----------------------------------------------------
    # OFFSET DIAGNOSTIC CSV
    # -----------------------------------------------------

    diagnostic = pd.DataFrame(
        diagnostic_rows
    )

    diagnostic_file = OUTPUT_DIR / (
        "cams_aurn_alignment_diagnostic_oct2023.csv"
    )

    diagnostic.to_csv(
        diagnostic_file,
        index=False
    )

    print("\n" + "=" * 65)

    print(
        "OCTOBER OFFSET COMPARISON — COMMON TIMESTAMPS"
    )

    print("=" * 65)

    print(
        diagnostic.to_string(index=False)
    )

    # -----------------------------------------------------
    # SAME-TIMESTAMP 0H EXPORT
    # -----------------------------------------------------

    same_timestamp = comparisons[0]

    same_timestamp = same_timestamp[
        same_timestamp["cams_timestamp"].isin(
            common_timestamps
        )
    ].copy()

    same_timestamp = same_timestamp.sort_values(
        "cams_timestamp"
    ).reset_index(drop=True)

    same_file = OUTPUT_DIR / (
        "cams_aurn_alignment_oct2023_same_timestamp.csv"
    )

    same_timestamp.to_csv(
        same_file,
        index=False
    )

    # -----------------------------------------------------
    # HOURLY SUMMARY FOR 0H COMPARISON
    # -----------------------------------------------------

    same_timestamp["hour"] = (
        same_timestamp["cams_timestamp"].dt.hour
    )

    same_timestamp["error"] = (
        same_timestamp["cams_pm25"] -
        same_timestamp["aurn_pm25"]
    )

    same_timestamp["absolute_error"] = (
        same_timestamp["error"].abs()
    )

    hourly = same_timestamp.groupby(
        "hour"
    ).agg(
        observations=("error", "count"),
        mean_cams=("cams_pm25", "mean"),
        mean_aurn=("aurn_pm25", "mean"),
        MAE=("absolute_error", "mean"),
        RMSE=(
            "error",
            lambda x: np.sqrt(np.mean(x ** 2))
        ),
        bias=("error", "mean")
    ).reset_index()

    hourly_file = OUTPUT_DIR / (
        "cams_aurn_alignment_oct2023_hourly.csv"
    )

    hourly.to_csv(
        hourly_file,
        index=False
    )

    print(
        "\nHourly summary for unchanged 0h comparison:"
    )

    print(
        hourly.to_string(index=False)
    )

    # -----------------------------------------------------
    # FINAL OUTPUTS
    # -----------------------------------------------------

    print("\nSaved supporting files:")

    print(diagnostic_file)
    print(same_file)
    print(hourly_file)

    print("\nOCTOBER ALIGNMENT COMPARISON COMPLETE")


if __name__ == "__main__":

    main()
