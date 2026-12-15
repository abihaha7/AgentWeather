
from pathlib import Path
from zipfile import ZipFile, BadZipFile
from ecmwf.datastores import Client
import cdsapi
import requests
import time

REQUEST_ID = "dc2bfb43-89b9-4209-804f-99907cdfcba4"

folder = Path("data/raw/cams_test")
part = folder / "cams_no2_2023_09_ranged.nc.part"
output = folder / "cams_no2_2023_09_ranged.nc"

CHUNK_SIZE = 8 * 1024 * 1024
MAX_ATTEMPTS = 5

if output.exists():
    raise FileExistsError(f"Will not overwrite: {output}")

folder.mkdir(parents=True, exist_ok=True)

legacy = cdsapi.Client()

client = Client(
    url=legacy.url,
    key=legacy.key,
    maximum_tries=2,
    retry_after=10,
)

print("Retrieving September request results...", flush=True)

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

session = requests.Session()

try:
    with part.open("ab") as file:
        offset = existing

        while offset < total:
            end = min(offset + CHUNK_SIZE - 1, total - 1)
            expected_bytes = end - offset + 1

            headers = {
                "Range": f"bytes={offset}-{end}"
            }

            for attempt in range(1, MAX_ATTEMPTS + 1):
                try:
                    print(
                        f"\nDownloading bytes {offset:,}-{end:,} "
                        f"(attempt {attempt}/{MAX_ATTEMPTS})",
                        flush=True,
                    )

                    with session.get(
                        download_url,
                        headers=headers,
                        stream=True,
                        timeout=(30, 300),
                    ) as response:

                        if response.status_code != 206:
                            raise RuntimeError(
                                f"Expected HTTP 206, got "
                                f"{response.status_code}"
                            )

                        content_range = response.headers.get(
                            "Content-Range", ""
                        )

                        expected_range = (
                            f"bytes {offset}-{end}/{total}"
                        )

                        if content_range != expected_range:
                            raise RuntimeError(
                                f"Incorrect Content-Range: "
                                f"{content_range}; expected "
                                f"{expected_range}"
                            )

                        chunk = bytearray()

                        for block in response.iter_content(
                            chunk_size=1024 * 1024
                        ):
                            if block:
                                chunk.extend(block)

                    if len(chunk) != expected_bytes:
                        raise RuntimeError(
                            f"Incorrect chunk length: {len(chunk)}; "
                            f"expected {expected_bytes}"
                        )

                    file.write(chunk)
                    file.flush()

                    offset += len(chunk)

                    print(
                        f"Progress: {offset:,}/{total:,} bytes "
                        f"({offset / total * 100:.2f}%)",
                        flush=True,
                    )

                    break

                except Exception as exc:
                    print(
                        f"Attempt {attempt} failed: {exc}",
                        flush=True,
                    )

                    if attempt == MAX_ATTEMPTS:
                        raise

                    time.sleep(min(10 * attempt, 60))

        file.flush()

finally:
    session.close()

actual_size = part.stat().st_size

if actual_size != total:
    raise RuntimeError(
        f"Final size mismatch: {actual_size:,} != {total:,}"
    )

print("\nDownload finished. Checking ZIP integrity...", flush=True)

try:
    with ZipFile(part, "r") as archive:
        bad_file = archive.testzip()

        if bad_file is not None:
            raise BadZipFile(
                f"Corrupt file inside archive: {bad_file}"
            )

except BadZipFile:
    raise

print("ZIP integrity: passed", flush=True)

part.rename(output)

print("\nSUCCESS!", flush=True)
print(f"Saved archive: {output}", flush=True)
print(f"Final size: {output.stat().st_size:,} bytes", flush=True)
