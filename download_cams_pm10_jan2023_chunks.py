
import time
import os
import zipfile
from pathlib import Path

import cdsapi

REQUEST_ID = "d019705f-49a6-46c0-b4fb-01bf3e3ad514"

OUTPUT = Path("data/raw/cams_test/cams_pm10_2023_01_ranged.nc")
TEMP = OUTPUT.with_name("cams_pm10_2023_01_recovery.part")
BACKUP = OUTPUT.with_name("cams_pm10_2023_01_incomplete.backup")

client = cdsapi.Client()

print("Checking ORIGINAL January CDS request...")
remote = client.client.get_remote(REQUEST_ID)
print("CDS status:", remote.status)

while remote.status not in ("successful", "failed", "deleted"):
    print("Waiting for original request...")
    time.sleep(30)
    remote.update()
    print("CDS status:", remote.status)

if remote.status != "successful":
    raise RuntimeError(
        f"Original CDS request is not successful: {remote.status}"
    )

print("\nRetrieving the existing request to a separate recovery file...")
print("Destination:", TEMP)

if TEMP.exists():
    TEMP.unlink()

remote.download(str(TEMP))

if not TEMP.exists():
    raise RuntimeError("Recovery download did not create a file.")

print("Downloaded size:", f"{TEMP.stat().st_size / (1024**2):.2f} MB")

if TEMP.stat().st_size < 800_000_000:
    raise RuntimeError(
        "Recovery file is smaller than expected. "
        "Original file has been preserved."
    )

print("\nChecking ZIP integrity...")

if not zipfile.is_zipfile(TEMP):
    raise RuntimeError("Recovery file is not a valid ZIP archive.")

with zipfile.ZipFile(TEMP) as archive:
    print("Archive members:", archive.namelist())
    damaged_member = archive.testzip()

if damaged_member is not None:
    raise RuntimeError(f"Damaged archive member: {damaged_member}")

print("ZIP integrity check passed.")

if OUTPUT.exists():
    if BACKUP.exists():
        raise FileExistsError(
            f"Backup already exists: {BACKUP}. "
            "No existing files were replaced."
        )
    os.replace(OUTPUT, BACKUP)
    print("Preserved incomplete original as:", BACKUP)

os.replace(TEMP, OUTPUT)

print("\nJANUARY PM10 RECOVERY COMPLETE")
print("Verified file:", OUTPUT)
print("Final size:", f"{OUTPUT.stat().st_size / (1024**3):.2f} GB")
