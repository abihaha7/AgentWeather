
import cdsapi

dataset = "cams-europe-air-quality-reanalyses"

request = {
    "variable": ["nitrogen_dioxide"],
    "model": ["ensemble"],
    "level": ["0"],
    "type": ["validated_reanalysis"],
    "year": ["2023"],
    "month": ["11"]
}

client = cdsapi.Client()

client.retrieve(dataset, request).download(
    "data/raw/cams_test/cams_no2_2023_11_ranged.nc"
)
