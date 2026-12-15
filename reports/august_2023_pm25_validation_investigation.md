# August 2023 CAMS–AURN PM2.5 Validation and Investigation

## 1. Objective

This report documents the August 2023 validation of CAMS Europe Air Quality Reanalysis PM2.5 against ratified hourly measurements from the UK Automatic Urban and Rural Network (AURN) at Bloomsbury (CLL2), London.

The investigation evaluates monthly model performance, timestamp alignment sensitivity, hourly behaviour, concentration-dependent errors, daily anomalies, and selected comparisons against additional AURN stations.

The purpose is to assess the reliability and representativeness of the CAMS data without modifying original observations or changing the established validation methodology merely to improve metrics.

## 2. Data sources and methodology

### CAMS

- Dataset: CAMS Europe Air Quality Reanalyses
- Pollutant: PM2.5 (`pm2p5`)
- Variable description: Particulate matter below 2.5 µm
- Model selection: Ensemble median (as selected in the CAMS interface)
- Level: 0
- Type: Validated reanalysis
- Period: August 1–31, 2023
- Spatial cell: latitude index 215, longitude index 248
- Approximate cell coordinates: 51.5500°N, 0.1500°W
- Units: µg/m³

The original selected grid cell was retained throughout the investigation. Alternative spatial cells were not substituted to improve the validation results.

### AURN

The primary validation station was Bloomsbury (CLL2).

Additional stations used for selected anomaly investigations:

- Camden (CA1)
- Marylebone Road (MY1)

The station data was read using the existing AURN CSV structure, with four header rows skipped.

Only ratified observations (`R`) with valid, non-negative numeric PM2.5 values were retained. Missing and non-ratified observations were not imputed or replaced with zero.

### Timestamp handling

AURN timestamps use an hour-ending convention. The `24:00` time was converted to the following day's `00:00`, followed by a one-hour subtraction.

The resulting timestamps were localized to UTC. The established zero-hour comparison convention was used for the primary monthly validation and the selected three-station anomaly investigations.

A separate timestamp sensitivity analysis compared −1-hour, 0-hour and +1-hour offsets using common CAMS timestamps. Original source timestamps and files were preserved.

## 3. Monthly validation results

August contained 744 hourly CAMS observations.

Bloomsbury supplied 742 valid ratified PM2.5 observations, producing 742 matched observations.

| Measure | Result |
|---|---:|
| CAMS observations | 744 |
| Ratified Bloomsbury observations | 742 |
| Matched observations | 742 |
| Coverage | 99.73% |
| Correlation | 0.7165 |
| MAE | 2.3560 µg/m³ |
| RMSE | 3.2017 µg/m³ |
| Bias | +1.8842 µg/m³ |

The positive bias indicates that CAMS generally produced higher PM2.5 estimates than the Bloomsbury measurements during August.

The correlation indicates a reasonably strong overall relationship, although the monthly metrics conceal substantial variation between individual days and monitoring stations.

## 4. Timestamp alignment sensitivity analysis

To assess the effect of timestamp alignment on validation performance, three comparisons were performed using offsets of −1 hour, 0 hours and +1 hour.

The comparison used the full-year ratified Bloomsbury AURN dataset and retained only CAMS timestamps common to all three offset comparisons.

A total of 738 common hourly observations were used for each offset.

| Offset | Matched observations | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| −1 hour | 738 | 0.697285 | 2.388541 | 3.277829 | +1.889181 |
| 0 hours | 738 | 0.716459 | 2.365340 | 3.209791 | +1.891749 |
| +1 hour | 738 | 0.719829 | 2.368671 | 3.198088 | +1.893071 |

The +1-hour comparison produced the highest correlation and lowest RMSE. The zero-hour comparison produced the lowest MAE, while the −1-hour comparison produced the lowest absolute bias.

The differences between the three offsets were relatively small. No single offset was best across all evaluation metrics.

The established zero-hour alignment was therefore retained as the working convention for consistency with the previous monthly validation workflow. This is a methodological decision and does not prove that the zero-hour convention represents the exact physical measurement interval.

### Alignment output files

- `data/processed/cams_aurn_alignment_aug2023_shift_-1h.csv`
- `data/processed/cams_aurn_alignment_aug2023_shift_+0h.csv`
- `data/processed/cams_aurn_alignment_aug2023_shift_+1h.csv`
- `data/processed/cams_aurn_alignment_diagnostic_aug2023.csv`

## 5. Hourly error behaviour

Hourly error analysis showed that disagreement was generally greater during:

- 00:00
- 06:00–08:00
- 21:00–23:00

The lowest hourly errors generally occurred around 11:00–16:00.

The pattern suggests that CAMS and Bloomsbury did not agree equally well throughout the day. Higher nighttime and early-morning discrepancies contributed to the monthly error.

## 6. Concentration-band analysis

The observations were grouped using the AURN PM2.5 concentration:

| AURN PM2.5 band (µg/m³) | Observations | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| 0–5 | 498 | 2.2275 | 2.8919 | +2.1889 |
| 5–10 | 220 | 2.4123 | 3.4829 | +1.7156 |
| 10–15 | 8 | 3.9722 | 4.3805 | −1.1627 |
| 15–25 | 8 | 1.7060 | 2.0912 | +0.3238 |
| 25–50 | 8 | 7.8392 | 8.5432 | −7.8392 |
| 50+ | 0 | — | — | — |

Most August observations were in the 0–5 and 5–10 µg/m³ bands.

The 25–50 band contained only eight observations, so its high error should be interpreted cautiously. The higher-concentration bands had relatively small sample sizes and should not be treated as stable performance estimates.

These are PM2.5 concentration bands, not AQI categories.

## 7. Daily performance and anomalies

The five highest daily MAE values were:

| Date | Matched observations | CAMS mean | AURN mean | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|---:|
| August 24 | 24 | 13.1592 | 6.6028 | 6.5565 | 7.3210 | +6.5565 |
| August 29 | 24 | 8.7353 | 4.0567 | 4.6786 | — | +4.6786 |
| August 10 | 24 | 8.9417 | 4.6374 | 4.4460 | 5.9622 | +4.3043 |
| August 16 | 24 | — | — | 3.9199 | — | +3.9199 |
| August 18 | 24 | 16.4616 | 19.0095 | 3.5680 | 4.5725 | −2.5479 |

The August 24, August 10, and August 29 anomalies were investigated further using additional AURN stations.

## 8. Three-station anomaly investigations

### 8.1 August 10

Daily mean PM2.5:

| Source | Mean (µg/m³) |
|---|---:|
| CAMS | 8.942 |
| Bloomsbury | 4.637 |
| Camden | 7.348 |
| Marylebone | 9.375 |

Comparison results:

| Station | Matched observations | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| Bloomsbury | 24 | −0.4496 | 4.4460 | 5.9622 | +4.3043 |
| Camden | 23 | 0.1757 | 3.8963 | 4.7724 | +1.4829 |
| Marylebone | 24 | 0.2519 | 3.5712 | 4.1452 | −0.4333 |

Findings:

- CAMS was substantially higher than Bloomsbury on average.
- Camden also had a lower daily mean than CAMS.
- Marylebone's daily mean was slightly higher than CAMS.
- The negative Bloomsbury correlation indicates that the hourly profiles moved in opposite directions overall.
- The three stations did not show identical hourly behaviour.

The disagreement was therefore station-dependent. It cannot be described as uniform overestimation across all monitoring locations.

### 8.2 August 24

Daily mean PM2.5:

| Source | Mean (µg/m³) |
|---|---:|
| CAMS | 13.159 |
| Bloomsbury | 6.603 |
| Camden | 10.208 |
| Marylebone | 11.208 |

Comparison results:

| Station | Matched observations | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| Bloomsbury | 24 | 0.5836 | 6.5565 | 7.3210 | +6.5565 |
| Camden | 24 | 0.3340 | 3.6873 | 4.9024 | +2.9509 |
| Marylebone | 24 | 0.2400 | 3.3162 | 4.5886 | +1.9509 |

Findings:

- All three stations had lower daily mean PM2.5 than CAMS.
- The disagreement was therefore not limited to Bloomsbury.
- The magnitude of the discrepancy varied across stations.
- The largest difference occurred against Bloomsbury.
- The early-morning discrepancy was particularly pronounced, especially around 07:00–09:00.

This supports the presence of a spatial or representativeness difference, but does not establish its exact cause.

### 8.3 August 29

Daily mean PM2.5:

| Source | Mean (µg/m³) |
|---|---:|
| CAMS | 8.735 |
| Bloomsbury | 4.057 |
| Camden | 5.864 |
| Marylebone | 8.042 |

Comparison results:

| Station | Matched observations | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| Bloomsbury | 24 | 0.4625 | 4.6786 | 5.1503 | +4.6786 |
| Camden | 22 | 0.0749 | 3.4248 | 4.2389 | +2.9777 |
| Marylebone | 24 | 0.5256 | 1.6739 | 2.2335 | +0.6936 |

Findings:

- Bloomsbury had the largest discrepancy.
- Camden also had a positive CAMS bias, although only 22 observations were matched.
- Marylebone showed substantially better agreement, with an MAE of 1.6739 µg/m³.
- The three stations had noticeably different daily means.
- The hourly relationship was much stronger at Marylebone than at Camden.

This is further evidence that validation performance depends on the selected monitoring station and its relationship to the CAMS grid-cell estimate.

## 9. Overall interpretation

The August validation produced 99.73% hourly coverage and a monthly MAE of 2.3560 µg/m³ against Bloomsbury.

The timestamp sensitivity analysis showed that the three offsets produced similar results, with small differences across the evaluation metrics. The zero-hour convention was retained for consistency with the established workflow.

The additional investigations demonstrated that monthly performance alone does not fully describe the spatial and temporal differences between CAMS and individual monitoring stations.

The three investigated dates showed different patterns:

- August 10: CAMS was higher than Bloomsbury and Camden, but slightly lower than Marylebone on the daily mean.
- August 24: CAMS had a higher daily mean than all three stations.
- August 29: CAMS was substantially higher than Bloomsbury, while its mean was much closer to Marylebone.

The additional station comparisons demonstrate that the discrepancy is not consistently identical across monitoring locations.

The investigations do not establish a definitive physical or technical cause. Potential differences in spatial representativeness and local conditions remain considerations rather than proven explanations.

## 10. Decisions and limitations

The following decisions were retained:

1. Keep the original CAMS grid cell (215, 248).
2. Retain the established zero-hour timestamp alignment as the working convention.
3. Preserve original CAMS and AURN observations.
4. Do not remove anomalous days merely to improve monthly performance.
5. Do not replace the selected grid cell based only on individual-day station agreement.
6. Document station-dependent discrepancies as a validation limitation.
7. Record the −1-hour, 0-hour and +1-hour sensitivity results without changing the established working convention.

The additional station comparisons were performed for selected anomaly dates, not for every hour of the month. Their results should not be interpreted as a complete monthly multi-station validation.

No definitive cause of the observed discrepancies has been established.

## 11. Output files

### Monthly validation

- `data/processed/cams_aurn_pm25_validation_aug2023.csv`
- `data/processed/cams_aurn_pm25_validation_aug2023_hourly.csv`
- `data/processed/cams_aurn_pm25_validation_aug2023_concentration_bands.csv`
- `data/processed/cams_aurn_pm25_validation_aug2023_daily.csv`
- `data/processed/cams_aurn_pm25_validation_aug2023_worst_errors.csv`

### Timestamp alignment

- `data/processed/cams_aurn_alignment_aug2023_shift_-1h.csv`
- `data/processed/cams_aurn_alignment_aug2023_shift_+0h.csv`
- `data/processed/cams_aurn_alignment_aug2023_shift_+1h.csv`
- `data/processed/cams_aurn_alignment_diagnostic_aug2023.csv`

### August 10 investigation

- `data/processed/cams_aurn_pm25_aug10_three_station_summary.csv`
- `data/processed/cams_aurn_pm25_aug10_three_station_hourly.csv`

### August 24 investigation

- `data/processed/cams_aurn_pm25_aug24_three_station_summary.csv`
- `data/processed/cams_aurn_pm25_aug24_three_station_hourly.csv`

### August 29 investigation

- `data/processed/cams_aurn_pm25_aug29_three_station_summary.csv`
- `data/processed/cams_aurn_pm25_aug29_three_station_hourly.csv`

## 12. Conclusion

The August 2023 CAMS PM2.5 validation achieved 99.73% coverage against ratified Bloomsbury observations, with a correlation of 0.7165, MAE of 2.3560 µg/m³, RMSE of 3.2017 µg/m³, and positive bias of 1.8842 µg/m³.

The timestamp sensitivity analysis confirmed that the −1-hour, 0-hour and +1-hour comparisons gave similar but not identical results. The zero-hour convention was retained as the working alignment.

The three-station investigations identified meaningful differences in agreement between CAMS and individual AURN locations. August 24 showed higher CAMS daily means across all three stations, while August 10 and August 29 showed more station-dependent behaviour.

The selected grid cell, timestamp convention, and original source data were retained. The identified discrepancies and their limitations have been documented rather than hidden or artificially corrected.

**August 2023 PM2.5 validation, timestamp sensitivity analysis, and selected anomaly investigations are complete.**