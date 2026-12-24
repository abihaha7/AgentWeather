
# Test joins where the right-side timestamp is not selected as an output.
# This script is read-only and does not create cloud resources.

from pathlib import Path
import tomllib
import hopsworks


def main():
    # Load saved credentials.
    config = tomllib.loads(
        (Path.home() / ".hops.toml").read_text(encoding="utf-8")
    )["default"]

    # Connect to the existing Hopsworks project.
    host = config["host"].replace("https://", "").replace("http://", "")
    project = hopsworks.login(
        host=host,
        project=config["project"],
        api_key_value=config["api_key"],
        engine="python",
    )

    # Retrieve existing Feature Groups.
    fs = project.get_feature_store()
    weather = fs.get_feature_group(
        "london_weather_historical", version=1
    )

    groups = {
        "WEATHER": (
            "weather_",
            fs.get_feature_group("london_weather_targets", version=1),
            [
                "target_temperature_t24_c",
                "target_precipitation_t24_mm",
                "target_humidity_t24_pct",
                "target_wind_speed_t24_kmh",
                "target_wind_direction_t24_deg",
                "rain_event_t24",
            ],
        ),
        "AQI": (
            "aqi_",
            fs.get_feature_group("london_aqi_targets", version=1),
            ["target_aqi_estimate_t24"],
        ),
        "UV": (
            "uv_",
            fs.get_feature_group("london_uv_targets", version=1),
            ["target_uv_index_t24"],
        ),
    }

    # Define the approved calendar model inputs.
    calendar = [
        "hour", "day", "day_of_week", "month", "weekend",
        "hour_sin", "hour_cos", "day_of_week_sin",
        "day_of_week_cos", "month_sin", "month_cos",
    ]

    # Test each join with the right-side timestamp excluded from selection.
    for name, (prefix, target_group, labels) in groups.items():
        query = weather.select(
            ["timestamp_utc"] + calendar
        ).join(
            target_group.select(labels),
            left_on=["timestamp_utc"],
            right_on=["timestamp_utc"],
            join_type="inner",
            prefix=prefix,
        )

        # Inspect output and verify that every target remains resolvable.
        lookup = query._build_feature_lookup()
        output_features = [
            feature.name for feature in query._output_features()
        ]

        print(f"\n{'=' * 60}")
        print(name)
        print("OUTPUT FEATURES:", output_features)
        print(
            "LABELS RESOLVED:",
            [
                (prefix + label, bool(lookup.get(prefix + label)))
                for label in labels
            ],
        )
        print(
            "DUPLICATE TIMESTAMP OUTPUT:",
            [column for column in output_features if column.endswith("timestamp_utc")],
        )
        print("AMBIGUITIES:", query.get_ambiguous_features())


if __name__ == "__main__":
    main()
