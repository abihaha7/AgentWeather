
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

import pandas as pd
from pathlib import Path

STATIONS = {
    "Bloomsbury": {
        "path": Path("data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"),
        "value_col": 17,
        "status_col": 18,
    },
    "Camden": {
        "path": Path("data/raw/uk_air_historical/CA1_2023.csv"),
        "value_col": 14,
        "status_col": 15,
    },
    "Marylebone": {
        "path": Path("data/raw/uk_air_historical/MY1_2023.csv"),
        "value_col": 20,
        "status_col": 21,
    },
}

START = pd.Timestamp("2023-07-21")
END = pd.Timestamp("2023-07-25")

for name, config in STATIONS.items():

    print("\n" + "=" * 65)
    print(name.upper())
    print("=" * 65)

    raw = pd.read_csv(
        config["path"],
        skiprows=4,
        low_memory=False
    )

    data = pd.DataFrame({
        "date_raw": raw.iloc[:, 0].astype(str).str.strip(),
        "time_raw": raw.iloc[:, 1].astype(str).str.strip(),
        "value": pd.to_numeric(
            raw.iloc[:, config["value_col"]],
            errors="coerce"
        ),
        "status": (
            raw.iloc[:, config["status_col"]]
            .astype(str)
            .str.strip()
        ),
    })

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

    data.loc[is_24, "timestamp"] += pd.Timedelta(days=1)

    data["timestamp"] -= pd.Timedelta(hours=1)

    window = data[
        (data["timestamp"] >= START)
        & (data["timestamp"] < END)
    ].copy()

    print("Raw rows in July 21–24 window:", len(window))
    print("Unparseable timestamps:", window["timestamp"].isna().sum())
    print("Non-missing PM2.5 values:", window["value"].notna().sum())
    print("Non-negative PM2.5 values:", (window["value"] >= 0).sum())

    print("\nStatus counts:")
    print(window["status"].value_counts(dropna=False).to_string())

    print("\nRatified records by date:")
    ratified = window[
        (window["status"] == "R")
        & window["value"].notna()
        & (window["value"] >= 0)
    ]

    print(
        ratified.groupby(
            ratified["timestamp"].dt.strftime("%Y-%m-%d")
        ).size().to_string()
    )

    print("\nNon-R records with numeric PM2.5 values:")
    print(
        window[
            (window["status"] != "R")
            & window["value"].notna()
        ][["date_raw", "time_raw", "value", "status"]]
        .head(15)
        .to_string(index=False)
    )
