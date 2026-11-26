# October 2023 CAMS–AURN PM2.5 Validation Report

**Project:** AgentWeather  
**Validation period:** 1–31 October 2023  
**Pollutant:** PM2.5  
**CAMS location:** Selected grid cell at 51.5500° N, 0.1500° W  
**Reference monitoring station:** Bloomsbury (AURN)  
**Additional investigation stations:** Camden Kerbside and Marylebone Road  
**Concentration unit:** µg/m³

---

## 1. Executive Summary

This investigation evaluates hourly CAMS PM2.5 observations against ratified measurements from the UK Automatic Urban and Rural Network (AURN) for October 2023.

The primary monthly validation produced 744 matched hourly observations, representing 100% temporal coverage for the selected Bloomsbury monitoring station.

The monthly validation produced:

| Metric | Result |
|---|---:|
| Observations | 744 |
| Correlation | 0.7637 |
| MAE | 2.6020 µg/m³ |
| RMSE | 3.5135 µg/m³ |
| Bias | +2.0472 µg/m³ |

The positive bias indicates that CAMS generally overestimated PM2.5 relative to Bloomsbury during October.

An investigation of the five highest-error days was conducted using three AURN stations. The findings demonstrate that discrepancies vary across monitoring locations. Bloomsbury generally showed stronger positive bias, while Camden and Marylebone exhibited smaller or, in some cases, negative bias.

A timestamp alignment sensitivity analysis identified zero-hour offset as the best-performing alignment.

No bias correction was applied. Original source observations were preserved.

## 2. Data Sources and Preparation

### 2.1 CAMS data

The CAMS PM2.5 observations were extracted from:

`data/raw/cams_test/cams_pm25_2023_10_ranged.nc`

NetCDF member:

`cams.eaq.vra.ENSa.pm2p5.l0.2023-10.nc`

Dataset dimensions:

- Time: 744
- Latitude: 420
- Longitude: 700

Selected grid cell:

- Latitude index: 215
- Longitude index: 248
- Latitude: 51.5500°
- Longitude: -0.1500°

The selected CAMS grid cell was used consistently throughout the October investigation and compared against the individual AURN monitoring stations.

### 2.2 AURN reference data

The following station datasets were used:

| Station | Source file |
|---|---|
| Bloomsbury | `CLL2_2023_hourly_site.csv` |
| Camden Kerbside | `CA1_2023.csv` |
| Marylebone Road | `MY1_2023.csv` |

The primary monthly validation used Bloomsbury.

Camden Kerbside and Marylebone Road were introduced for additional station-level comparison on selected high-error dates.

### 2.3 AURN quality filtering

The processing procedure included:

1. Reading the hourly station CSV files.
2. Parsing date and time fields.
3. Handling AURN `24:00` timestamps by moving them to the following midnight.
4. Converting hour-ending timestamps to hour-start timestamps.
5. Retaining ratified observations with status `R`.
6. Removing negative measurements.
7. Removing invalid timestamps and missing numeric measurements.
8. Matching observations using UTC timestamps.

No missing validation measurements were artificially filled.

## 3. Monthly Validation Results

The monthly validation successfully matched all 744 CAMS timestamps with 744 ratified Bloomsbury measurements.

| Metric | Result |
|---|---:|
| CAMS observations | 744 |
| AURN observations | 744 |
| Matched observations | 744 |
| Temporal coverage | 100.00% |
| Correlation | 0.7637 |
| MAE | 2.6020 µg/m³ |
| RMSE | 3.5135 µg/m³ |
| Bias | +2.0472 µg/m³ |

### Interpretation

The correlation of 0.7637 indicates a reasonably strong positive relationship between CAMS and AURN hourly PM2.5 measurements.

The positive bias indicates that CAMS generally overestimated PM2.5 relative to the selected reference station.

The MAE and RMSE indicate that the differences were not uniform throughout the month. Some days and hours had considerably larger errors than the monthly average.

## 4. Timestamp Alignment Sensitivity Analysis

Three temporal alignments were evaluated using the same 744 observations.

| Alignment offset | Correlation | MAE | RMSE |
|---|---:|---:|---:|
| -1 hour | 0.7595 | 2.6265 | 3.5264 |
| 0 hours | 0.7637 | 2.6020 | 3.5135 |
| +1 hour | 0.7415 | 2.6734 | 3.6086 |

### Finding

The zero-hour offset performed best across all three evaluation metrics.

Therefore, the unchanged timestamp alignment was retained for October validation.

No artificial time shift was introduced to improve the results.

## 5. Hour-of-Day Error Analysis

The hourly analysis identified noticeable variation in validation performance throughout the day.

Examples:

| UTC hour | MAE (µg/m³) |
|---|---:|
| 00:00 | 3.881 |
| 07:00 | 3.745 |
| 08:00 | 3.411 |
| 12:00 | 1.858 |
| 13:00 | 1.579 |
| 18:00 | 1.750 |
| 19:00 | 1.700 |

The largest hourly MAE occurred at midnight, while the smallest occurred at 13:00 UTC.

The results suggest that CAMS–AURN discrepancies were more pronounced during certain nighttime and morning periods.

These are descriptive findings and do not establish the physical causes of the differences.

## 6. Concentration-Band Analysis

The monthly observations were divided into PM2.5 concentration bands.

| Concentration band (µg/m³) | Observations | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|
| 0–5 | 251 | 2.325 | 3.199 | +2.237 |
| 5–10 | 377 | 2.408 | 3.254 | +1.700 |
| 10–15 | 105 | 3.700 | 4.613 | +2.987 |
| 15–25 | 11 | 5.112 | 5.956 | +0.655 |
| 25–50 | 0 | N/A | N/A | N/A |
| 50+ | 0 | N/A | N/A | N/A |

### Interpretation

The 10–15 µg/m³ concentration band showed a higher MAE than the two lower concentration bands.

The 15–25 µg/m³ band also showed relatively high errors, although it contained only 11 observations.

No observations occurred above 25 µg/m³ during this validation period.

The small sample size in the highest populated band should be considered when interpreting its metrics.

## 7. Worst-Performing Days

The five highest daily MAE values were:

| Date | Observations | CAMS mean | AURN mean | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|---:|
| October 11 | 24 | 18.930 | 12.492 | 6.438 | 7.721 | +6.438 |
| October 9 | 24 | 18.100 | 11.760 | 6.340 | 6.612 | +6.340 |
| October 10 | 24 | 16.847 | 12.198 | 4.649 | 5.286 | +4.649 |
| October 27 | 24 | 9.178 | 4.814 | 4.364 | 4.749 | +4.364 |
| October 12 | 24 | 9.621 | 5.527 | 4.211 | 4.755 | +4.094 |

October 9–12 and October 27 were selected for additional station-level investigation.

The largest individual hourly error occurred on October 11 at 10:00 UTC:

- CAMS: 22.805 µg/m³
- AURN: 9.080 µg/m³
- Error (CAMS − AURN): +13.725 µg/m³

## 8. Multi-Station Investigation

Three AURN stations were compared against the same CAMS grid cell.

The investigation covered October 9–11 and the additional dates October 12 and October 27.

### 8.1 October 9–11

The three-day comparison showed:

| Station | Matched observations | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| Bloomsbury | 72 | 0.2815 | 5.809 | 6.615 | +5.809 |
| Camden Kerbside | 72 | 0.4022 | 3.293 | 4.278 | +2.168 |
| Marylebone Road | 71 | 0.4123 | 3.132 | 3.929 | +0.859 |

The combined metrics were recalculated directly from the matched observation-level dataset rather than averaging daily metrics.

Bloomsbury exhibited the largest overall discrepancy during this period.

Camden and Marylebone showed smaller average errors.

Marylebone Road had one missing observation during the three-day investigation.

### 8.2 October 12 and October 27

Daily MAE:

| Date | Bloomsbury | Camden Kerbside | Marylebone Road |
|---|---:|---:|---:|
| October 12 | 4.211 | 3.426 | 3.751 |
| October 27 | 4.364 | 1.811 | 2.555 |

Daily bias:

| Date | Bloomsbury | Camden Kerbside | Marylebone Road |
|---|---:|---:|---:|
| October 12 | +4.094 | +1.830 | +0.627 |
| October 27 | +4.364 | +0.637 | -1.780 |

### 8.3 Coverage

| Station | October 9–11 | October 12 | October 27 |
|---|---:|---:|---:|
| Bloomsbury | 72/72 | 24/24 | 24/24 |
| Camden Kerbside | 72/72 | 24/24 | 24/24 |
| Marylebone Road | 71/72 | 23/24 | 24/24 |

Marylebone Road had one missing ratified observation on October 11 and another on October 12.

These missing observations were retained as missing and were not imputed.

### 8.4 Interpretation

The multi-station analysis demonstrates that the CAMS–AURN discrepancy varies by monitoring station.

Bloomsbury consistently showed stronger positive bias across the investigated dates.

Camden generally showed smaller discrepancies.

Marylebone displayed both positive and negative daily bias, including negative bias on October 27.

This variation suggests that spatial representativeness and local monitoring conditions should be considered when validating gridded atmospheric composition data.

However, the investigation does not independently establish the physical cause of these differences.

The three stations are ground-based point measurements, whereas CAMS represents conditions over a spatial grid cell. Their measurements should not automatically be assumed to be interchangeable.

## 9. Limitations

The following limitations should be considered:

1. The primary monthly validation uses one reference station, Bloomsbury.
2. The multi-station investigation covers selected high-error dates rather than the entire month.
3. Ground monitoring stations represent local conditions that may differ from grid-cell averages.
4. Marylebone Road had two missing ratified observations across the selected multi-station investigation dates: one on October 11 and one on October 12.
5. The investigation identifies statistical discrepancies but does not establish their meteorological or chemical causes.
6. October results alone are insufficient to establish general model performance across other months or locations.

## 10. Data Integrity and Reproducibility

The original CAMS and AURN source files were not modified.

The investigation retained the original measurements and used separate processed outputs.

The following processed files were generated.

### Monthly validation

- `data/processed/cams_aurn_pm25_validation_oct2023.csv`
- `data/processed/cams_aurn_pm25_validation_oct2023_hourly.csv`
- `data/processed/cams_aurn_pm25_validation_oct2023_concentration_bands.csv`
- `data/processed/cams_aurn_pm25_validation_oct2023_daily.csv`
- `data/processed/cams_aurn_pm25_validation_oct2023_worst_errors.csv`

### October 9–11 investigation

- `data/processed/oct2023_pm25_oct09_11_matched_station_observations.csv`
- `data/processed/oct2023_pm25_oct09_11_daily_station_metrics.csv`
- `data/processed/oct2023_pm25_oct09_11_hourly_station_comparison.csv`

### October 12 and 27 investigation

- `data/processed/oct2023_pm25_oct12_27_matched_station_observations.csv`
- `data/processed/oct2023_pm25_oct12_27_daily_station_metrics.csv`
- `data/processed/oct2023_pm25_oct12_27_hourly_station_comparison.csv`

## 11. Conclusion

The October 2023 validation achieved complete hourly temporal coverage against Bloomsbury AURN.

CAMS showed a correlation of 0.7637, an MAE of 2.6020 µg/m³, an RMSE of 3.5135 µg/m³ and a positive bias of 2.0472 µg/m³.

Zero-hour timestamp alignment was retained because it performed best in the alignment sensitivity analysis.

The investigation of five high-error dates identified substantial station-dependent differences, with Bloomsbury generally showing stronger positive bias than the other monitoring stations.

These findings highlight the importance of considering spatial representativeness and station-level variation when using CAMS observations for downstream modelling.

No blanket bias correction was applied. Original observations were preserved for future feature engineering and model development.

**October 2023 CAMS–AURN PM2.5 validation and selected anomaly investigations: completed.**