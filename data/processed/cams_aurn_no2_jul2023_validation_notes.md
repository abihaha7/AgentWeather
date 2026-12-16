# CAMS–AURN NO2 Validation — July 2023

## 1. Purpose

This validation compares hourly nitrogen dioxide (NO2) concentrations from the Copernicus Atmosphere Monitoring Service (CAMS) European air quality reanalysis against ratified observations from the London Bloomsbury AURN monitoring station (CLL2).

The purpose is to assess how well the CAMS grid-cell data represents the station observations, check timestamp alignment, and document data-quality limitations before using the data in AgentWeather.

## 2. Data sources

### CAMS

- Dataset: CAMS European air quality reanalyses
- Variable: nitrogen dioxide (NO2)
- Model: ensemble
- Level: 0
- Data type: validated reanalysis
- Month: July 2023
- Archive: `data/raw/cams_test/cams_no2_2023_07_ranged.nc`
- Grid cell: latitude index 215 (approximately 51.55°N), longitude index 248 (approximately 0.15°W)
- Units: µg/m³
- Timestamps: UTC

### AURN

- Station: London Bloomsbury
- Site code: CLL2
- Site identifier: UKA00211
- Coordinates: 51.522290, -0.125889
- Site type: Urban Background
- Source file: `data/raw/uk_air_historical/CLL2_2023_hourly_site.csv`
- Pollutant: NO2
- Units: µg/m³

Only ratified (`R`), nonmissing and nonnegative AURN NO2 observations were used in the comparison.

AURN timestamps are supplied as GMT hour-ending values. The 24:00 notation is handled as the following day's 00:00, after which one hour is subtracted to obtain the start-of-hour timestamp. The resulting timestamps are represented in UTC.

## 3. Data availability and matching

- CAMS hourly records: 744
- CAMS period: 1 July 2023 00:00 UTC to 31 July 2023 23:00 UTC
- Raw AURN records: 8,760
- Ratified usable AURN records across the year: 8,678
- Successfully parsed AURN timestamps: 8,760
- Unparsed AURN timestamps: 0
- Matched July observations: 741
- Unmatched CAMS observations: 3
- Match coverage: 99.60%

All three unmatched CAMS timestamps had corresponding raw AURN rows, but those rows had missing NO2 values and missing status values:

| Timestamp (UTC) | CAMS NO2 (µg/m³) | AURN status | AURN NO2 |
|---|---:|---|---|
| 2023-07-18 07:00 | 29.3587 | Missing | Missing |
| 2023-07-18 08:00 | 24.4475 | Missing | Missing |
| 2023-07-26 16:00 | 11.6942 | Missing | Missing |

There were no unmatched CAMS timestamps without a corresponding raw AURN record.

These missing station observations were excluded from the comparison. They were not replaced with zero or interpolated values.

## 4. Overall validation results

The comparison used the 741 matched hourly observations.

| Metric | Result |
|---|---:|
| Matched observations | 741 |
| Match coverage | 99.60% |
| Correlation | 0.6073 |
| MAE | 4.7209 µg/m³ |
| RMSE | 7.2761 µg/m³ |
| Mean bias (CAMS − AURN) | −1.4251 µg/m³ |

The negative mean bias indicates that CAMS underestimated AURN NO2 on average during July.

July produced the lowest MAE and RMSE among the January–July monthly comparisons completed so far. This does not mean that CAMS represents every concentration range equally well.

## 5. Timestamp alignment diagnostic

Three timestamp conventions were compared using the same 741 matched observations.

| CAMS timestamp adjustment | Matched records | Correlation | MAE (µg/m³) | RMSE (µg/m³) | Bias (µg/m³) |
|---|---:|---:|---:|---:|---:|
| One hour earlier (-1h) | 741 | 0.5859 | 4.7409 | 7.4388 | -1.4191 |
| Unchanged (0h) | 741 | 0.6073 | 4.7209 | 7.2761 | -1.4251 |
| One hour later (+1h) | 741 | 0.5965 | 4.9425 | 7.3581 | -1.4271 |

The unchanged timestamps performed best across correlation, MAE and RMSE for July.

The unchanged timestamp convention is retained as the working convention for consistency across the monthly validation. This statistical comparison does not prove the physical averaging interval represented by each CAMS timestamp. The CAMS metadata identifies the values as time means, but the available metadata does not conclusively establish the exact interval boundary.

## 6. Error patterns by hour

The hourly comparison shows a time-of-day pattern:

- CAMS generally overestimated AURN during the early hours, particularly 00:00–03:00.
- Underestimation became more consistent through much of the daytime.
- The strongest average underestimation occurred around 15:00, with a bias of approximately -5.32 µg/m³.
- Bias became slightly positive again during 21:00–23:00.

The highest hourly MAE was at 15:00:

- 31 matched observations
- MAE: 5.8410 µg/m³
- Bias: -5.3175 µg/m³

The lowest hourly MAE was at 07:00:

- 30 matched observations
- MAE: 3.4832 µg/m³
- Bias: -0.2262 µg/m³

These patterns are descriptive and should be checked across additional months before drawing conclusions about systematic model behaviour.

## 7. Error by concentration band

Concentration bands are based on the matched AURN observations.

| AURN NO2 band (µg/m³) | Observations | MAE (µg/m³) | RMSE (µg/m³) | Bias (µg/m³) |
|---|---:|---:|---:|---:|
| 0–10 | 324 | 2.7618 | 3.8349 | +1.5742 |
| 10–20 | 286 | 4.0520 | 5.2286 | -0.9814 |
| 20–40 | 116 | 8.8269 | 10.7097 | -7.4555 |
| 40–60 | 12 | 25.1416 | 26.1174 | -25.1416 |
| 60–100 | 3 | 39.6220 | 41.4530 | -39.6220 |

The errors increase considerably at higher observed concentrations. CAMS underestimated all observations in the 40–60 and 60–100 bands in this sample.

The highest concentration bands have very small sample sizes (12 and 3 observations). Their error statistics should therefore be treated cautiously and not interpreted as stable estimates of performance at high concentrations.

## 8. Largest individual differences

The largest absolute difference occurred on 8 July at 03:00 UTC:

- CAMS: 17.2666 µg/m³
- AURN: 70.9028 µg/m³
- Error (CAMS − AURN): -53.6362 µg/m³

Several of the largest differences occurred during 7–8 July, when AURN concentrations were substantially higher than CAMS.

These observations have been retained. They should not be removed as outliers without an independent data-quality or event-based investigation.

## 9. Worst-performing days

The days with the highest daily MAE were:

| Date | Observations | MAE (µg/m³) | RMSE (µg/m³) | Bias (µg/m³) |
|---|---:|---:|---:|---:|
| 8 July | 24 | 17.0310 | 21.9290 | -16.1739 |
| 7 July | 24 | 12.9447 | 15.4744 | -11.6484 |
| 14 July | 24 | 9.3132 | 12.1719 | -3.5226 |
| 24 July | 24 | 7.8425 | 8.3702 | -3.4988 |
| 19 July | 24 | 7.5536 | 9.0924 | -3.0283 |

The largest daily errors were concentrated on 7 and 8 July, consistent with the individual-hour comparison.

## 10. Comparison with previous months

| Month | Matched records | Coverage | Correlation | MAE (µg/m³) | RMSE (µg/m³) | Bias (µg/m³) |
|---|---:|---:|---:|---:|---:|---:|
| January | 736 | 98.92% | 0.8263 | 8.9414 | 12.5442 | -3.9087 |
| February | 644 | 95.83% | 0.7033 | 12.1681 | 15.3719 | -2.9433 |
| March | 742 | 99.73% | 0.6328 | 9.0361 | 12.6205 | -1.9043 |
| April | 718 | 99.72% | 0.4970 | 11.1410 | 14.5181 | -2.5358 |
| May | 741 | 99.60% | 0.4115 | 8.5474 | 10.6660 | -4.1330 |
| June | 719 | 99.86% | 0.6214 | 6.5676 | 8.2942 | -2.2548 |
| July | 741 | 99.60% | 0.6073 | 4.7209 | 7.2761 | -1.4251 |

July has the lowest MAE and RMSE in the seven months validated so far. Correlation is lower than in January, February and March, so the lower absolute error should not be interpreted as stronger agreement in every respect.

## 11. Interpretation and limitations

1. CAMS represents a grid-cell average, while AURN measures NO2 at a specific monitoring station. Spatial representativeness can contribute to differences.
2. The selected CAMS grid cell is close to, but not exactly at, the Bloomsbury station.
3. Three July AURN observations were unavailable and excluded from matching.
4. Timestamp-shift statistics are useful diagnostics, but they do not establish the physical averaging interval of CAMS data.
5. High-concentration errors were large, but the highest concentration bands contain few observations.
6. The July 7–8 differences have been retained rather than discarded without evidence.
7. This is a monthly comparison of reanalysis data against one urban-background station, not a validation of every London location.

## 12. Output files

### Validation

- `data/processed/cams_aurn_no2_validation_jul2023.csv`

### Timestamp alignment

- `data/processed/cams_aurn_alignment_diagnostic_jul2023.csv`
- `data/processed/cams_aurn_alignment_jul2023_shift_-1h.csv`
- `data/processed/cams_aurn_alignment_jul2023_shift_+0h.csv`
- `data/processed/cams_aurn_alignment_jul2023_shift_+1h.csv`

### Additional diagnostic outputs

- `data/processed/cams_aurn_alignment_jul2023_same_timestamp.csv`
- `data/processed/cams_aurn_alignment_jul2023_hourly.csv`
- `data/processed/cams_aurn_alignment_jul2023_concentration_bands.csv`
- `data/processed/cams_aurn_alignment_jul2023_daily.csv`

### Scripts

- `validate_cams_aurn_jul2023.py`
- `diagnose_cams_aurn_alignment_jul2023.py`

## 13. Conclusion

The July 2023 CAMS NO2 archive achieved 99.60% matching coverage against ratified London Bloomsbury AURN observations. The overall MAE was 4.7209 µg/m³ and RMSE was 7.2761 µg/m³, the lowest values among the January–July monthly comparisons completed so far.

The unchanged timestamp convention performed best in the July alignment comparison and remains the working convention for consistency. CAMS showed substantial underestimation during several high-concentration periods, particularly on 7–8 July. These differences have been retained and documented rather than removed without evidence.

July validation and timestamp diagnostics are complete. The August archive will be handled separately.
