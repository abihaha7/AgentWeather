# ERA5 full-period validation

## Scope

Validation period: 2023-01-01 through 2025-12-31 (inclusive) for London, UK.

Source: Open-Meteo Historical Weather API with `models=era5`.

Provenance: ERA5 is reanalysis data, not direct station observations.

## API availability

- Endpoint: `https://archive-api.open-meteo.com/v1/archive`
- Model: `era5`
- Status: HTTP 200 for each yearly request
- Request settings: `timezone=UTC`, `temperature_unit=celsius`, `precipitation_unit=mm`, `wind_speed_unit=kmh`
- Validation data saved to: `C:\Users\HP\AgentWeather\data\validation\era5_full_period\era5_full_period_hourly.csv`

## Temporal completeness

- Expected total rows: 26304
- Actual total rows: 26304
- Difference: 0
- Duplicate timestamps: 0
- Missing timestamps: 0

## Per-year audit

| Year | Expected | Actual | Missing timestamps | Duplicate timestamps | First timestamp | Last timestamp |
|---|---:|---:|---:|---:|---|---|
| 2023 | 8760 | 8760 | 0 | 0 | 2023-01-01T00:00:00+00:00 | 2023-12-31T23:00:00+00:00 |
| 2024 | 8784 | 8784 | 0 | 0 | 2024-01-01T00:00:00+00:00 | 2024-12-31T23:00:00+00:00 |
| 2025 | 8760 | 8760 | 0 | 0 | 2025-01-01T00:00:00+00:00 | 2025-12-31T23:00:00+00:00 |

## Per-variable audit

| Variable | Missing values | Non-finite values |
|---|---:|---:
| temperature_2m | 0 | 0 |
| precipitation | 0 | 0 |
| relative_humidity_2m | 0 | 0 |
| wind_speed_10m | 0 | 0 |
| wind_direction_10m | 0 | 0 |

## Quality assessment

- All requested hourly variables were returned in each yearly payload.
- No duplicate timestamps were observed in the combined yearly extracts.
- No missing timestamps were observed across the full validation period.
- The data remained in UTC throughout validation.

## Backfill recommendation

The validation supports ERA5 as a source that is operationally available and temporally complete for the requested 2023-2025 London window within this controlled test. However, this validation is not an approval for production historical backfill. The source is reanalysis, not direct station observation, and downstream forecasting decisions remain separate from the API validity check.
