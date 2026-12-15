
import os
import re
import time
import requests
import cdsapi

REQUEST_ID = "921c5f7a-2d7c-40da-866b-d8968eec028b"
TARGET = "data/raw/cams_test/cams_pm25_2023_12_ranged.nc"

CHUNK_SIZE = 1024 * 1024
MAX_RETRIES = 30
RETRY_DELAY = 10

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

print("Expected size:", expected_size, "bytes")

for attempt in range(1, MAX_RETRIES + 1):

    offset = os.path.getsize(TARGET) if os.path.exists(TARGET) else 0

    print(f"\nAttempt {attempt}/{MAX_RETRIES}")
    print("Already downloaded:", offset, "bytes")

    if offset == expected_size:
        print("\nDecember PM2.5 download complete.")
        break

    if offset > expected_size:
        raise RuntimeError("File is larger than expected. Stopping safely.")

    headers = {"Range": f"bytes={offset}-"} if offset else {}

    try:
        with requests.get(
            download_url,
            headers=headers,
            stream=True,
            timeout=(30, 120)
        ) as response:

            print("HTTP status:", response.status_code)

            if offset == 0:
                if response.status_code != 200:
                    raise RuntimeError("Unexpected response for fresh download.")
            else:
                content_range = response.headers.get("Content-Range", "")
                match = re.fullmatch(
                    r"bytes (\d+)-(\d+)/(\d+)",
                    content_range
                )

                if response.status_code != 206 or not match:
                    raise RuntimeError(
                        "Server did not confirm resume. File not modified."
                    )

                start, end, total = map(int, match.groups())

                if start != offset or total != expected_size:
                    raise RuntimeError(
                        "Range mismatch. File not modified."
                    )

            mode = "ab" if offset else "wb"
            received = 0

            with open(TARGET, mode) as output:
                for chunk in response.iter_content(
                    chunk_size=CHUNK_SIZE
                ):
                    if chunk:
                        output.write(chunk)
                        received += len(chunk)

            print("Bytes received:", received)

        final_size = os.path.getsize(TARGET)
        print("Current file size:", final_size)

        if final_size == expected_size:
            print("\nDecember PM2.5 download complete.")
            break

        if final_size > expected_size:
            raise RuntimeError("File exceeded expected size.")

        print("Transfer ended before completion.")

    except (requests.exceptions.RequestException, OSError) as error:
        print("Connection interrupted:", error)

    if attempt < MAX_RETRIES:
        print(f"Retrying in {RETRY_DELAY} seconds...")
        time.sleep(RETRY_DELAY)

else:
    print("\nMaximum retry attempts reached.")
    print("The partial file has been preserved.")
    print("Run this script again later to continue.")

final_size = os.path.getsize(TARGET) if os.path.exists(TARGET) else 0

print("\nFinal saved size:", final_size)
print("Expected size:", expected_size)

if final_size == expected_size:
    print("Size verification: PASSED")
