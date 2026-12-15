import time
from pathlib import Path

import cdsapi

REQUEST_ID = "e97c749d-e363-4569-8dff-21156afc86b3"
OUTPUT = Path("data/raw/cams_test/cams_pm10_2023_02_ranged.nc")

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

client = cdsapi.Client()

print("Checking February 2023 PM10 CDS request...")

remote = client.client.get_remote(REQUEST_ID)
print("CDS status:", remote.status)

while remote.status not in ("successful", "failed", "deleted"):
    print("Waiting for February request...")
    time.sleep(30)
    remote.update()

if remote.status != "successful":
    raise RuntimeError(f"CDS request ended with status: {remote.status}")

print("February request completed. Starting download...")
print("Destination:", OUTPUT)

remote.download(str(OUTPUT))

if not OUTPUT.exists() or OUTPUT.stat().st_size == 0:
    raise RuntimeError("Download failed or output file is empty.")

print("\nFEBRUARY PM10 DOWNLOAD COMPLETE")
print("File:", OUTPUT)
print("Size:", f"{OUTPUT.stat().st_size / (1024**3):.2f} GB")