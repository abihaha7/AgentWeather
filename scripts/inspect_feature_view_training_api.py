
# Inspect Hopsworks Feature View creation and training-data APIs.
# This script only reads installed SDK source; it makes no cloud changes.

import inspect

from hsfs.feature_store import FeatureStore
from hsfs.feature_view import FeatureView


def inspect_method(title, method):
    # Print the method signature and implementation.
    print(f"\n{'=' * 70}")
    print(title)
    print("=" * 70)

    print("SIGNATURE:", inspect.signature(method))

    try:
        print(inspect.getsource(method))
    except (OSError, TypeError) as exc:
        print("Source unavailable:", exc)


def main():
    # Inspect Feature View creation.
    inspect_method(
        "FeatureStore.create_feature_view",
        FeatureStore.create_feature_view,
    )

    # Inspect Feature View training-data creation.
    inspect_method(
        "FeatureView.create_training_data",
        FeatureView.create_training_data,
    )

    # Inspect Feature View training-data retrieval.
    inspect_method(
        "FeatureView.get_training_data",
        FeatureView.get_training_data,
    )

    # Inspect direct Feature View training-data access.
    inspect_method(
        "FeatureView.training_data",
        FeatureView.training_data,
    )


if __name__ == "__main__":
    main()
