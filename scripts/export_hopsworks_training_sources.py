
"""Export validated Hopsworks training sources for the main environment."""

from __future__ import annotations

import json
import os
import pickle
import sys
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main() -> int:
    if len(sys.argv) != 2:
        print(json.dumps({
            "ok": False,
            "error_type": "InvalidArguments",
        }))
        return 2

    destination = Path(sys.argv[1])

    try:
        from src.features.hopsworks_training_sources import (
            load_hopsworks_training_sources,
        )

        sources = load_hopsworks_training_sources()

        import pandas as pd

        frames = {
            "weather": sources.weather,
            "aqi": sources.aqi,
            "uv": sources.uv,
        }

        if set(frames) != {"weather", "aqi", "uv"}:
            raise ValueError("Unexpected source collection.")

        for name, frame in frames.items():
            if not isinstance(frame, pd.DataFrame):
                raise TypeError(
                    f"Invalid DataFrame returned for source: {name}"
                )
            if frame.empty:
                raise ValueError(f"Empty Hopsworks source: {name}")

        destination.parent.mkdir(parents=True, exist_ok=True)

        with destination.open("wb") as stream:
            pickle.dump(
                frames,
                stream,
                protocol=pickle.HIGHEST_PROTOCOL,
            )
            stream.flush()
            os.fsync(stream.fileno())

        print(json.dumps({
            "ok": True,
            "result": {
                "operation": "export",
                "status": "written",
                "sources": {
                    name: {
                        "rows": len(frame),
                        "columns": len(frame.columns),
                    }
                    for name, frame in frames.items()
                },
            },
        }))
        return 0

    except Exception as exc:
        print(json.dumps({
            "ok": False,
            "error_type": type(exc).__name__,
        }))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
