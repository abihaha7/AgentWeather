import platform
from collections import namedtuple
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from pathlib import Path

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

import h5py
import pandas as pd

cams_archive = Path(
    "data/raw/cams_test/cams_pm10_2023_01_ranged.nc"
)

aurn_file = Path(
    "data/raw/uk_air_historical/CLL2_2023_hourly_site.csv"
)

print("\n========== JANUARY PM10 SOURCE INSPECTION ==========")

if not cams_archive.exists():
    raise FileNotFoundError(cams_archive)

if not aurn_file.exists():
    raise FileNotFoundError(aurn_file)

# Inspect CAMS NetCDF inside ZIP archive
with TemporaryDirectory() as temp:
    with ZipFile(cams_archive) as archive:
        print("\nCAMS archive members:", archive.namelist())
        netcdf_path = archive.extract(archive.namelist()[0], temp)

    with h5py.File(netcdf_path, "r") as dataset:
        print("\nCAMS variables and dimensions:")

        for name, item in dataset.items():
            if isinstance(item, h5py.Dataset):
                print(f"\n{name}")
                print("Shape:", item.shape)
                print("Dtype:", item.dtype)
                print("Attributes:")

                for key, value in item.attrs.items():
                    print(f"  {key}: {value}")

# Inspect AURN column names
print("\n========== AURN COLUMN INSPECTION ==========")

aurn_header = pd.read_csv(
    aurn_file,
    skiprows=4,
    nrows=0
)

for index, column in enumerate(aurn_header.columns):
    print(index, repr(column))

print("\n========== INSPECTION COMPLETE ==========")