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

import zipfile
import xarray as xr

file_path = "data/raw/cams_test/cams_no2_2023_06_ranged.nc"

print("\n========== CAMS NO2 JUNE ARCHIVE ==========")

with zipfile.ZipFile(file_path, "r") as archive:
    print("ZIP integrity:", archive.testzip())
    print("Archive members:")
    for name in archive.namelist():
        print(name)

    member = archive.namelist()[0]

    with archive.open(member) as nc_file:
        dataset = xr.open_dataset(nc_file)

        print("\n========== DATASET DETAILS ==========")
        print(dataset)

        print("\n========== VARIABLES ==========")
        for name in dataset.data_vars:
            print(name, dataset[name].dims, dataset[name].shape)

        print("\n========== COORDINATES ==========")
        for name in dataset.coords:
            print(name, dataset[name].values[:5])

        dataset.close()

print("\n========== INSPECTION COMPLETE ==========")