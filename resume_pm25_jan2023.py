
import os
import re
import requests
import cdsapi

REQUEST_ID = "6dc80a71-df92-4b25-abfe-6ae34d4fbe07"
TARGET = "data/raw/cams_test/cams_pm25_2023_01_ranged.nc"
EXPECTED_SIZE = 875173937
CHUNK_SIZE = 1024 * 1024

# Check the existing partial file.
if not os.path.exists(TARGET):
    raise FileNotFoundError(TARGET)

offset = os.path.getsize(TARGET)

print(f"Existing file: {offset:,} bytes")
print(f"Expected total: {EXPECTED_SIZE:,} bytes")

if offset >= EXPECTED_SIZE:
    raise RuntimeError("File is already complete or larger than expected.")

# Retrieve the existing successful CDS request.
client = cdsapi.Client()
remote = client.client.get_remote(REQUEST_ID)

if remote.status != "successful":
    raise RuntimeError(f"CDS request status: {remote.status}")

results = remote.get_results()
download_url = results.location

# Request only the bytes missing from the local file.
headers = {"Range": f"bytes={offset}-"}

print(f"Requesting remaining bytes from offset {offset:,}...")

with requests.get(
    download_url,
    headers=headers,
    stream=True,
    timeout=(30, 120)
) as response:

    print("HTTP status:", response.status_code)
    print("Content-Range:", response.headers.get("Content-Range"))

    if response.status_code != 206:
        raise RuntimeError(
            "Server did not confirm a partial response. "
            "Existing file has not been modified."
        )

    content_range = response.headers.get("Content-Range", "")
    match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", content_range)

    if not match:
        raise RuntimeError("Invalid Content-Range. File not modified.")

    start, end, total = map(int, match.groups())

    if start != offset or total != EXPECTED_SIZE:
        raise RuntimeError(
            "Range does not match the existing file. File not modified."
        )

    received = 0

    with open(TARGET, "ab") as output:
        for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
            if chunk:
                output.write(chunk)
                received += len(chunk)

    print(f"Bytes received this session: {received:,}")

final_size = os.path.getsize(TARGET)

print(f"Final file size: {final_size:,} bytes")

if final_size == EXPECTED_SIZE:
    print("Download complete. File size verified.")
else:
    print("Transfer incomplete. Keep this file; rerun this script to continue.")
