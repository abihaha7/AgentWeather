
import platform
from collections import namedtuple
import zipfile
import tempfile
from pathlib import Path

print("DIAGNOSTIC STARTED", flush=True)

# ============================================================
# 1. WINDOWS COMPATIBILITY WORKAROUND
# Apply BEFORE importing h5py.
# ============================================================

platform.system = lambda: "Windows"

UnameResult = namedtuple(
    "UnameResult",
    "system node release version machine processor"
)

platform.uname = lambda: UnameResult(
    "Windows", "PC", "10", "", "AMD64", ""
)

print("WINDOWS COMPATIBILITY SET", flush=True)

# ============================================================
# 2. IMPORT H5PY
# ============================================================

print("IMPORTING H5PY...", flush=True)

import h5py

print("H5PY IMPORTED SUCCESSFULLY", flush=True)

# ============================================================
# 3. CAMS ARCHIVE CONFIGURATION
# ============================================================

cams_archive = Path(
    "data/raw/cams_test/cams_no2_2023_12_ranged.nc"
)

if not cams_archive.exists():
    raise FileNotFoundError(
        f"December CAMS archive not found: {cams_archive}"
    )

print("\nCAMS archive found:", cams_archive, flush=True)
print(
    "Archive size:",
    round(cams_archive.stat().st_size / (1024 ** 2), 2),
    "MB",
    flush=True
)

# ============================================================
# 4. OPEN NETCDF FILE
# Supports ZIP archives and plain NetCDF files.
# ============================================================

with tempfile.TemporaryDirectory() as temp_dir:

    temp_dir = Path(temp_dir)

    if zipfile.is_zipfile(cams_archive):

        print("\nZIP archive detected.", flush=True)

        with zipfile.ZipFile(cams_archive, "r") as archive:

            nc_members = [
                name for name in archive.namelist()
                if name.lower().endswith(".nc")
            ]

            if not nc_members:
                raise RuntimeError(
                    "No NetCDF file found inside CAMS archive."
                )

            print(
                "NetCDF files found:",
                len(nc_members),
                flush=True
            )

            nc_name = nc_members[0]

            print("Extracting:", nc_name, flush=True)

            archive.extract(nc_name, temp_dir)

            nc_file = temp_dir / nc_name

    else:

        print("\nPlain NetCDF file detected.", flush=True)

        nc_file = cams_archive

    print("\nOpening NetCDF with h5py...", flush=True)

    # ========================================================
    # 5. INSPECT NETCDF STRUCTURE AND METADATA
    # ========================================================

    with h5py.File(nc_file, "r") as dataset:

        print("\n" + "=" * 65)
        print("ROOT VARIABLES")
        print("=" * 65)

        for name in dataset.keys():

            item = dataset[name]

            if isinstance(item, h5py.Dataset):

                print(
                    f"\n{name}",
                    "| shape:", item.shape,
                    "| dtype:", item.dtype,
                    flush=True
                )

                print(
                    "Attributes:",
                    dict(item.attrs),
                    flush=True
                )

            else:

                print(
                    f"\n{name} | GROUP",
                    flush=True
                )

        # ----------------------------------------------------
        # Inspect nested groups and datasets.
        # ----------------------------------------------------

        print("\n" + "=" * 65)
        print("ALL NESTED DATASETS")
        print("=" * 65)

        def inspect_item(name, item):

            if isinstance(item, h5py.Dataset):

                print(
                    name,
                    "| shape:", item.shape,
                    "| dtype:", item.dtype,
                    "| attributes:", dict(item.attrs),
                    flush=True
                )

            elif isinstance(item, h5py.Group):

                print(
                    name,
                    "| GROUP",
                    flush=True
                )

        dataset.visititems(inspect_item)

        # ----------------------------------------------------
        # Global metadata.
        # ----------------------------------------------------

        print("\n" + "=" * 65)
        print("GLOBAL ATTRIBUTES")
        print("=" * 65)

        for key, value in dataset.attrs.items():

            print(
                key,
                ":",
                value,
                flush=True
            )

        print("\n" + "=" * 65)
        print("CAMs GRID METADATA INSPECTION COMPLETE")
        print("=" * 65)
