# CAMS–AURN NO2 Validation — June 2023

## Purpose

This validation compares hourly CAMS European air-quality reanalysis NO2
against ratified measurements from the London Bloomsbury AURN station (CLL2).

CAMS represents a regional grid cell, while AURN measures pollution at a
specific monitoring station. Differences can reflect both model error
and spatial representativeness.

## Data sources

### CAMS

- Dataset: CAMS European air-quality reanalyses
- Variable: nitrogen dioxide (NO2)
- Model: ensemble
- Level: 0
- Product type: validated reanalysis
- Archive: `data/raw/cams_test/cams_no2_2023_06_ranged.nc`
- Grid cell: latitude index 215, longitude index 248
- Approximate coordinates: 51.55, -0.15
- Units: µg/m3
- Records: 720 hourly values
- Timezone: UTC

### AURN

- Station: London Bloomsbury
- Site code: CLL2
- AURN site ID: UKA00211
- Coordinates: 51.522290, -0.125889
- Site type: Urban Background
- Source file: `data/raw/uk_air_historical/CLL2_2023_hourly_site.csv`
- Raw records: 8,760
- Ratified records: 8,678
- Timestamp parsing failures: 0

AURN timestamps were converted from the GMT hour-ending convention by
subtracting one hour and localising the result to UTC. Only ratified,
non-missing, non-negative NO2 measurements were retained.

## Timestamp and matching results

- CAMS period: 1 June 2023 00:00 UTC to 30 June 2023 23:00 UTC
- Expected hourly records: 720
- Actual CAMS records: 720
- Matched CAMS–AURN records: 719
- Unmatched CAMS records: 1
- Match coverage: 99.86%

The unmatched record was:

- 28 June 2023 at 09:00 UTC
- CAMS NO2: 22.2546 µg/m3
- AURN status: missing
- AURN NO2: missing

The corresponding raw AURN row exists, but its NO2 value and status are
missing. This hour was not filled or interpolated.

## Overall validation results

| Metric | Result |
|---|---:|
| Matched records | 719 |
| Match coverage | 99.86% |
| Correlation | 0.6214 |
| MAE | 6.5676 µg/m3 |
| RMSE | 8.2942 µg/m3 |
| Bias (CAMS - AURN) | -2.2548 µg/m3 |

The negative overall bias indicates that CAMS was lower than AURN on
average for the matched June observations.

## Timestamp alignment sensitivity

The diagnostic compared CAMS timestamps shifted by -1 hour, left unchanged,
and shifted by +1 hour. Each comparison used 719 matched records.

| CAMS shift | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| -1 hour | 0.6256 | 6.4482 | 8.2519 | -2.2440 |
| Unchanged | 0.6214 | 6.5676 | 8.2942 | -2.2548 |
| +1 hour | 0.5850 | 6.9051 | 8.6546 | -2.2563 |

The -1-hour shift performed marginally better on correlation, MAE and RMSE.
The differences were small.

The unchanged timestamp convention is retained as the working convention
for consistency across the monthly validation series. These statistics
alone do not establish the physical averaging interval or timestamp
semantics of the CAMS product. The metadata describes the values as
time means, but no time-bounds variable was available to resolve the
interval convention conclusively.

## Error by hour

The largest hourly MAE occurred at 09:00 UTC (7.8551 µg/m3).
Other relatively high hourly MAEs occurred at 17:00 (7.8418),
15:00 (7.8015), 00:00 (7.7048), and 13:00 (7.6188).

CAMS generally overestimated AURN during 00:00–04:00 and underestimated
it through much of the daytime. Bias became positive again at 21:00–23:00.

This pattern suggests that the size and direction of the differences
varied with time of day.

## Error by concentration band

| AURN concentration band | Records | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| 0–10 | 122 | 3.3272 | 4.8568 | +2.3562 |
| 10–20 | 348 | 5.7700 | 7.3822 | -0.8693 |
| 20–40 | 226 | 9.2439 | 10.4446 | -6.3133 |
| 40–60 | 23 | 9.5257 | 11.3557 | -7.7963 |
| 60+ | 0 | Not available | Not available | Not available |

Errors were larger in the higher concentration bands. There were no matched
observations in the 60+ µg/m3 band during June.

## Largest individual differences

The largest absolute differences included:

| Timestamp (UTC) | CAMS | AURN | CAMS - AURN |
|---|---:|---:|---:|
| 20 Jun 00:00 | 52.9702 | 17.6864 | +35.2838 |
| 20 Jun 01:00 | 49.3413 | 16.8612 | +32.4802 |
| 19 Jun 23:00 | 46.4170 | 14.7577 | +31.6593 |
| 19 Jun 22:00 | 37.6796 | 9.5464 | +28.1332 |
| 21 Jun 22:00 | 35.6048 | 11.2033 | +24.4016 |
| 21 Jun 23:00 | 32.9844 | 10.4292 | +22.5552 |

The largest positive differences were concentrated around 19–21 June,
when CAMS was higher than the station measurements. These observations
were retained; they were not removed as outliers.

## Worst daily results

| Date | Records | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| 13 Jun | 24 | 10.7761 | 11.4563 | -7.8529 |
| 29 Jun | 24 | 9.6139 | 10.9261 | -5.0432 |
| 17 Jun | 24 | 9.3001 | 10.2972 | -7.6054 |
| 20 Jun | 24 | 9.2180 | 13.0417 | +1.6785 |
| 14 Jun | 24 | 8.7700 | 9.9122 | -6.9635 |
| 22 Jun | 24 | 8.7664 | 10.3314 | -1.8042 |
| 3 Jun | 24 | 7.9995 | 9.1217 | -6.7422 |
| 12 Jun | 24 | 7.9026 | 9.7600 | -2.7156 |
| 15 Jun | 24 | 7.6800 | 8.7957 | -4.1983 |
| 7 Jun | 24 | 7.5916 | 8.6458 | -5.1195 |

## Comparison with previous months

| Month | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| January | 0.8263 | 8.9414 | 12.5442 | -3.9087 |
| February | 0.7033 | 12.1681 | 15.3719 | -2.9433 |
| March | 0.6328 | 9.0361 | 12.6205 | -1.9043 |
| April | 0.4970 | 11.1410 | 14.5181 | -2.5358 |
| May | 0.4115 | 8.5474 | 10.6660 | -4.1330 |
| June | 0.6214 | 6.5676 | 8.2942 | -2.2548 |

June had the lowest MAE and RMSE among these six monthly comparisons.
Its correlation also increased compared with April and May. Monthly
performance varies, so the results should not be treated as evidence
that one month or dataset is universally representative.

## Limitations and interpretation

1. CAMS represents a regional model grid cell, not the exact AURN station
   location. Spatial representativeness contributes to differences.
2. AURN missing measurements were excluded rather than filled with zero
   or interpolated values.
3. The one-hour shift comparison is a sensitivity test, not proof of the
   product's physical averaging interval.
4. June contains no matched AURN observations above 60 µg/m3, so model
   performance at those concentrations cannot be assessed for this month.
5. Large individual differences were retained for transparent reporting
   and should be investigated rather than automatically discarded.
6. These are validation results for one station and one month, not a
   complete assessment of CAMS performance across London.

## Output files

Validation:

- `data/processed/cams_aurn_no2_validation_jun2023.csv`

Alignment diagnostics:

- `data/processed/cams_aurn_alignment_diagnostic_jun2023.csv`
- `data/processed/cams_aurn_alignment_jun2023_shift_-1h.csv`
- `data/processed/cams_aurn_alignment_jun2023_shift_+0h.csv`
- `data/processed/cams_aurn_alignment_jun2023_shift_+1h.csv`
- `data/processed/cams_aurn_alignment_jun2023_same_timestamp.csv`
- `data/processed/cams_aurn_alignment_jun2023_hourly.csv`
- `data/processed/cams_aurn_alignment_jun2023_concentration_bands.csv`
- `data/processed/cams_aurn_alignment_jun2023_daily.csv`

Scripts:

- `validate_cams_aurn_jun2023.py`
- `diagnose_cams_aurn_alignment_jun2023.py`

The original June validation CSV was not overwritten by the alignment
diagnostic.
