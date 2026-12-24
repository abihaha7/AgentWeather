"""Download and preserve the NASA POWER hourly UV reference for London."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "historical" / "uv" / "london_nasa_power_uv_2023_2025.csv"
METADATA = OUTPUT.with_suffix(".metadata.json")
ENDPOINT = "https://power.larc.nasa.gov/api/temporal/hourly/point"
PARAMETER = "ALLSKY_SFC_UV_INDEX"


def fetch_uv() -> tuple[pd.DataFrame, dict]:
    records: dict[str, float] = {}
    versions = set()
    sources = set()
    units = set()
    for start, end in (
        ("20221231", "20221231"),
        ("20230101", "20231231"),
        ("20240101", "20241231"),
        ("20250101", "20251231"),
    ):
        response = requests.get(
            ENDPOINT,
            params={
                "parameters": PARAMETER,
                "community": "RE",
                "longitude": -0.1276,
                "latitude": 51.5072,
                "start": start,
                "end": end,
                "format": "JSON",
                "time-standard": "UTC",
            },
            timeout=120,
        )
        response.raise_for_status()
        payload = response.json()
        header = payload["header"]
        if header["time_standard"] != "UTC":
            raise ValueError("NASA POWER response is not UTC")
        versions.add(header["api"]["version"])
        sources.update(header["sources"])
        units.add(payload["parameters"][PARAMETER]["units"])
        fill = header["fill_value"]
        for timestamp, value in payload["properties"]["parameter"][PARAMETER].items():
            if timestamp in records:
                raise ValueError(f"Duplicate NASA timestamp: {timestamp}")
            if value is None or value == fill:
                records[timestamp] = np.nan
            elif not np.isfinite(value) or value < 0:
                raise ValueError(f"Invalid NASA UV value at {timestamp}: {value!r}")
            else:
                records[timestamp] = float(value)

    if sources != {"SYN1DEG"} or units != {"W m-2 x 40"} or len(versions) != 1:
        raise ValueError(f"Unexpected NASA metadata: {sources}, {units}, {versions}")
    frame = pd.DataFrame({
        "timestamp_utc": pd.to_datetime(list(records), format="%Y%m%d%H", utc=True)
        + pd.Timedelta(hours=1),
        "uv_index": list(records.values()),
    })
    start = pd.Timestamp("2023-01-01", tz="UTC")
    end = pd.Timestamp("2025-12-31 23:00", tz="UTC")
    frame = frame.loc[frame["timestamp_utc"].between(start, end)].reset_index(drop=True)
    if not pd.DatetimeIndex(frame["timestamp_utc"]).equals(
        pd.date_range(start, end, freq="h")
    ):
        raise ValueError("NASA UV timestamps do not match the requested hourly timeline")
    metadata = {
        "provider": "NASA POWER",
        "parameter": PARAMETER,
        "source": "CERES SYN1DEG",
        "api_version": versions.pop(),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "latitude": 51.5072,
        "longitude": -0.1276,
        "spatial_resolution": "1 degree latitude x 1 degree longitude",
        "units": "UV Index (dimensionless; erythemal W/m2 x 40)",
        "source_timestamp": "UTC start of hourly averaging interval",
        "timestamp_utc": "end of hourly averaging interval, source timestamp plus one hour",
        "classification": "satellite/model-derived gridded estimate, not station observation",
        "availability": "retrospective target/reference only; not a contemporaneous feature",
        "missing_values": int(frame["uv_index"].isna().sum()),
        "licence": "CC BY 4.0",
        "attribution": "NASA Langley Research Center POWER project, funded by NASA Earth Science Division",
        "api_url": ENDPOINT,
        "documentation": "https://power.larc.nasa.gov/docs/faqs/other/",
        "source_documentation": "https://power.larc.nasa.gov/docs/methodology/data/sources_fluxes/",
        "reference": "https://power.larc.nasa.gov/docs/referencing/",
    }
    return frame, metadata


def main() -> None:
    frame, metadata = fetch_uv()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUTPUT, index=False)
    metadata["sha256_csv"] = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    METADATA.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(frame)} UTC hours to {OUTPUT}; missing={metadata['missing_values']}")


if __name__ == "__main__":
    main()
