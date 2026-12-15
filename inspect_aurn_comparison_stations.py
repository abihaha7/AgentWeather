
import pandas as pd
from pathlib import Path

FILES = [
    Path("data/raw/uk_air_historical/CA1_2023.csv"),
    Path("data/raw/uk_air_historical/MY1_2023.csv"),
]

for file_path in FILES:
    print("\n" + "=" * 75)
    print(f"FILE: {file_path.name}")
    print("=" * 75)

    if not file_path.exists():
        print("ERROR: File not found.")
        continue

    # AURN annual CSV files contain metadata before the column header.
    df = pd.read_csv(file_path, skiprows=4, low_memory=False)

    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")

    print("\nCOLUMN NAMES:")
    for i, column in enumerate(df.columns):
        print(f"{i}: {column!r}")

    print("\nPOSSIBLE PM2.5 COLUMNS:")
    for i, column in enumerate(df.columns):
        if "pm2.5" in str(column).lower() or "pm25" in str(column).lower():
            print(f"Index {i}: {column!r}")
            if i + 1 < len(df.columns):
                print(f"Following column: {df.columns[i + 1]!r}")

    print("\nFIRST 3 DATA ROWS:")
    print(df.head(3).to_string(index=False))

print("\nInspection completed.")
