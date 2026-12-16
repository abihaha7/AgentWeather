# CAMS–AURN NO2 Validation Notes — September 2023

## 1. Purpose

Validate September 2023 hourly CAMS European air-quality reanalysis
NO2 concentrations against ratified hourly observations from the
London Bloomsbury AURN station (CLL2).

This is a source-data validation exercise. CAMS provides gridded
modelled/reanalysis concentrations, while AURN provides measurements
at a specific monitoring station. Differences can therefore reflect
both model error and spatial representativeness.

## 2. Data sources

### CAMS

- Dataset: cams-europe-air-quality-reanalyses
- Variable: nitrogen_dioxide
- Model: ensemble
- Level: 0
- Type: validated_reanalysis
- Year/month: September 2023
- Archive: data/raw/cams_test/cams_no2_2023_09_ranged.nc
- London grid cell: latitude index 215, longitude index 248
- Approximate grid-cell location: 51.55 N, -0.15 E
- Units: µg/m³
- Timezone: UTC

The archive contains 720 hourly records, covering 1 September
00:00 UTC through 30 September 23:00 UTC.

### AURN

- Station: London Bloomsbury (CLL2)
- Site code: UKA00211
- Coordinates: 51.522290, -0.125889
- Site type: Urban Background
- Source: data/raw/uk_air_historical/CLL2_2023_hourly_site.csv
- Raw annual records: 8,760
- Ratified records (status R): 8,678

## 3. Timestamp and filtering methodology

1. Parse AURN timestamps using the source's day-month-year and
   hour-ending convention.
2. Convert a reported 24:00 timestamp to 00:00 on the following day.
3. Subtract one hour from AURN hour-ending timestamps exactly once.
4. Localize/represent both datasets in UTC.
5. Retain ratified AURN records with nonmissing, nonnegative NO2.
6. Match CAMS and AURN on timestamps.
7. Do not replace missing observations with zero or interpolate them.

The unchanged CAMS timestamp is used as the working alignment
convention. The shift comparison is documented below.

## 4. September validation results

| Measure | Result |
|---|---:|
| CAMS records | 720 |
| Ratified AURN records in annual file | 8,678 |
| Matched September records | 717 |
| Match coverage | 99.58% |
| Correlation | 0.7621 |
| MAE | 7.5639 µg/m³ |
| RMSE | 10.1227 µg/m³ |
| Bias (CAMS - AURN) | +0.8591 µg/m³ |

The overall bias is slightly positive, indicating that CAMS was
higher than AURN on average across the matched observations.

## 5. Unmatched observations

Three CAMS timestamps did not have usable ratified AURN NO2 values:

| Timestamp (UTC) | CAMS NO2 (µg/m³) | AURN status | AURN NO2 |
|---|---:|---|---|
| 2023-09-21 14:00 | 10.6855 | Missing | Missing |
| 2023-09-21 15:00 | 10.6582 | Missing | Missing |
| 2023-09-24 01:00 | 14.3672 | Missing | Missing |

All three timestamps had corresponding raw AURN records. The
measurements/status were missing; there were no unmatched CAMS
timestamps without a corresponding raw AURN record.

No values were imputed for these hours.

## 6. Error patterns by hour

The hourly bias shows a clear time-of-day pattern:

- Hours 00–07: CAMS generally overestimated AURN.
- Hours 08–17: CAMS generally underestimated AURN.
- Hours 18–23: CAMS generally overestimated AURN again.

Largest hourly MAE values:

| Hour UTC | Observations | MAE | Bias |
|---:|---:|---:|---:|
| 22 | 30 | 10.429 | +7.632 |
| 01 | 29 | 10.147 | +7.339 |
| 00 | 30 | 9.598 | +7.151 |
| 20 | 30 | 9.548 | +6.923 |
| 09 | 30 | 9.192 | -6.823 |
| 21 | 30 | 8.733 | +6.047 |

This recurring hourly structure should be considered during later
EDA and feature engineering. It does not, by itself, establish a
cause for the differences.

## 7. Error by concentration band

Bands are based on AURN concentration.

| AURN band (µg/m³) | Observations | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| 0–10 | 85 | 3.3881 | 4.8983 | +2.1654 |
| 10–20 | 313 | 6.0456 | 8.3282 | +2.6368 |
| 20–40 | 249 | 9.6790 | 11.9968 | +0.2538 |
| 40–60 | 51 | 10.7452 | 12.8261 | -3.3656 |
| 60–100 | 19 | 14.9982 | 17.0044 | -14.9982 |

Errors increase at higher observed concentrations. In the 60–100
µg/m³ band, CAMS underestimates AURN on average.

## 8. Largest individual errors

| Timestamp UTC | CAMS | AURN | Error |
|---|---:|---:|---:|
| Sep 8 18:00 | 80.2519 | 35.9545 | +44.2974 |
| Sep 8 21:00 | 70.0502 | 31.0673 | +38.9830 |
| Sep 8 22:00 | 67.2509 | 28.3570 | +38.8940 |
| Sep 9 09:00 | 30.7136 | 67.3974 | -36.6837 |
| Sep 8 20:00 | 71.5695 | 39.5355 | +32.0341 |
| Sep 22 00:00 | 49.1793 | 17.6013 | +31.5780 |
| Sep 22 01:00 | 44.0764 | 12.6650 | +31.4114 |

These observations are retained. Large errors should be investigated
rather than automatically removed as outliers.

## 9. Worst-performing days

| Date | Observations | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| 2023-09-08 | 24 | 20.5183 | 23.3821 | +6.0633 |
| 2023-09-21 | 22 | 11.8374 | 13.9781 | +7.1152 |
| 2023-09-10 | 24 | 11.4779 | 12.4849 | -1.9904 |
| 2023-09-01 | 24 | 11.0856 | 12.6756 | +8.3501 |
| 2023-09-14 | 24 | 10.8513 | 13.3762 | +10.4142 |

September 8 was the most difficult day, with a daily MAE of
20.5183 µg/m³ and RMSE of 23.3821 µg/m³.

## 10. Timestamp alignment comparison

The diagnostic compared CAMS shifted by -1 hour, unchanged, and
+1 hour against AURN.

| CAMS shift | Matched | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| -1 hour | 717 | 0.7152 | 8.0498 | 11.0636 | +0.8559 |
| 0 hours | 717 | 0.7621 | 7.5639 | 10.1227 | +0.8591 |
| +1 hour | 717 | 0.7544 | 7.7797 | 10.2857 | +0.8534 |

Unchanged timestamps perform best across correlation, MAE and RMSE.

Decision: retain unchanged CAMS timestamps as the working convention
for consistency with the other validated months.

Important limitation: the best statistical match does not prove the
physical averaging interval or timestamp boundary represented by
CAMS. The CAMS metadata reports hourly time means, but the archive
does not provide time bounds that independently establish the
interval convention.

## 11. January–September comparison

The following table summarizes the monthly validation results using
the unchanged-timestamp convention.

| Month | Matched | Coverage | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|---:|
| January | 736 | 98.92% | 0.8263 | 8.9414 | 12.5442 | -3.9087 |
| February | 644 | 95.83% | 0.7033 | 12.1681 | 15.3719 | -2.9433 |
| March | 742 | 99.73% | 0.6328 | 9.0361 | 12.6205 | -1.9043 |
| April | 718 | 99.72% | 0.4970 | 11.1410 | 14.5181 | -2.5358 |
| May | 741 | 99.60% | 0.4115 | 8.5474 | 10.6660 | -4.1330 |
| June | 719 | 99.86% | 0.6214 | 6.5676 | 8.2942 | -2.2548 |
| July | 741 | 99.60% | 0.6073 | 4.7209 | 7.2761 | -1.4251 |
| August | 715 | 96.10% | 0.5291 | 6.3443 | 8.6618 | +0.8332 |
| September | 717 | 99.58% | 0.7621 | 7.5639 | 10.1227 | +0.8591 |

September has the second-highest correlation among the nine completed
months, behind January. Its coverage is 99.58%.

## 12. Output files

Validation:
- data/processed/cams_aurn_no2_validation_sep2023.csv

Alignment:
- data/processed/cams_aurn_alignment_diagnostic_sep2023.csv
- data/processed/cams_aurn_alignment_sep2023_shift_-1h.csv
- data/processed/cams_aurn_alignment_sep2023_shift_+0h.csv
- data/processed/cams_aurn_alignment_sep2023_shift_+1h.csv
- data/processed/cams_aurn_alignment_sep2023_same_timestamp.csv
- data/processed/cams_aurn_alignment_sep2023_hourly.csv
- data/processed/cams_aurn_alignment_sep2023_concentration_bands.csv
- data/processed/cams_aurn_alignment_sep2023_daily.csv

Scripts:
- validate_cams_aurn_sep2023.py
- diagnose_cams_aurn_alignment_sep2023.py

## 13. Limitations and interpretation

1. AURN is a point measurement; CAMS represents a grid cell.
   Spatial representativeness can contribute to differences.
2. The unchanged timestamp convention is supported by this month's
   statistical comparison, not proven as the physical interval boundary.
3. Missing AURN measurements were not filled or treated as zero.
4. Large errors were retained rather than removed without evidence.
5. This validation covers CAMS NO2 at one London grid cell and one
   AURN station. It does not validate every pollutant or the complete
   AgentWeather forecasting pipeline.
6. CAMS should be assessed for its usefulness as an additional data
   source; this comparison alone does not establish that it should
   replace the required operational data sources.

## 14. Conclusion

September 2023 validation completed successfully with 717 matched
hourly observations and 99.58% coverage. Correlation was 0.7621,
MAE was 7.5639 µg/m³, RMSE was 10.1227 µg/m³, and bias was
+0.8591 µg/m³.

All three unmatched hours were associated with missing AURN NO2
values/status. Unchanged timestamps performed best in the alignment
comparison and remain the working convention.

September's results and limitations have been documented. The next
monthly validation can proceed using the same methodology.
