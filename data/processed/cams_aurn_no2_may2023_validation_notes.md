# CAMS–AURN NO2 Validation — May 2023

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
- Archive: `data/raw/cams_test/cams_no2_2023_05_ranged.nc`
- Grid cell: latitude index 215, longitude index 248
- Approximate coordinates: 51.55, -0.15
- Units: µg/m3
- Records: 744 hourly values
- Time range: 2023-05-01 00:00 UTC to 2023-05-31 23:00 UTC

The CAMS variable metadata reports `Time: mean`, but the archive does
not provide time bounds to independently establish the exact averaging
interval convention.

### AURN

- Station: London Bloomsbury
- Site code: CLL2
- File: `data/raw/uk_air_historical/CLL2_2023_hourly_site.csv`
- Raw records: 8,760
- Ratified usable NO2 records across the year: 8,678
- All AURN timestamps parsed successfully.

AURN timestamps are supplied as GMT hour-ending values. The conversion
to UTC subtracts one hour exactly once. Only ratified, nonmissing,
nonnegative NO2 observations are used.

## Validation method

CAMS and AURN were compared at matching hourly UTC timestamps.
No missing AURN measurements were filled with zero or interpolation.

The validation uses:
- Pearson correlation
- Mean absolute error (MAE)
- Root mean squared error (RMSE)
- Mean bias, calculated as CAMS minus AURN

Positive bias means CAMS overestimates AURN. Negative bias means
CAMS underestimates AURN.

## Main validation results

- CAMS records: 744
- Unmatched CAMS records: 3
- Matched records: 741
- Match coverage: 99.60%
- Correlation: 0.4115
- MAE: 8.5474 µg/m3
- RMSE: 10.6660 µg/m3
- Bias: -4.1330 µg/m3

The three unmatched timestamps were:

| Timestamp (UTC) | CAMS NO2 (µg/m3) | AURN observation |
|---|---:|---|
| 2023-05-03 13:00 | 9.7735 | Missing value and status |
| 2023-05-03 14:00 | 9.8574 | Missing value and status |
| 2023-05-31 15:00 | 7.9018 | Missing value and status |

All three timestamps had a corresponding raw AURN row. The observations
were excluded because the AURN measurements and status were missing.

## Timestamp alignment sensitivity

The diagnostic compared CAMS timestamps shifted by -1, 0, and +1 hour.

| CAMS shift | Matched | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| -1 hour | 741 | 0.4113 | 8.5381 | 10.6672 | -4.1465 |
| 0 hours | 741 | 0.4115 | 8.5474 | 10.6660 | -4.1330 |
| +1 hour | 741 | 0.3732 | 8.8102 | 10.9605 | -4.1184 |

All three shifts have the same number of matched observations.
The -1 hour shift gives a marginally lower MAE, while unchanged
timestamps give marginally better correlation and RMSE.

Unchanged timestamps remain the working convention for consistency
across the monthly validation. These statistical comparisons do not
establish the physical averaging interval.

## Error patterns

### By hour

The largest hourly MAE occurs at 15:00 UTC (11.7066 µg/m3),
followed by 11:00 UTC (11.3831 µg/m3).

CAMS generally underestimates AURN during the daytime. Bias is most
negative around 11:00–15:00 UTC, reaching -11.2201 µg/m3 at 15:00.

During the early hours (00:00–03:00 UTC) and late evening
(21:00–23:00 UTC), bias is positive, indicating periods of
overestimation.

### By concentration band

| AURN concentration band (µg/m3) | Records | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| 0–10 | 65 | 4.5384 | 6.5047 | +4.0086 |
| 10–20 | 297 | 6.8085 | 8.4478 | -0.7158 |
| 20–40 | 346 | 10.0521 | 11.7470 | -7.4690 |
| 40–60 | 33 | 16.3177 | 19.5458 | -15.9468 |

There were no matched observations in the 60+ µg/m3 band.

The largest errors occur in the 40–60 µg/m3 band, where CAMS
underestimates AURN on average.

### Difficult days

The highest daily MAE values include:

| Date | Records | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| 22 May | 24 | 15.2203 | 17.1458 | -15.2203 |
| 24 May | 24 | 13.0230 | 14.3693 | -3.5260 |
| 1 May | 24 | 12.6341 | 14.5948 | -6.9535 |
| 16 May | 24 | 12.5731 | 14.1471 | -11.9638 |
| 13 May | 24 | 12.0348 | 14.3711 | -11.8279 |

The largest individual absolute differences include:

- 22 May 08:00 UTC: CAMS 14.4522, AURN 47.2624,
  error -32.8102 µg/m3.
- 11 May 11:00 UTC: CAMS 18.5391, AURN 49.8786,
  error -31.3396 µg/m3.
- 17 May 18:00 UTC: CAMS 20.8262, AURN 51.3414,
  error -30.5152 µg/m3.
- 4 May 15:00 UTC: CAMS 20.2852, AURN 50.6588,
  error -30.3736 µg/m3.

These observations are retained. They should not be removed as outliers
without further investigation.

## Comparison with previous months

| Month | Matched hours | Coverage | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|---:|
| January | 736 | 98.92% | 0.8263 | 8.9414 | 12.5442 | -3.9087 |
| February | 644 | 95.83% | 0.7033 | 12.1681 | 15.3719 | -2.9433 |
| March | 742 | 99.73% | 0.6328 | 9.0361 | 12.6205 | -1.9043 |
| April | 718 | 99.72% | 0.4970 | 11.1410 | 14.5181 | -2.5358 |
| May | 741 | 99.60% | 0.4115 | 8.5474 | 10.6660 | -4.1330 |

May has the lowest MAE and RMSE among these five months, but also
the lowest correlation. Lower absolute error does not necessarily
mean that the hourly concentration pattern is better represented.

## Limitations and interpretation

- CAMS is a regional model grid-cell estimate, not a direct measurement
  at the AURN station.
- The comparison uses one London station and one month.
- The archive metadata identifies the variable as a time mean, but
  does not supply time bounds to prove its exact interval convention.
- Timestamp shifts are sensitivity tests, not proof of physical alignment.
- Missing AURN observations were excluded rather than imputed.
- Large differences may reflect spatial representativeness, timing,
  local emissions, or model error. The comparison alone cannot isolate
  the cause.

## Output files

Main validation:

- `data/processed/cams_aurn_no2_validation_may2023.csv`

Alignment diagnostic:

- `data/processed/cams_aurn_alignment_diagnostic_may2023.csv`
- `data/processed/cams_aurn_alignment_may2023_shift_-1h.csv`
- `data/processed/cams_aurn_alignment_may2023_shift_+0h.csv`
- `data/processed/cams_aurn_alignment_may2023_shift_+1h.csv`
- `data/processed/cams_aurn_alignment_may2023_same_timestamp.csv`
- `data/processed/cams_aurn_alignment_may2023_hourly.csv`
- `data/processed/cams_aurn_alignment_may2023_concentration_bands.csv`
- `data/processed/cams_aurn_alignment_may2023_daily.csv`

The original May validation CSV was not overwritten.
