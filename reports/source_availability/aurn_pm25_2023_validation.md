# London Bloomsbury AURN PM2.5 Source Audit — 2023

Audit generated: 2026-11-26T12:20:35.852022+00:00

## Scope
- Station: London Bloomsbury (CLL2)
- Pollutant: PM2.5 only
- Period: January–December 2023
- Resolution: hourly

## PM2.5 results
- Expected hours: 8760
- Source rows: 8760
- Finite numeric measurements: 8508
- Ratified numeric measurements: 8508
- Usable ratified measurements: 8508
- Provisional measurements: 0
- As-supplied measurements: 0
- Unflagged measurements: 0
- Blank measurements: 252
- Invalid/non-finite values: 0
- Negative numeric values: 0
- Usable ratified coverage: 97.123%

## Timestamp checks
- Missing timestamps: 0
- Duplicate timestamps: 0
- Out-of-range timestamps: 0
- Source order monotonic: True
- Complete unique axis: True
- First timestamp: 2023-01-01T01:00:00+00:00
- Last timestamp: 2024-01-01T00:00:00+00:00

## Longest missing usable-data gap
- 214 hour(s), from 2023-12-23T03:00:00+00:00 to 2024-01-01T00:00:00+00:00

## Quality flags
- R: Ratified
- P: Provisional
- P*: As supplied
- Blank: Unflagged; not counted as ratified

## Source and limitations
- File: `data\raw\uk_air_historical\CLL2_2023_hourly_site.csv`
- File size: 1,242,150 bytes
- UK-AIR supplied date: 14/3/2024
- Existing local file only; no live download was attempted.
- No imputation, interpolation, clipping, unit conversion, or timestamp shifting.
- This does not repeat the completed CAMS/AURN alignment or grid-cell analysis.

## Decision
**Suitable for controlled pilot review**

This is a source-availability finding, not automatic approval for dataset promotion or model training.
