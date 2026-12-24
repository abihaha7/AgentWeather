# Add the repository root so the src package can be imported.
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


# Import the existing validated training adapter.
from src.features.training_adapter import (
    TARGET_SPECS,
    assemble_training_data,
    load_training_sources,
)


# Load weather, AQI, and UV sources from the canonical local datasets.
sources = load_training_sources()

print("\n" + "=" * 75)
print("TARGET-SPECIFIC TRAINING SPLITS")
print("=" * 75)


# Assemble each target using the existing approved adapter and split rules.
for target_name in TARGET_SPECS:
    data = assemble_training_data(sources, target_name)

    print(f"\n{target_name}")

    print(f"  Training rows: {len(data.train.y):,}")
    print(
        f"  Training range: "
        f"{data.train.timestamp_utc.min()} to "
        f"{data.train.timestamp_utc.max()}"
    )

    print(f"  Validation rows: {len(data.validation.y):,}")
    print(
        f"  Validation range: "
        f"{data.validation.timestamp_utc.min()} to "
        f"{data.validation.timestamp_utc.max()}"
    )

    print(f"  Counts: {data.counts}")


print("\n" + "=" * 75)
print("INSPECTION COMPLETED")
print("=" * 75)