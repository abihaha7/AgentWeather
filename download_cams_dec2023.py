
import cdsapi
from pathlib import Path

dataset = "cams-europe-air-quality-reanalyses"

request = {
    "variable": ["nitrogen_dioxide"],
    "model": ["ensemble"],
    "level": ["0"],
    "type": ["validated_reanalysis"],
    "year": ["2023"],
    "month": ["12"],
}

output_file = Path(
    "data/raw/cams_test/cams_no2_2023_12_ranged.nc"
)

output_file.parent.mkdir(parents=True, exist_ok=True)

client = cdsapi.Client()

print("Submitting December 2023 CAMS request...")
print("Waiting for CDS to prepare the archive...")

client.retrieve(
    dataset,
    request,
    str(output_file)
)

print("\nDownload completed!")
print(f"Saved to: {output_file}")
print(f"File size: {output_file.stat().st_size / (1024 * 1024):.2f} MB")
