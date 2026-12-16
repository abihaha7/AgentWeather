# CAMS–AURN NO2 Validation — August 2023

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
- Month: August 2023
- Archive: `data/raw/cams_test/cams_no2_2023_08_ranged.nc`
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
- CAMS period: 1 August 2023 00:00 UTC to 31 August 2023 23:00 UTC
- Raw AURN records: 8,760
- Ratified usable AURN records across the year: 8,678
- Successfully parsed AURN timestamps: 8,760
- Unparsed AURN timestamps: 0
- Matched August observations: 715
- Unmatched CAMS observations: 29
- Match coverage: 96.10%

All 29 unmatched CAMS timestamps had corresponding raw AURN rows, but those rows had missing NO2 values and missing status values.

The missing observations occurred in three groups:

| Period (UTC) | Missing hours |
|---|---:|
| 2 August, 09:00–23:00 | 15 |
| 3 August, 00:00–11:00 | 12 |
| 23 August, 09:00–10:00 | 2 |
| Total | 29 |

There were no unmatched CAMS timestamps without a corresponding raw AURN record.

These missing station observations were excluded from the comparison. They were not replaced with zero or interpolated values.

## 4. Overall validation results

The comparison used the 715 matched hourly observations.

| Metric | Result |
|---|---:|
| Matched observations | 715 |
| Match coverage | 96.10% |
| Correlation | 0.5291 |
| MAE | 6.3443 µg/m³ |
| RMSE | 8.6618 µg/m³ |
| Mean bias (CAMS − AURN) | +0.8332 µg/m³ |

The positive mean bias indicates that CAMS overestimated AURN NO2 slightly on average during August.

## 5. Timestamp alignment diagnostic

Three timestamp conventions were compared using the same 715 matched observations.

| CAMS timestamp adjustment | Matched records | Correlation | MAE (µg/m³) | RMSE (µg/m³) | Bias (µg/m³) |
|---|---:|---:|---:|---:|---:|
| One hour earlier (-1h) | 715 | 0.5105 | 6.4239 | 8.8240 | +0.8559 |
| Unchanged (0h) | 715 | 0.5291 | 6.3443 | 8.6618 | +0.8332 |
| One hour later (+1h) | 715 | 0.5008 | 6.5981 | 8.9022 | +0.8057 |

The unchanged timestamps performed best across correlation, MAE and RMSE for August.

The unchanged timestamp convention is retained as the working convention for consistency across the monthly validation. This statistical comparison does not prove the physical averaging interval represented by each CAMS timestamp. The CAMS metadata identifies the values as time means, but the available metadata does not conclusively establish the exact interval boundary.

## 6. Error patterns by hour

The hourly comparison shows a noticeable change in bias through the day:

- CAMS generally overestimated AURN during the early hours, particularly 00:00–07:00.
- Underestimation became more consistent during much of the daytime, especially 12:00–18:00.
- The bias became positive again from around 19:00.
- The largest hourly MAE occurred at 21:00, approximately 10.37 µg/m³.
- The 20:00 hour also had a high MAE of approximately 8.98 µg/m³.
- The lowest hourly MAE occurred at 04:00, approximately 4.47 µg/m³.

The hourly sample counts vary because of the missing AURN observations. In particular, 09:00 and 10:00 have 28 observations, while 11:00 has 29.

These patterns are descriptive and should be checked across additional months before drawing conclusions about systematic model behaviour.

## 7. Error by concentration band

Concentration bands are based on the matched AURN observations.

| AURN NO2 band (µg/m³) | Observations | MAE (µg/m³) | RMSE (µg/m³) | Bias (µg/m³) |
|---|---:|---:|---:|---:|
| 0–10 | 169 | 4.1504 | 5.7947 | +3.1925 |
| 10–20 | 362 | 6.2600 | 8.7245 | +1.9850 |
| 20–40 | 176 | 8.5535 | 10.5698 | -3.5528 |
| 40–60 | 8 | 7.9002 | 9.6954 | -4.6315 |
| 60–100 | 0 | Not available | Not available | Not available |

CAMS tended to overestimate in the lower concentration bands and underestimate in the 20–60 µg/m³ bands.

Only eight observations were in the 40–60 band, and none were in the 60–100 band. Performance at higher concentrations therefore cannot be assessed reliably from this month's sample.

## 8. Largest individual differences

The largest absolute difference occurred on 23 August at 21:00 UTC:

- CAMS: 61.1245 µg/m³
- AURN: 17.6906 µg/m³
- Error (CAMS − AURN): +43.4340 µg/m³

Other large positive differences occurred during the evening of 23 August and early hours of 24 August.

The largest negative difference among the listed worst hours occurred on 3 August at 12:00 UTC:

- CAMS: 6.0658 µg/m³
- AURN: 26.7366 µg/m³
- Error: -20.6708 µg/m³

These observations have been retained. They should not be removed as outliers without an independent data-quality or event-based investigation.

## 9. Worst-performing days

The days with the highest daily MAE were:

| Date | Observations | MAE (µg/m³) | RMSE (µg/m³) | Bias (µg/m³) |
|---|---:|---:|---:|---:|
| 23 August | 22 | 13.8633 | 19.4567 | +11.4324 |
| 31 August | 24 | 10.4236 | 12.4764 | +9.7445 |
| 3 August | 12 | 10.4205 | 12.3568 | -8.1167 |
| 5 August | 24 | 9.6950 | 11.3659 | -0.6295 |
| 24 August | 24 | 9.4684 | 12.9889 | +4.1503 |
| 18 August | 24 | 9.4396 | 11.0265 | -9.1885 |

23 August was the worst day by MAE and RMSE. It had only 22 matched observations because of the two missing AURN hours that morning.

3 August had only 12 matched observations because of the longer missing-data period. Its daily statistics should not be compared directly with full 24-hour days without considering that reduced coverage.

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
| August | 715 | 96.10% | 0.5291 | 6.3443 | 8.6618 | +0.8332 |

August has higher MAE and RMSE than June and July, but lower errors than January through May. Its mean bias is positive, unlike the negative biases recorded in the previous seven months.

## 11. Interpretation and limitations

1. CAMS represents a grid-cell average, while AURN measures NO2 at a specific monitoring station. Spatial representativeness can contribute to differences.
2. The selected CAMS grid cell is close to, but not exactly at, the Bloomsbury station.
3. Twenty-nine August AURN observations were unavailable and excluded from matching. Most were concentrated in a continuous 27-hour gap spanning 2–3 August.
4. Timestamp-shift statistics are useful diagnostics, but they do not establish the physical averaging interval of CAMS data.
5. The highest concentration band had no observations, so August provides no evidence about performance above 60 µg/m³.
6. The 40–60 band contains only eight observations.
7. The large positive differences on 23–24 August have been retained rather than discarded without evidence.
8. Daily statistics for 3 and 23 August are based on incomplete days.
9. This is a monthly comparison of reanalysis data against one urban-background station, not a validation of every London location.

## 12. Output files

### Validation

- `data/processed/cams_aurn_no2_validation_aug2023.csv`

### Timestamp alignment

- `data/processed/cams_aurn_alignment_diagnostic_aug2023.csv`
- `data/processed/cams_aurn_alignment_aug2023_shift_-1h.csv`
- `data/processed/cams_aurn_alignment_aug2023_shift_+0h.csv`
- `data/processed/cams_aurn_alignment_aug2023_shift_+1h.csv`

### Additional diagnostic outputs

- `data/processed/cams_aurn_alignment_aug2023_same_timestamp.csv`
- `data/processed/cams_aurn_alignment_aug2023_hourly.csv`
- `data/processed/cams_aurn_alignment_aug2023_concentration_bands.csv`
- `data/processed/cams_aurn_alignment_aug2023_daily.csv`

### Scripts

- `validate_cams_aurn_aug2023.py`
- `diagnose_cams_aurn_alignment_aug2023.py`

## 13. Conclusion

The August 2023 CAMS NO2 archive achieved 96.10% matching coverage against ratified London Bloomsbury AURN observations. The overall MAE was 6.3443 µg/m³ and RMSE was 8.6618 µg/m³. CAMS overestimated AURN slightly on average, with a mean bias of +0.8332 µg/m³.

The unchanged timestamp convention performed best in the August alignment comparison and remains the working convention for consistency. A 29-hour AURN data gap spanning 2–3 August and two further missing hours on 23 August reduced the number of matched observations. Large positive differences occurred on 23–24 August and have been retained and documented rather than removed without evidence.

August validation and timestamp diagnostics are complete. The September archive will be handled separately.
