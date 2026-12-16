# CAMS NO2 Validation — February 2023

## 1. Purpose

This validation compares hourly nitrogen dioxide (NO2) concentrations from the Copernicus Atmosphere Monitoring Service (CAMS) European air quality reanalysis against ratified measurements from the UK Automatic Urban and Rural Network (AURN).

The comparison uses the London Bloomsbury monitoring station (CLL2) and the corresponding CAMS grid cell.

The aim is to assess how closely the CAMS data agrees with the ground-based measurements, check timestamp alignment, and document data availability and limitations before using the data in AgentWeather.

## 2. Data Sources

### CAMS

- Dataset: `cams-europe-air-quality-reanalyses`
- Variable: `nitrogen_dioxide`
- Model: `ensemble`
- Level: `0`
- Data type: `validated_reanalysis`
- Month: February 2023
- Archive: `data/raw/cams_test/cams_no2_2023_02_ranged.nc`
- Extracted variable: `no2`
- Units: micrograms per cubic metre (µg/m³)
- Grid cell: latitude index 215, longitude index 248
- Approximate grid location: 51.55° N, 0.15° W

The CAMS timestamps are in UTC. The NetCDF metadata identifies the concentration data as a time mean, but the available metadata does not conclusively establish the precise physical interval represented by each timestamp.

### AURN

- Station: London Bloomsbury (CLL2)
- Site code: UKA00211
- Latitude: 51.522290
- Longitude: -0.125889
- Site type: Urban Background
- Source file: `data/raw/uk_air_historical/CLL2_2023_hourly_site.csv`
- Pollutant: NO2

Only ratified (`R`) observations with valid, non-negative NO2 values were used in the comparison.

AURN timestamps are supplied as GMT hour-ending values. The 24:00 convention was handled during parsing, and one hour was subtracted to convert the hour-ending timestamps to the corresponding hourly timestamps. The resulting timestamps were localized to UTC.

## 3. Data Availability and Matching

- CAMS hourly records: 672
- Raw AURN records in the source file: 8,760
- Ratified AURN records in the source file: 8,678
- Successfully parsed AURN timestamps: 8,760
- Unparsed AURN timestamps: 0
- Matched CAMS and AURN observations: 644
- Unmatched CAMS observations: 28
- Match coverage: 95.83%

All 28 unmatched CAMS timestamps had corresponding raw AURN records. However, the AURN NO2 values and status fields were missing for those records.

These observations were excluded from the comparison. They were not replaced with zero or interpolated values.

## 4. Timestamp Alignment

Three timestamp configurations were compared:

1. CAMS shifted one hour earlier (-1 hour).
2. Original CAMS timestamps (no shift).
3. CAMS shifted one hour later (+1 hour).

All three comparisons used 644 matched records.

| CAMS timestamp adjustment | Correlation | MAE (µg/m³) | RMSE (µg/m³) | Bias (µg/m³) |
|---|---:|---:|---:|---:|
| -1 hour | 0.6800 | 12.4853 | 15.9287 | -2.9325 |
| No shift | 0.7033 | 12.1681 | 15.3719 | -2.9433 |
| +1 hour | 0.6888 | 12.5825 | 15.7240 | -2.9882 |

The unchanged timestamps produced the highest correlation and lowest MAE and RMSE.

For the working dataset, the original CAMS timestamps will therefore be retained without an additional shift.

This is an empirical alignment decision, not proof of the exact physical averaging interval represented by CAMS. The time-mean metadata does not provide enough information to establish that convention conclusively.

## 5. Validation Results

Using the original CAMS timestamps:

| Metric | Result |
|---|---:|
| CAMS records | 672 |
| Matched records | 644 |
| Match coverage | 95.83% |
| Correlation | 0.7033 |
| MAE | 12.1681 µg/m³ |
| RMSE | 15.3719 µg/m³ |
| Bias (CAMS - AURN) | -2.9433 µg/m³ |

The negative overall bias indicates that CAMS was lower than AURN on average across the matched observations.

The correlation indicates a moderate relationship between the two datasets, but the errors show that the concentrations are not interchangeable at individual hourly observations.

## 6. Error Patterns

### By hour

The hourly error analysis shows that the agreement changes throughout the day.

Some afternoon hours show a stronger negative bias, while several evening hours show a positive bias. This suggests that the overall monthly bias does not describe the full daily error pattern.

The hourly results are saved in:

`data/processed/cams_aurn_alignment_feb2023_hourly.csv`

### By concentration band

| CAMS concentration band (µg/m³) | Records | MAE (µg/m³) | RMSE (µg/m³) | Bias (µg/m³) |
|---|---:|---:|---:|---:|
| 0-10 | 16 | 3.6265 | 7.1100 | 1.4219 |
| 10-20 | 92 | 9.6804 | 14.6158 | 4.9501 |
| 20-40 | 296 | 12.1123 | 15.0924 | -2.1125 |
| 40-60 | 152 | 13.9550 | 16.4134 | -6.1431 |
| 60-100 | 88 | 13.4232 | 16.2860 | -9.2566 |

The larger concentration bands show substantial errors, with a tendency toward underestimation in the 40-60 and 60-100 µg/m³ bands.

### Largest individual discrepancies

Some of the largest differences occurred on 11 and 12 February.

For example:

- 11 February, 21:00 UTC: CAMS 76.72 µg/m³; AURN 17.62 µg/m³.
- 12 February, 04:00 UTC: CAMS 64.16 µg/m³; AURN 12.91 µg/m³.
- 11 February, 22:00 UTC: CAMS 75.93 µg/m³; AURN 25.63 µg/m³.

These observations have been retained. They should be investigated further rather than removed as outliers without supporting evidence.

## 7. January and February Comparison

| Metric | January 2023 | February 2023 |
|---|---:|---:|
| Match coverage | 98.92% | 95.83% |
| Correlation | 0.8263 | 0.7033 |
| MAE (µg/m³) | 8.9414 | 12.1681 |
| RMSE (µg/m³) | 12.5442 | 15.3719 |
| Bias (µg/m³) | -3.9087 | -2.9433 |

February shows weaker agreement and higher errors than January.

This difference highlights that CAMS-to-station agreement varies over time. January's validation performance should not be treated as representative of every month.

## 8. Limitations

- CAMS represents a gridded model/reanalysis value, while AURN represents a measurement at a specific monitoring station.
- The CAMS grid cell and the station location are close, but they are not the same physical location.
- Differences may reflect spatial representativeness, model behaviour, measurement variability, or other factors.
- CAMS metadata identifies the data as a time mean but does not conclusively establish the precise timestamp-to-averaging-interval convention.
- The unchanged timestamp alignment performed best in this diagnostic, but this does not prove the physical interval convention.
- Twenty-eight hourly AURN records had missing NO2 values and could not be used.
- Large discrepancies, particularly on 11-12 February, require further investigation.
- The validation covers one station and one month. It should not be generalized to all of London or the full year.

## 9. Output Files

The validation and diagnostic scripts generated the following files:

- `data/processed/cams_aurn_no2_validation_feb2023.csv`
- `data/processed/cams_aurn_alignment_diagnostic_feb2023.csv`
- `data/processed/cams_aurn_alignment_feb2023_shift_-1h.csv`
- `data/processed/cams_aurn_alignment_feb2023_shift_+0h.csv`
- `data/processed/cams_aurn_alignment_feb2023_shift_+1h.csv`
- `data/processed/cams_aurn_alignment_feb2023_same_timestamp.csv`
- `data/processed/cams_aurn_alignment_feb2023_hourly.csv`
- `data/processed/cams_aurn_alignment_feb2023_concentration_bands.csv`
- `data/processed/cams_aurn_alignment_feb2023_daily.csv`

The original February validation CSV was not overwritten by the alignment diagnostic.

## 10. Working Decision

For February 2023:

- Retain the original CAMS timestamps without an additional hour shift.
- Use only valid, ratified AURN observations for direct comparisons.
- Keep missing AURN observations missing; do not replace them with zero or interpolate them for this validation.
- Retain large discrepancies for investigation rather than automatically removing them.
- Keep the spatial and timestamp-interval limitations documented.

The same unchanged-timestamp alignment also performed best in January. This provides initial consistency across two months, but further monthly validation is needed before treating it as a year-wide working convention.
