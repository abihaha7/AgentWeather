
"""Read-only reconstruction of AgentWeather training sources from Hopsworks."""

from __future__ import annotations

import shutil
import tempfile
import tomllib
from pathlib import Path

import pandas as pd

from src.features.training_adapter import TrainingSources
from src.features.historical_qa import (
    inspect_aqi_targets,
    inspect_era5_targets,
)
from src.features.uv_candidate import inspect_uv_targets


FEATURE_GROUP_VERSION = 1

GROUP_NAMES = {
    "weather_observations": "london_weather_historical",
    "aqi_observations": "london_aqi_historical",
    "uv_observations": "london_uv_historical",
    "weather_targets": "london_weather_targets",
    "aqi_targets": "london_aqi_targets",
    "uv_targets": "london_uv_targets",
}

WEATHER_START = pd.Timestamp("2023-01-01T00:00:00Z")
WEATHER_END = pd.Timestamp("2026-01-01T00:00:00Z")

AQI_START = pd.Timestamp("2023-01-01T00:00:00Z")
AQI_END = pd.Timestamp("2025-01-01T00:00:00Z")

# Keep temporary checkpoints outside the Git repository.
CACHE_DIR = (
    Path(tempfile.gettempdir())
    / "AgentWeather_Hopsworks_training_cache"
)

# Preserve at least this much free space when writing a cache file.
MIN_FREE_DISK_BYTES = 2 * 1024**3


def load_credentials() -> dict:
    """Read Hopsworks credentials locally without displaying secrets."""

    config_path = Path.home() / ".hops.toml"

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Hopsworks credentials not found: {config_path}"
        )

    config = tomllib.loads(
        config_path.read_text(encoding="utf-8")
    )

    credentials = config.get("default")

    if not credentials:
        raise RuntimeError(
            "The Hopsworks credentials file has no default profile."
        )

    for key in ("host", "project", "api_key"):
        if not credentials.get(key):
            raise RuntimeError(
                f"Hopsworks credentials are missing {key!r}."
            )

    return credentials


def connect_hopsworks():
    """Connect to Hopsworks for read-only Feature Store retrieval."""

    import hopsworks

    credentials = load_credentials()

    host = (
        credentials["host"]
        .replace("https://", "")
        .replace("http://", "")
        .rstrip("/")
    )

    project = hopsworks.login(
        host=host,
        project=credentials["project"],
        api_key_value=credentials["api_key"],
        engine="python",
    )

    feature_store = project.get_feature_store()

    print(f"Connected project: {project.name}")
    print(f"Project ID: {project.id}")
    print("Feature Store access: OK")

    return project, feature_store


def get_cache_path(
    group_name: str,
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> Path:
    """Build a deterministic cache path for one Feature Group range."""

    start_label = start.strftime("%Y%m%dT%H%M%SZ")
    end_label = end.strftime("%Y%m%dT%H%M%SZ")

    return CACHE_DIR / (
        f"{group_name}_v{FEATURE_GROUP_VERSION}_"
        f"{start_label}_{end_label}.parquet"
    )


def validate_hourly_timeline(
    result: pd.DataFrame,
    group_name: str,
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DataFrame:
    """Validate timestamps, duplicates, and complete hourly coverage."""

    if result.empty:
        raise ValueError(
            f"{group_name}: no rows were returned."
        )

    if "timestamp_utc" not in result.columns:
        raise ValueError(
            f"{group_name}: timestamp_utc is missing."
        )

    result = result.copy()

    result["timestamp_utc"] = pd.to_datetime(
        result["timestamp_utc"],
        utc=True,
        errors="raise",
    )

    result = (
        result.sort_values("timestamp_utc")
        .reset_index(drop=True)
    )

    if result["timestamp_utc"].duplicated().any():
        duplicates = result.loc[
            result["timestamp_utc"].duplicated(keep=False),
            "timestamp_utc",
        ]

        raise ValueError(
            f"{group_name}: duplicate timestamps found:\n"
            f"{duplicates.to_string(index=False)}"
        )

    expected_timestamps = pd.date_range(
        start=start,
        end=end,
        freq="h",
        inclusive="left",
    )

    actual_timestamps = pd.DatetimeIndex(
        result["timestamp_utc"]
    )

    missing_timestamps = expected_timestamps.difference(
        actual_timestamps
    )

    unexpected_timestamps = actual_timestamps.difference(
        expected_timestamps
    )

    if len(missing_timestamps) or len(unexpected_timestamps):
        print(
            f"\nTIMESTAMP CHECK FAILED: {group_name}"
        )
        print(
            f"Expected rows: {len(expected_timestamps):,}"
        )
        print(
            f"Retrieved rows: {len(result):,}"
        )
        print(
            f"Missing timestamps: {len(missing_timestamps):,}"
        )

        for timestamp in missing_timestamps:
            print(f"  MISSING: {timestamp}")

        print(
            f"Unexpected timestamps: {len(unexpected_timestamps):,}"
        )

        for timestamp in unexpected_timestamps:
            print(f"  UNEXPECTED: {timestamp}")

        raise ValueError(
            f"{group_name}: timestamps do not match "
            "the complete expected hourly timeline."
        )

    return result


def load_cached_feature_group(
    cache_path: Path,
    group_name: str,
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DataFrame | None:
    """Load a cached Feature Group only after validating its timeline."""

    if not cache_path.is_file():
        return None

    print(
        f"\nChecking cached data for {group_name}..."
    )

    try:
        cached = pd.read_parquet(cache_path)

        cached = validate_hourly_timeline(
            cached,
            group_name,
            start,
            end,
        )

        print(
            f"  Valid cache found: {len(cached):,} rows, "
            f"{len(cached.columns)} columns"
        )
        print("  Cache integrity: PASSED")

        return cached

    except Exception as exc:
        print(
            f"  Cache validation failed: {type(exc).__name__}: {exc}"
        )
        print("  Removing invalid cache and retrieving from Hopsworks.")

        try:
            cache_path.unlink(missing_ok=True)
        except OSError as delete_error:
            print(
                f"  Could not remove invalid cache: {delete_error}"
            )

        return None


def save_feature_group_cache(
    result: pd.DataFrame,
    cache_path: Path,
    group_name: str,
) -> None:
    """Save a complete Feature Group using an atomic Parquet write."""

    try:
        CACHE_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        free_bytes = shutil.disk_usage(CACHE_DIR).free

        if free_bytes < MIN_FREE_DISK_BYTES:
            print(
                f"  Cache skipped for {group_name}: "
                f"only {free_bytes / 1024**3:.2f} GB free."
            )
            print("  Retrieved data remains available in memory.")
            return

        temporary_path = cache_path.with_name(
            cache_path.stem + ".partial.parquet"
        )

        # Remove an incomplete temporary file from an earlier run.
        temporary_path.unlink(missing_ok=True)

        result.to_parquet(
            temporary_path,
            index=False,
            compression="zstd",
            engine="pyarrow",
        )

        # Publish the cache only after the Parquet write completes.
        temporary_path.replace(cache_path)

        size_mb = cache_path.stat().st_size / (1024**2)

        print(
            f"  Cache saved: {size_mb:.2f} MB"
        )

    except Exception as exc:
        print(
            f"  WARNING: Could not save cache for {group_name}: "
            f"{type(exc).__name__}: {exc}"
        )
        print("  The retrieved DataFrame remains available in memory.")

        try:
            temporary_path.unlink(missing_ok=True)
        except (OSError, UnboundLocalError):
            pass


def read_feature_group_in_windows(
    feature_store,
    group_name: str,
    start: pd.Timestamp,
    end: pd.Timestamp,
    window_months: int = 1,
    window_days: int | None = None,
) -> pd.DataFrame:
    """Read a Feature Group in bounded UTC windows with caching."""

    if window_months < 1:
        raise ValueError("window_months must be positive.")

    if window_days is not None and window_days < 1:
        raise ValueError("window_days must be positive.")

    start = pd.Timestamp(start)
    end = pd.Timestamp(end)

    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError(
            "Read-window boundaries must be timezone-aware."
        )

    start = start.tz_convert("UTC")
    end = end.tz_convert("UTC")

    if start >= end:
        raise ValueError(
            "The read-window start must precede its end."
        )

    cache_path = get_cache_path(
        group_name,
        start,
        end,
    )

    # Reuse a complete, validated cache without contacting Hopsworks.
    cached = load_cached_feature_group(
        cache_path,
        group_name,
        start,
        end,
    )

    if cached is not None:
        return cached

    feature_group = feature_store.get_feature_group(
        name=group_name,
        version=FEATURE_GROUP_VERSION,
    )

    if feature_group is None or feature_group.id is None:
        raise RuntimeError(
            f"Feature Group not found: {group_name}"
        )

    print(
        f"\nReading {group_name} "
        f"(ID {feature_group.id})"
    )

    frames = []
    cursor = start

    while cursor < end:
        # Use a shorter duration when requested.
        # Otherwise preserve the existing monthly windows.
        if window_days is not None:
            next_cursor = min(
                cursor + pd.Timedelta(days=window_days),
                end,
            )
        else:
            next_cursor = min(
                cursor + pd.DateOffset(months=window_months),
                end,
            )

        print(
            f"  Window: [{cursor}, {next_cursor})"
        )

        # Read a bounded, non-overlapping UTC interval.
        frame = feature_group.read(
            start_time=cursor,
            end_time=next_cursor,
            dataframe_type="pandas",
        )

        if frame is None:
            raise RuntimeError(
                f"{group_name}: Hopsworks returned no DataFrame."
            )

        if not frame.empty:
            if "timestamp_utc" not in frame.columns:
                raise ValueError(
                    f"{group_name}: timestamp_utc is missing."
                )

            frame = frame.copy()

            frame["timestamp_utc"] = pd.to_datetime(
                frame["timestamp_utc"],
                utc=True,
                errors="raise",
            )

            # Enforce the exact half-open interval.
            frame = frame.loc[
                (frame["timestamp_utc"] >= cursor)
                & (frame["timestamp_utc"] < next_cursor)
            ].copy()

            frames.append(frame)

        cursor = next_cursor

    if not frames:
        raise RuntimeError(
            f"{group_name}: no rows were returned."
        )

    result = pd.concat(
        frames,
        ignore_index=True,
    )

    result = validate_hourly_timeline(
        result,
        group_name,
        start,
        end,
    )

    print(f"  Rows retrieved: {len(result):,}")
    print(f"  Columns retrieved: {len(result.columns)}")
    print("  Hourly timestamp continuity: PASSED")

    # Cache only after the complete hourly timeline has passed validation.
    save_feature_group_cache(
        result,
        cache_path,
        group_name,
    )

    return result


def merge_observations_and_targets(
    observations: pd.DataFrame,
    targets: pd.DataFrame,
    dataset_name: str,
) -> pd.DataFrame:
    """Reconstruct a source dataset using exact UTC timestamps."""

    observations = observations.copy()
    targets = targets.copy()

    for name, frame in (
        ("observations", observations),
        ("targets", targets),
    ):
        if "timestamp_utc" not in frame.columns:
            raise ValueError(
                f"{dataset_name} {name}: timestamp_utc is missing."
            )

        frame["timestamp_utc"] = pd.to_datetime(
            frame["timestamp_utc"],
            utc=True,
            errors="raise",
        )

        if frame["timestamp_utc"].duplicated().any():
            raise ValueError(
                f"{dataset_name} {name}: duplicate timestamps found."
            )

    merged = observations.merge(
        targets,
        on="timestamp_utc",
        how="outer",
        validate="one_to_one",
        indicator=True,
    )

    unmatched = merged["_merge"] != "both"

    if unmatched.any():
        left_only = int(
            (merged["_merge"] == "left_only").sum()
        )
        right_only = int(
            (merged["_merge"] == "right_only").sum()
        )

        raise ValueError(
            f"{dataset_name}: observation/target timestamps "
            f"do not match. Observation-only: {left_only}; "
            f"target-only: {right_only}."
        )

    merged = (
        merged.drop(columns="_merge")
        .sort_values("timestamp_utc")
        .reset_index(drop=True)
    )

    return merged


def restore_known_empty_aqi_column(
    aqi: pd.DataFrame,
) -> pd.DataFrame:
    """Restore the source column excluded because it was entirely empty."""

    column = "epa_aqi_estimate_invalid_inputs"

    if column not in aqi.columns:
        # This field was confirmed entirely empty in the canonical
        # AQI source and was intentionally excluded from its Feature Group.
        aqi = aqi.copy()
        aqi[column] = pd.Series(
            pd.NA,
            index=aqi.index,
            dtype="string",
        )

    return aqi


def load_hopsworks_training_sources(
    feature_store=None,
) -> TrainingSources:
    """Load and validate all three training sources from Hopsworks."""

    if feature_store is None:
        _, feature_store = connect_hopsworks()

    # Read weather observations and all weather target horizons.
    weather_observations = read_feature_group_in_windows(
        feature_store,
        GROUP_NAMES["weather_observations"],
        WEATHER_START,
        WEATHER_END,
    )

    weather_targets = read_feature_group_in_windows(
        feature_store,
        GROUP_NAMES["weather_targets"],
        WEATHER_START,
        WEATHER_END,
    )

    # Read AQI observations and all AQI target horizons.
    aqi_observations = read_feature_group_in_windows(
        feature_store,
        GROUP_NAMES["aqi_observations"],
        AQI_START,
        AQI_END,
    )

    aqi_targets = read_feature_group_in_windows(
        feature_store,
        GROUP_NAMES["aqi_targets"],
        AQI_START,
        AQI_END,
    )

    # Read UV observations and all UV target horizons.
    uv_observations = read_feature_group_in_windows(
        feature_store,
        GROUP_NAMES["uv_observations"],
        AQI_START,
        AQI_END,
    )

    # Use seven-day windows for UV targets because the monthly
    # Query Service read previously timed out.
    uv_targets = read_feature_group_in_windows(
        feature_store,
        GROUP_NAMES["uv_targets"],
        AQI_START,
        AQI_END,
        window_days=7,
    )

    # Reconstruct the three original training source DataFrames.
    weather = merge_observations_and_targets(
        weather_observations,
        weather_targets,
        "Weather",
    )

    aqi = merge_observations_and_targets(
        aqi_observations,
        aqi_targets,
        "AQI",
    )

    uv = merge_observations_and_targets(
        uv_observations,
        uv_targets,
        "UV",
    )

    # Restore the known all-empty AQI column omitted from storage.
    aqi = restore_known_empty_aqi_column(aqi)

    # Run the same historical inspections used by the local adapter.
    print("\nValidating reconstructed Hopsworks sources...")

    inspect_era5_targets(weather)
    print("Weather historical validation: PASSED")

    inspect_aqi_targets(aqi)
    print("AQI historical validation: PASSED")

    inspect_uv_targets(uv)
    print("UV historical validation: PASSED")

    sources = TrainingSources(
        weather=weather,
        aqi=aqi,
        uv=uv,
    )

    print("\n" + "=" * 70)
    print("HOPSWORKS TRAINING SOURCES")
    print("=" * 70)

    for name, frame in (
        ("Weather", sources.weather),
        ("AQI", sources.aqi),
        ("UV", sources.uv),
    ):
        print(
            f"{name}: {len(frame):,} rows, "
            f"{len(frame.columns)} columns"
        )
        print(
            f"  {frame['timestamp_utc'].iloc[0]} "
            f"to {frame['timestamp_utc'].iloc[-1]}"
        )

    print("\nAll three sources reconstructed and validated.")
    print("No Feature Group was modified.")

    return sources
