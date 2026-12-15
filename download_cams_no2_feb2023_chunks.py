
from pathlib import Path
from zipfile import ZipFile, BadZipFile
import cdsapi
from ecmwf.datastores import Client
import time

REQUEST_ID = "8eb7e893-5d49-424d-9404-a7a1d11db639"

folder = Path("data/raw/cams_test")
part = folder / "cams_no2_2023_02_ranged.nc.part"
output = folder / "cams_no2_2023_02_ranged.nc"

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

results = client.get_results(REQUEST_ID)
total = int(results.content_length)

if total <= 0:
    raise RuntimeError(f"Invalid archive size: {total}")

if part.exists():
    downloaded = part.stat().st_size

    if downloaded > total:
        raise RuntimeError(
            f"Partial file is larger than expected: {downloaded}"
        )

    if downloaded % CHUNK_SIZE != 0 and downloaded != total:
        raise RuntimeError(
            f"Partial file ends mid-chunk ({downloaded} bytes). "
            "Preserving it for inspection."
        )
else:
    downloaded = 0

print("Resuming February CAMS archive download")
print("Request:", REQUEST_ID)
print("Total MB:", round(total / (1024**2), 2))
print("Already downloaded MB:", round(downloaded / (1024**2), 2))

while downloaded < total:
    start = downloaded
    end = min(start + CHUNK_SIZE - 1, total - 1)
    expected = end - start + 1

    success = False
    last_error = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        response = None

        try:
            response = results.session.get(
                results.location,
                headers={
                    **results.headers,
                    "Range": f"bytes={start}-{end}",
                },
                stream=True,
                timeout=(30, 120),
            )

            if response.status_code != 206:
                raise RuntimeError(
                    f"Unexpected HTTP status: {response.status_code}"
                )

            expected_range = f"bytes {start}-{end}/{total}"
            actual_range = response.headers.get("Content-Range")

            if actual_range != expected_range:
                raise RuntimeError(
                    f"Unexpected Content-Range: {actual_range}"
                )

            chunk = bytearray()

            for block in response.iter_content(1024 * 1024):
                if block:
                    chunk.extend(block)

            if len(chunk) != expected:
                raise RuntimeError(
                    f"Received {len(chunk)} bytes; expected {expected}"
                )

            with part.open("ab") as file:
                file.write(chunk)

            downloaded += len(chunk)
            success = True

            print(
                f"Downloaded {downloaded:,}/{total:,} bytes "
                f"({downloaded / total * 100:.1f}%)"
            )
            break

        except Exception as exc:
            last_error = str(exc)
            print(f"Chunk attempt {attempt} failed: {last_error}")

            if attempt < MAX_ATTEMPTS:
                time.sleep(5 * attempt)

        finally:
            if response is not None:
                response.close()

    if not success:
        raise RuntimeError(
            f"Could not download bytes {start}-{end}. "
            f"Partial progress preserved at {part}. "
            f"Last error: {last_error}"
        )

print("\nAll bytes downloaded.")

if part.stat().st_size != total:
    raise RuntimeError("Final file size does not match expected size.")

print("Checking ZIP integrity...")

with ZipFile(part, "r") as archive:
    bad_member = archive.testzip()

    if bad_member:
        raise BadZipFile(f"Corrupt archive member: {bad_member}")

    for item in archive.infolist():
        print("Internal file:", item.filename)
        print("Internal size (MB):", round(item.file_size / (1024**2), 2))

part.rename(output)

print("\nSUCCESS!")
print("Final file:", output)
print("Size (MB):", round(output.stat().st_size / (1024**2), 2))
print("ZIP integrity: passed")
