# London Bloomsbury AURN PM2.5 Hourly Source Validation, 2023–2025

**Audit generated:** 2026-11-26T12:13:51.619937+00:00

## 1. Scope

- Station: London Bloomsbury (CLL2)
- UK-AIR station ID: UKA00211
- Pollutant: PM2.5
- Series: `PM<sub>2.5</sub> particulate matter (Hourly measured)`
- Years: 2023, 2024, 2025
- Resolution: Hourly
- Official series start: 1998-03-26
- Measurement method: FIDAS (site metadata); file unit label includes Ref.eq

## 2. Annual PM2.5 results

| Year | Expected hours | Source rows | Numeric | Ratified usable | Provisional | As supplied | Unflagged | Missing fields | Coverage |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 8760 | 8760 | 8508 | 8508 | 0 | 0 | 0 | 252 | 97.123% |
| 2024 | 8784 | 8784 | 8255 | 8255 | 0 | 0 | 0 | 529 | 93.978% |
| 2025 | 8760 | 8760 | 8748 | 8748 | 0 | 0 | 0 | 12 | 99.863% |

## 3. Full-period summary

- Expected hourly records: 26304
- Actual timestamp rows: 26304
- Finite numeric measurements: 25511
- Usable ratified measurements: 25511
- Provisional numeric measurements: 0
- As-supplied numeric measurements: 0
- Unflagged numeric measurements: 0
- Blank measurement fields: 793
- Invalid/non-finite values: 0
- Negative numeric values: 0
- Usable ratified coverage: 96.985%

## 4. Timestamp structure

- Expected timestamps: 26304
- Missing timestamps: 0
- Duplicate timestamps: 0
- Out-of-range timestamps: 0
- Source order monotonic: True
- Complete unique axis: True

### Annual timestamp checks

**2023**
- Missing timestamps: 0
- Duplicate timestamps: 0
- Out-of-range timestamps: 0
- Monotonic source order: True
- Chronological first timestamp: 2023-01-01T01:00:00+00:00
- Chronological last timestamp: 2024-01-01T00:00:00+00:00
- Longest missing usable ratified-data gap: 214 hour(s), from 2023-12-23T03:00:00+00:00 to 2024-01-01T00:00:00+00:00.

**2024**
- Missing timestamps: 0
- Duplicate timestamps: 0
- Out-of-range timestamps: 0
- Monotonic source order: True
- Chronological first timestamp: 2024-01-01T01:00:00+00:00
- Chronological last timestamp: 2025-01-01T00:00:00+00:00
- Longest missing usable ratified-data gap: 483 hour(s), from 2024-11-12T13:00:00+00:00 to 2024-12-02T15:00:00+00:00.

**2025**
- Missing timestamps: 0
- Duplicate timestamps: 0
- Out-of-range timestamps: 0
- Monotonic source order: True
- Chronological first timestamp: 2025-01-01T01:00:00+00:00
- Chronological last timestamp: 2026-01-01T00:00:00+00:00
- Longest missing usable ratified-data gap: 3 hour(s), from 2025-02-10T13:00:00+00:00 to 2025-02-10T15:00:00+00:00.

## 5. Quality-flag interpretation

- `R`: Ratified.
- `P`: Provisional.
- `P*`: As supplied.
- Blank status: not assumed to be ratified.
- Other flags: reported separately and excluded from usable coverage.

Usable coverage includes only finite, non-negative numeric PM2.5 readings with the `R` quality flag.

## 6. File provenance

The validator reads existing local files. It does not make live HTTP requests. HTTP status and original download timestamps were not established by this audit.

### CLL2_2023_hourly_site.csv
- Local path: `data\raw\uk_air_historical\CLL2_2023_hourly_site.csv`
- Local file present: True
- File size: 1,242,150 bytes
- Supplied by UK-AIR date in header: 14/3/2024
- Source URL: https://uk-air.defra.gov.uk/datastore/data_files/site_data/CLL2_2023.csv?v=1

### CLL2_2024_hourly_site.csv
- Local path: `data\raw\uk_air_historical\CLL2_2024_hourly_site.csv`
- Local file present: True
- File size: 1,208,518 bytes
- Supplied by UK-AIR date in header: 30/4/2025
- Source URL: https://uk-air.defra.gov.uk/datastore/data_files/site_data/CLL2_2024.csv?v=1

### CLL2_2025_hourly_site.csv
- Local path: `data\raw\uk_air_historical\CLL2_2025_hourly_site.csv`
- Local file present: True
- File size: 1,249,320 bytes
- Supplied by UK-AIR date in header: 13/3/2026
- Source URL: https://uk-air.defra.gov.uk/datastore/data_files/site_data/CLL2_2025.csv?v=1

## 7. Methodology and limitations

- This is a station-specific audit for London Bloomsbury (CLL2), not a complete representation of all London.
- UK-AIR quality flags distinguish ratified, provisional, and as-supplied data. Numeric values without an R flag are not treated as ratified.
- Previously ratified observations may later be changed or deleted following further quality assurance.
- PM2.5 is identified as a FIDAS measurement in station metadata. The file unit label includes Ref.eq and is preserved as supplied.
- The audit does not establish the cause of missing observations or guarantee future source availability.
- This audit covers hourly PM2.5 only. It does not audit other pollutants, SO2 15-minute files, DAQI, or reconstructed AQI.
- No interpolation, imputation, clipping, unit conversion, timestamp shifting, or dataset promotion was performed.

## 8. Source references

- Station Information: https://uk-air.defra.gov.uk/networks/site-info?uka_id=UKA00211
- Flat File Downloads: https://uk-air.defra.gov.uk/data/flat_files?site_id=CLL2
- Aurn Network Information: https://uk-air.defra.gov.uk/networks/network-info?view=aurn
- Uk Air Data Selector: https://uk-air.defra.gov.uk/data/data_selector
- Ratification Changes: https://uk-air.defra.gov.uk/data/changes-to-ratified-data

## 9. Source-availability decision

**Status: Suitable for controlled pilot review**

All three annual files contain usable ratified PM2.5 measurements and complete unique hourly timestamp axes. This is a source-availability finding, not approval for automatic dataset promotion or model training.

This decision is limited to source availability and structural quality. It does not approve dataset promotion, model training, or AQI reconstruction.
