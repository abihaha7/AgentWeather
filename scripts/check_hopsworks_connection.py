# Verify the Hopsworks Python SDK connection.
# Read credentials locally from the Hopsworks CLI configuration.
# Never print or expose the API key.

from pathlib import Path
import tomllib
import hopsworks


def main():
    # Load the existing CLI credentials.
    config_path = Path.home() / ".hops.toml"
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))

    credentials = config["default"]

    # Remove the protocol because this SDK version adds it internally.
    host = credentials["host"].replace("https://", "").replace("http://", "")

    # Connect using the saved credentials.
    project = hopsworks.login(
        host=host,
        project=credentials["project"],
        api_key_value=credentials["api_key"],
        engine="python",
    )

    print(f"Connected project: {project.name}")
    print(f"Project ID: {project.id}")

    # Verify Feature Store access.
    feature_store = project.get_feature_store()
    print(f"Feature Store access: OK ({type(feature_store).__name__})")

    # Verify Model Registry access.
    model_registry = project.get_model_registry()
    print(f"Model Registry access: OK ({type(model_registry).__name__})")


if __name__ == "__main__":
    main()