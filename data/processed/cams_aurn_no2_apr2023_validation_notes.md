# CAMS–AURN NO2 Validation — April 2023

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
- Archive: `data/raw/cams_test/cams_no2_2023_04_ranged.nc`
- Grid cell: latitude index 215, longitude index 248
- Approximate coordinates: 51.55, -0.15
- Units: µg/m3
- Records: 720 hourly values
- Time range: 2023-04-01 00:00 UTC to 2023-04-30 23:00 UTC

The CAMS variable metadata reports `Time: mean`, but the archive does
not provide time bounds to independently establish the exact averaging
interval convention.

### AURN

- Station: London Bloomsbury
- Site code: CLL2
- Site identifier: UKA00211
- Coordinates: 51.522290, -0.125889
- Site type: Urban Background
- Source: `data/raw/uk_air_historical/CLL2_2023_hourly_site.csv`

AURN timestamps are GMT hour-ending values. The 24:00 notation is
converted to midnight on the following day, then shifted back one hour.
The resulting timestamps are localized to UTC.

Only ratified (`R`) records with nonmissing, nonnegative NO2 values
are used. Raw records are retained to investigate missing observations.

## Validation method

CAMS and AURN records are matched using hourly UTC timestamps.
Missing AURN values are not replaced with zero or interpolated.

Metrics:
- Pearson correlation
- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Mean bias (CAMS minus AURN)

Positive bias means CAMS is higher than AURN. Negative bias means
CAMS is lower than AURN.

## April validation results

- CAMS records: 720
- Ratified usable AURN records in the year: 8,678
- Matched records: 718
- Coverage: 99.72%
- Unmatched CAMS records: 2
- Correlation: 0.4970
- MAE: 11.1410 µg/m3
- RMSE: 14.5181 µg/m3
- Bias: -2.5358 µg/m3

The two unmatched records are:

- 2023-04-19 14:00 UTC
- 2023-04-19 15:00 UTC

Both timestamps have corresponding raw AURN rows, but their NO2
values and status fields are missing. No unmatched CAMS timestamp
was caused by an absent AURN row.

## Timestamp alignment sensitivity

The diagnostic compared CAMS timestamps shifted by -1, 0, and +1 hour.
Each comparison contained 718 matched records.

| CAMS shift | Correlation | MAE (µg/m3) | RMSE (µg/m3) | Bias (µg/m3) |
|---|---:|---:|---:|---:|
| -1 hour | 0.4878 | 11.2379 | 14.6457 | -2.5651 |
| Unchanged | 0.4970 | 11.1410 | 14.5181 | -2.5358 |
| +1 hour | 0.4500 | 11.6067 | 15.1333 | -2.5097 |

Unchanged timestamps give the best agreement for April.
This supports retaining them as the working convention.

However, better statistical agreement does not establish the physical
averaging interval. The shift comparison is a sensitivity check,
not proof of the correct timestamp convention.

## Error patterns

### By hour

The largest hourly MAE occurs at 22:00 UTC, approximately
14.37 µg/m3.

CAMS tends to underestimate AURN during the daytime, particularly
from 10:00 to 17:00 UTC. Positive bias appears during the late
evening, especially from 20:00 to 23:00 UTC.

### By concentration band

| AURN band (µg/m3) | Records | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| 0-10 | 28 | 1.940 | 2.426 | 0.178 |
| 10-20 | 205 | 6.299 | 9.540 | 2.101 |
| 20-40 | 380 | 12.541 | 14.851 | -2.839 |
| 40-60 | 94 | 17.297 | 20.652 | -9.738 |
| 60-100 | 11 | 23.834 | 27.977 | -23.834 |

The highest concentration band has the largest MAE and a strong
negative bias, but it contains only 11 observations.

### By day

The largest daily errors include:

- April 6: MAE 19.412, RMSE 24.802 µg/m3
- April 16: MAE 18.571, RMSE 22.954 µg/m3
- April 15: MAE 16.455, RMSE 19.036 µg/m3
- April 5: MAE 16.244, RMSE 18.782 µg/m3
- April 25: MAE 14.575, RMSE 16.539 µg/m3

April 6 has a negative daily bias of -16.018 µg/m3.
April 16 has a positive daily bias of +16.990 µg/m3.

Large individual differences are retained for investigation.
They are not automatically removed as outliers.

## Comparison with previous months

| Month | Coverage | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| January | 98.92% | 0.8263 | 8.9414 | 12.5442 | -3.9087 |
| February | 95.83% | 0.7033 | 12.1681 | 15.3719 | -2.9433 |
| March | 99.73% | 0.6328 | 9.0361 | 12.6205 | -1.9043 |
| April | 99.72% | 0.4970 | 11.1410 | 14.5181 | -2.5358 |

April has high matching coverage, but the lowest correlation among
the four validated months. This reinforces that high data coverage
does not necessarily mean strong agreement between CAMS and AURN.

## Limitations

- CAMS represents a grid cell, not the exact AURN station location.
- The metadata does not independently establish the hourly interval
  boundary convention.
- Timestamp-shift tests do not prove the physical time convention.
- Missing AURN measurements are excluded, not imputed.
- Large differences are retained for investigation.
- This is a single-station, single-month comparison, not a universal
  estimate of CAMS accuracy.

## Output files

Main validation:

- `data/processed/cams_aurn_no2_validation_apr2023.csv`

Alignment diagnostic:

- `data/processed/cams_aurn_alignment_diagnostic_apr2023.csv`
- `data/processed/cams_aurn_alignment_apr2023_shift_-1h.csv`
- `data/processed/cams_aurn_alignment_apr2023_shift_+0h.csv`
- `data/processed/cams_aurn_alignment_apr2023_shift_+1h.csv`

The diagnostic also produces same-timestamp, hourly error,
concentration-band, and daily summaries.

The original April validation CSV was not overwritten.
