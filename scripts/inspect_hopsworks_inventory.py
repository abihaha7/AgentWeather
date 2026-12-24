# Inspect the Hopsworks SDK connection and backend version.
# Read-only inspection. Never print credentials.

from pathlib import Path
import tomllib
import hopsworks
import hsfs.core.feature_group_api as fg_api


def main():
    config_path = Path.home() / ".hops.toml"
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    credentials = config["default"]

    host = credentials["host"].replace("https://", "").replace("http://", "")

    project = hopsworks.login(
        host=host,
        project=credentials["project"],
        api_key_value=credentials["api_key"],
        engine="python",
    )

    client = fg_api.client._get_instance()

    print("\n--- SDK VERSION ---")
    print(hopsworks.__version__)

    print("\n--- BACKEND VERSION INSPECTION ---")

    candidates = [
        ("client", client),
        ("client._connection", getattr(client, "_connection", None)),
    ]

    for label, obj in candidates:
        if obj is None:
            continue

        print(f"\nObject: {label}")
        print(f"Class: {type(obj).__name__}")

        for attribute in ("backend_version", "version"):
            if hasattr(obj, attribute):
                try:
                    print(f"{attribute}: {getattr(obj, attribute)}")
                except Exception as exc:
                    print(f"{attribute}: unavailable ({type(exc).__name__})")

    print("\nInspection complete. No resources modified.")


if __name__ == "__main__":
    main()