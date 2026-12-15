
import os
import time
import zipfile
from pathlib import Path

import cdsapi
import requests
from ecmwf.datastores import Client


# ============================================================
# OCTOBER 2023 CAMS NO2 CHUNK DOWNLOADER
# ============================================================

REQUEST_ID = "394e8c52-c36d-4617-912f-631a77f079e4"

folder = Path("data/raw/cams_test")
part = folder / "cams_no2_2023_10_ranged.nc.part"
output = folder / "cams_no2_2023_10_ranged.nc"

CHUNK_SIZE = 8 * 1024 * 1024
MAX_ATTEMPTS = 5

if output.exists():
    raise FileExistsError(f"Will not overwrite: {output}")

folder.mkdir(parents=True, exist_ok=True)

# Use the existing CDS credentials, exactly as in September.
legacy = cdsapi.Client()

client = Client(
    url=legacy.url,
    key=legacy.key,
    maximum_tries=2,
    retry_after=10,
)

print("Retrieving October request results...", flush=True)

results = client.get_results(REQUEST_ID)
total = int(results.content_length)
download_url = results.location

if total <= 0:
    raise RuntimeError(f"Invalid archive size: {total}")

print(f"Archive size: {total:,} bytes", flush=True)
print(f"Chunk size: {CHUNK_SIZE:,} bytes", flush=True)

existing = part.stat().st_size if part.exists() else 0

if existing > total:
    raise RuntimeError(
        f"Partial file is larger than expected: {existing} > {total}"
    )

if existing:
    print(
        f"Resuming from {existing:,} bytes "
        f"({existing / total * 100:.2f}%)",
        flush=True,
    )
else:
    print("Starting new download...", flush=True)


def download_chunk(start, end):
    headers = {
        "Range": f"bytes={start}-{end}"
    }

    expected_size = end - start + 1

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.get(
                download_url,
                headers=headers,
                timeout=180,
            )

            try:
                if response.status_code != 206:
                    raise RuntimeError(
                        f"HTTP {response.status_code}"
                    )

                expected_range = f"bytes {start}-{end}/{total}"
                actual_range = response.headers.get(
                    "Content-Range", ""
                )

                if actual_range != expected_range:
                    raise RuntimeError(
                        f"Incorrect Content-Range: {actual_range}"
                    )

                data = response.content

                if len(data) != expected_size:
                    raise RuntimeError(
                        f"Incorrect chunk length: {len(data)} "
                        f"expected {expected_size}"
                    )

                return data

            finally:
                response.close()

        except Exception as error:
            print(
                f"Chunk {start}-{end}, attempt "
                f"{attempt}/{MAX_ATTEMPTS}: {error}",
                flush=True,
            )

            if attempt == MAX_ATTEMPTS:
                raise

            time.sleep(min(attempt * 5, 30))


with open(part, "ab") as file:
    start = existing

    while start < total:
        end = min(start + CHUNK_SIZE - 1, total - 1)

        print(
            f"Downloading bytes {start:,}-{end:,}",
            flush=True,
        )

        data = download_chunk(start, end)

        file.write(data)
        file.flush()
        os.fsync(file.fileno())

        start = end + 1

        print(
            f"Progress: {start:,}/{total:,} bytes "
            f"({start / total * 100:.2f}%)",
            flush=True,
        )


actual_size = part.stat().st_size

if actual_size != total:
    raise RuntimeError(
        f"Size mismatch: {actual_size} != {total}"
    )

print("\nDownload finished. Checking ZIP integrity...", flush=True)

if not zipfile.is_zipfile(part):
    raise RuntimeError(
        "Downloaded file is not a valid ZIP archive. "
        "Partial file preserved."
    )

with zipfile.ZipFile(part, "r") as archive:
    bad_member = archive.testzip()

    if bad_member is not None:
        raise RuntimeError(
            f"ZIP integrity failed: {bad_member}"
        )

    print("ZIP integrity check passed.", flush=True)

    for member in archive.infolist():
        print(
            f"{member.filename} ({member.file_size:,} bytes)",
            flush=True,
        )

os.replace(part, output)

print("\n========== OCTOBER DOWNLOAD COMPLETE ==========", flush=True)
print(f"Saved: {output}", flush=True)
print(f"Size: {output.stat().st_size:,} bytes", flush=True)
