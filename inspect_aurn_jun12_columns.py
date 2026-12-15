import platform
from collections import namedtuple

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import pandas as pd

file_path = "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"

df = pd.read_csv(file_path, skiprows=4)

print("\n========== AURN COLUMN INSPECTION ==========")

for index, column in enumerate(df.columns):
    print(f"{index}: {column}")

print("\n========== JUNE 12 RAW ROWS ==========")

date_column = df.columns[0]
time_column = df.columns[1]

june12 = df[
    df[date_column].astype(str).str.strip() == "12-06-2023"
]

print("Rows found:", len(june12))
print(june12.to_string(index=False))

print("\n========== INSPECTION COMPLETE ==========")