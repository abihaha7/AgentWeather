
import cdsapi

dataset = "cams-europe-air-quality-reanalyses"

request = {
    "variable": ["particulate_matter_2.5um"],
    "model": ["ensemble"],
    "level": ["0"],
    "type": ["validated_reanalysis"],
    "year": ["2023"],
    "month": ["01"]
}

client = cdsapi.Client()

client.retrieve(
    dataset,
    request,
    "data/raw/cams_test/cams_pm25_2023_01_ranged.nc"
)
