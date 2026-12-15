
import os
import re
import requests
import cdsapi

REQUEST_ID = "103648e8-0a4c-4b6e-8fdc-e3b881c73988"
TARGET = "data/raw/cams_test/cams_pm25_2023_03_ranged.nc"
CHUNK_SIZE = 1024 * 1024

client = cdsapi.Client()
remote = client.client.get_remote(REQUEST_ID)

print("Request ID:", REQUEST_ID)
print("Status:", remote.status)

if remote.status != "successful":
    print("CDS request is not ready yet. No download started.")
    raise SystemExit

results = remote.get_results()
expected_size = results.content_length
download_url = results.location

offset = os.path.getsize(TARGET) if os.path.exists(TARGET) else 0

print("Expected size:", expected_size, "bytes")
print("Already downloaded:", offset, "bytes")

if offset >= expected_size:
    print("File is already complete.")
    raise SystemExit

headers = {"Range": f"bytes={offset}-"} if offset else {}

with requests.get(
    download_url,
    headers=headers,
    stream=True,
    timeout=(30, 120)
) as response:

    print("HTTP status:", response.status_code)

    if offset == 0 and response.status_code != 200:
        raise RuntimeError("Unexpected response. File not modified.")

    if offset:
        content_range = response.headers.get("Content-Range", "")
        match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", content_range)

        if response.status_code != 206 or not match:
            raise RuntimeError("Server did not confirm resume. File not modified.")

        start, end, total = map(int, match.groups())

        if start != offset or total != expected_size:
            raise RuntimeError("Range mismatch. File not modified.")

    mode = "ab" if offset else "wb"
    received = 0

    with open(TARGET, mode) as output:
        for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
            if chunk:
                output.write(chunk)
                received += len(chunk)

final_size = os.path.getsize(TARGET)

print("Bytes received:", received)
print("Final file size:", final_size)
print("Expected file size:", expected_size)

if final_size == expected_size:
    print("March PM2.5 download complete.")
else:
    print("Download incomplete. Run this same script to resume.")
