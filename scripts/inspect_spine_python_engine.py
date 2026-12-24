# Inspect Hopsworks internals to determine whether spine_df is supported
# by the Python engine. This script does not connect to Hopsworks or
# create or modify any cloud resources.

import inspect
import importlib
import pkgutil

import hsfs


def main():
    print("=" * 75)
    print("HOPSWORKS SPINE / PYTHON ENGINE COMPATIBILITY INSPECTION")
    print("=" * 75)

    modules_to_check = [
        "hsfs.core.feature_view_engine",
        "hsfs.engine",
        "hsfs.engine.python",
    ]

    for module_name in modules_to_check:
        print(f"\nMODULE: {module_name}")

        try:
            module = importlib.import_module(module_name)
        except Exception as exc:
            print(f"Could not import: {type(exc).__name__}: {exc}")
            continue

        for name, obj in inspect.getmembers(module, inspect.isclass):
            if "FeatureViewEngine" in name or "Python" in name:
                print(f"\nCLASS: {name}")
                print(f"DEFINED IN: {inspect.getfile(obj)}")

                for method_name, method in inspect.getmembers(
                    obj, inspect.isfunction
                ):
                    if any(
                        word in method_name.lower()
                        for word in ("training", "spine", "batch")
                    ):
                        print(f"\n--- {method_name} ---")
                        try:
                            print(inspect.getsource(method))
                        except (OSError, TypeError) as exc:
                            print(f"Source unavailable: {exc}")

    print("\n" + "=" * 75)
    print("INSPECTION COMPLETE")
    print("=" * 75)


if __name__ == "__main__":
    main()