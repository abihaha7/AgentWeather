# CAMS–AURN NO2 Validation — March 2023

## Purpose

This validation compares hourly CAMS European air-quality reanalysis NO2
against ratified measurements from the London Bloomsbury AURN station (CLL2).

The comparison is intended to assess how well the CAMS grid-cell values
represent the station observations. CAMS is a gridded regional product,
whereas AURN is a measurement at a specific location, so differences are
expected and should not automatically be interpreted as data errors.

## Data sources

### CAMS

- Dataset: CAMS European air-quality reanalyses
- Variable: nitrogen dioxide (NO2)
- Model: ensemble
- Level: 0
- Product type: validated reanalysis
- Month: March 2023
- Archive: `data/raw/cams_test/cams_no2_2023_03_ranged.nc`
- Selected grid cell: latitude index 215, longitude index 248
- Approximate grid-cell coordinates: 51.55, -0.15
- Units: µg/m3
- Records: 744 hourly values
- Time range: 2023-03-01 00:00 UTC to 2023-03-31 23:00 UTC

The CAMS timestamps are in UTC. The variable metadata reports
`Time: mean`, but the archive does not provide a time-bounds variable
that independently establishes the exact averaging interval convention.

### AURN

- Station: London Bloomsbury
- Site code: CLL2
- UK-AIR site identifier: UKA00211
- Coordinates: 51.522290, -0.125889
- Site type: Urban Background
- Source file: `data/raw/uk_air_historical/CLL2_2023_hourly_site.csv`

The AURN file contains the full year rather than March alone.
Its timestamps are reported as GMT hour-ending values. The 24:00
notation is handled by moving it to 00:00 on the following day,
then subtracting one hour to obtain the corresponding hourly timestamp.
The resulting timestamps are localized to UTC.

Only ratified (`R`) records with nonmissing, nonnegative NO2 values
are used in the comparison. The original raw records are retained
for diagnosing missing observations.

## Validation method

CAMS and AURN records are matched using their hourly UTC timestamps.
No interpolation or zero-filling is applied to missing AURN measurements.

The following metrics are calculated:

- Pearson correlation
- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Mean bias, calculated as CAMS minus AURN

A positive bias means CAMS is higher than AURN on average.
A negative bias means CAMS is lower than AURN on average.

## March validation results

- CAMS records: 744
- Ratified usable AURN records in the year: 8,678
- Matched records: 742
- Match coverage: 99.73%
- Unmatched CAMS records: 2
- Correlation: 0.6328
- MAE: 9.0361 µg/m3
- RMSE: 12.6205 µg/m3
- Mean bias (CAMS - AURN): -1.9043 µg/m3

Both unmatched CAMS timestamps have corresponding raw AURN rows,
but the AURN NO2 values and status fields are missing:

- 2023-03-22 14:00 UTC
- 2023-03-22 15:00 UTC

There were no unmatched CAMS timestamps without a corresponding
raw AURN timestamp. The two records were excluded from metric
calculations rather than filled.

## Timestamp alignment sensitivity

The diagnostic compared the original CAMS timestamps with versions
shifted by one hour earlier and one hour later.

All three comparisons contained 742 matched records.

| CAMS shift | Correlation | MAE (µg/m3) | RMSE (µg/m3) | Bias (µg/m3) |
|---|---:|---:|---:|---:|
| -1 hour | 0.6444 | 8.9346 | 12.4267 | -1.8920 |
| Unchanged | 0.6328 | 9.0361 | 12.6205 | -1.9043 |
| +1 hour | 0.5729 | 9.8648 | 13.5771 | -1.9207 |

The one-hour-earlier comparison gives slightly better metrics.
However, a better statistical match does not prove that the shifted
timestamps represent the correct physical averaging interval.

The unchanged timestamps remain the working convention for the
current validation series. The shift result is retained as a
sensitivity finding, not used to silently alter the source data.

## Error patterns

### By hour

The largest hourly MAE occurs at 14:00 UTC, approximately
12.06 µg/m3. Errors are generally more negative during the
daytime, especially from 11:00 to 17:00 UTC, indicating
underestimation by CAMS during those hours.

Several evening hours from 19:00 to 23:00 UTC show positive
bias, indicating overestimation.

### By concentration band

| AURN concentration band (µg/m3) | Records | MAE (µg/m3) | RMSE (µg/m3) | Bias (µg/m3) |
|---|---:|---:|---:|---:|
| 0-10 | 76 | 1.8587 | 2.7310 | 0.9046 |
| 10-20 | 220 | 4.1548 | 6.1964 | 2.3450 |
| 20-40 | 330 | 11.1887 | 13.9043 | -2.2671 |
| 40-60 | 99 | 17.6331 | 20.1268 | -11.8460 |
| 60-100 | 17 | 12.4418 | 17.6016 | -4.5134 |

The 40-60 µg/m3 band has the largest MAE and a substantial
negative bias.

### By day

The largest daily errors occur on:

- March 14: MAE 20.6447 µg/m3, RMSE 22.5806 µg/m3
- March 19: MAE 19.6028 µg/m3, RMSE 21.5955 µg/m3
- March 7: MAE 14.9788 µg/m3, RMSE 18.2097 µg/m3
- March 8: MAE 14.6104 µg/m3, RMSE 17.3830 µg/m3
- March 27: MAE 14.4747 µg/m3, RMSE 22.7214 µg/m3

March 27 contains several consecutive evening hours with large
positive differences. Other large individual differences occur
on March 14, 15, and 19.

These observations are retained for further investigation.
They are not removed as outliers without an independently
supported reason.

## Comparison with previous validated months

| Month | Coverage | Correlation | MAE (µg/m3) | RMSE (µg/m3) | Bias (µg/m3) |
|---|---:|---:|---:|---:|---:|
| January 2023 | 98.92% | 0.8263 | 8.9414 | 12.5442 | -3.9087 |
| February 2023 | 95.83% | 0.7033 | 12.1681 | 15.3719 | -2.9433 |
| March 2023 | 99.73% | 0.6328 | 9.0361 | 12.6205 | -1.9043 |

March has the highest coverage of these three months and a lower
MAE than February. Its correlation is lower than both January
and February. This shows that coverage and average error alone
do not describe all aspects of agreement.

## Limitations and interpretation

- CAMS represents a grid cell, not the exact AURN station location.
- Spatial differences between the grid cell and station may contribute
  to the observed errors.
- The `Time: mean` metadata does not by itself settle the precise
  hourly interval boundary convention.
- The timestamp-shift comparison is a sensitivity check, not proof
  of the physical timestamp convention.
- Missing AURN values are excluded, not replaced with zero or
  interpolated values.
- Large differences are retained for investigation rather than
  removed solely because they are large.
- This is a single-station, single-month comparison and should not
  be treated as a universal CAMS accuracy estimate.

## Output files

Main validation:

- `data/processed/cams_aurn_no2_validation_mar2023.csv`

Alignment diagnostic:

- `data/processed/cams_aurn_alignment_diagnostic_mar2023.csv`
- `data/processed/cams_aurn_alignment_mar2023_shift_-1h.csv`
- `data/processed/cams_aurn_alignment_mar2023_shift_+0h.csv`
- `data/processed/cams_aurn_alignment_mar2023_shift_+1h.csv`

The diagnostic also produces the same-timestamp, hourly error,
concentration-band, and daily summaries in the processed-data folder.

The original March validation CSV was not overwritten by the
alignment diagnostic.
