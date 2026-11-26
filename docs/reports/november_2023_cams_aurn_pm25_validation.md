

# November 2023 CAMS–AURN PM2.5 Validation Report



**Project:** AgentWeather

**Validation period:** 1–30 November 2023

**Pollutant:** PM2.5

**CAMS location:** Selected grid cell at 51.5500° N, 0.1500° W

**Reference monitoring station:** Bloomsbury (AURN)

**Additional investigation stations:** Camden Kerbside and Marylebone Road

**Concentration unit:** µg/m³



\---



## 1. Executive Summary



This investigation evaluates hourly CAMS PM2.5 observations against ratified measurements from the UK Automatic Urban and Rural Network (AURN) for November 2023.



The primary monthly validation produced 720 matched hourly observations, representing 100% temporal coverage for the selected Bloomsbury monitoring station.



The monthly validation produced:



| Metric | Result |

|---|---:|

| Observations | 720 |

| Correlation | 0.7269 |

| MAE | 2.4130 µg/m³ |

| RMSE | 3.2665 µg/m³ |

| Bias | +0.9444 µg/m³ |



The positive bias indicates that CAMS generally overestimated PM2.5 relative to Bloomsbury during November.



An investigation of selected high-error dates was conducted using three AURN stations. November 12 showed elevated PM2.5 measurements across all three stations, indicating that the observed pollution episode was not isolated to Bloomsbury. November 16 showed positive CAMS bias across all three stations, with the largest discrepancy at Bloomsbury.



A timestamp alignment sensitivity analysis identified zero-hour offset as the best-performing alignment.



No bias correction was applied. Original source observations were preserved.



## 2. Data Sources and Preparation



### 2.1 CAMS data



The CAMS PM2.5 observations were extracted from:



`data/raw/cams_test/cams_pm25_2023_11_ranged.nc`



NetCDF member:



`cams.eaq.vra.ENSa.pm2p5.l0.2023-11.nc`



Dataset dimensions:



- Time: 720

- Latitude: 420

- Longitude: 700



Selected grid cell:



- Latitude index: 215

- Longitude index: 248

- Latitude: 51.5500°

- Longitude: -0.1500°



The selected CAMS grid cell was used consistently throughout the November investigation and compared against the individual AURN monitoring stations.



### 2.2 AURN reference data



The following station datasets were used:



| Station | Source file |

|---|---|

| Bloomsbury | `CLL2_2023_hourly_site.csv` |

| Camden Kerbside | `CA1_2023.csv` |

| Marylebone Road | `MY1_2023.csv` |



The primary monthly validation used Bloomsbury.



Camden Kerbside and Marylebone Road were introduced for additional station-level comparison on November 12 and November 16.



### 2.3 AURN quality filtering



The processing procedure included:



1. Reading the hourly station CSV files.

2. Parsing date and time fields.

3. Handling AURN `24:00` timestamps by moving them to the following midnight.

4. Converting hour-ending timestamps to hour-start timestamps.

5. Retaining ratified observations with status `R`.

6. Removing negative measurements.

7. Removing invalid timestamps and missing numeric measurements.

8\. Matching observations using UTC timestamps.



No missing validation measurements were artificially filled.



## 3. Monthly Validation Results



The monthly validation successfully matched all 720 CAMS timestamps with 720 ratified Bloomsbury measurements.



| Metric | Result |

|---|---:|

| CAMS observations | 720 |

| AURN observations | 720 |

| Matched observations | 720 |

| Temporal coverage | 100.00% |

| Correlation | 0.7269 |

| MAE | 2.4130 µg/m³ |

| RMSE | 3.2665 µg/m³ |

| Bias | +0.9444 µg/m³ |



### Interpretation



The correlation of 0.7269 indicates a positive relationship between CAMS and AURN hourly PM2.5 measurements.



The positive bias indicates that CAMS generally overestimated PM2.5 relative to Bloomsbury during November.



The MAE and RMSE indicate that discrepancies varied throughout the month, with some individual dates and hours producing substantially larger errors than the monthly average.



## 4. Timestamp Alignment Sensitivity Analysis



Three temporal alignments were evaluated using the same 718 common observations.



| Alignment offset | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|

| -1 hour | 0.7031 | 2.4779 | 3.3980 | +0.9460 |

| 0 hours | 0.7267 | 2.4114 | 3.2672 | +0.9388 |

| +1 hour | 0.7169 | 2.4803 | 3.3173 | +0.9312 |



### Finding



The zero-hour offset performed best across correlation, MAE and RMSE.



Therefore, the unchanged timestamp alignment was retained for November validation.



The alignment sensitivity results use 718 common observations, compared with 720 observations in the primary monthly validation. The difference arises from excluding edge timestamps when evaluating shifted alignments.



No artificial time shift was introduced to improve the results.



## 5. Hour-of-Day Error Analysis



The hourly analysis identified noticeable variation in validation performance throughout the day.



Examples:



| UTC hour | MAE (µg/m³) |

|---|---:|

| 00:00 | 3.659 |

| 01:00 | 3.158 |

| 02:00 | 2.920 |

| 07:00 | 2.391 |

| 08:00 | 2.730 |

| 11:00 | 1.975 |

| 12:00 | 1.404 |

| 13:00 | 1.426 |

| 14:00 | 1.322 |

| 18:00 | 1.905 |

| 20:00 | 2.726 |

| 23:00 | 3.251 |



The largest hourly MAE occurred at 00:00 UTC, while the smallest occurred at 14:00 UTC.



The results show that CAMS–AURN discrepancies were generally smaller during the early afternoon and larger during some nighttime and early-morning periods.



These are descriptive findings and do not establish the physical causes of the differences.



## 6. Concentration-Band Analysis



The monthly observations were divided into PM2.5 concentration bands.



| Concentration band (µg/m³) | Observations | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|

| 0–5 | 274 | 1.788 | 2.335 | +1.629 |

| 5–10 | 296 | 2.418 | 3.298 | +1.178 |

| 10–15 | 105 | 3.592 | 4.146 | -0.341 |

| 15–25 | 42 | 2.912 | 4.255 | -1.116 |

| 25–50 | 3 | 10.757 | 11.583 | -10.757 |

| 50+ | 0 | N/A | N/A | N/A |



### Interpretation



The 10–15 µg/m³ concentration band showed a higher MAE than the two lower concentration bands.



The 15–25 µg/m³ band also showed relatively high RMSE, although it contained only 42 observations.



The 25–50 µg/m³ band contained only three observations and showed substantially larger errors. This small sample size means its metrics should be interpreted cautiously.



No observations occurred above 50 µg/m³ during this validation period.



## 7. Worst-Performing Days



The five highest daily MAE values were:



| Date | Observations | CAMS mean | AURN mean | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|---:|

| November 16 | 24 | 17.002 | 10.532 | 6.470 | 6.961 | +6.470 |

| November 22 | 24 | 10.698 | 7.153 | 3.626 | 4.604 | +3.545 |

| November 29 | 24 | 14.554 | 11.654 | 3.543 | 4.055 | +2.900 |

| November 4 | 24 | 5.614 | 8.014 | 3.069 | 4.407 | -2.400 |

| November 8 | 24 | 7.818 | 4.847 | 3.046 | 3.967 | +2.972 |



November 16 was the most prominent high-error day, with a daily MAE of 6.470 µg/m³.



The largest individual hourly error occurred on November 12 at 00:00 UTC:



- CAMS: 19.009 µg/m³

- AURN: 34.646 µg/m³

- Error (CAMS − AURN): -15.637 µg/m³



The largest individual errors included both positive and negative discrepancies, indicating that CAMS did not consistently overestimate at every hour.



## 8. Multi-Station Investigation



Three AURN stations were compared against the same CAMS grid cell.



The investigation focused on November 12 and November 16 to examine two different error patterns: a multi-station pollution episode and a day with substantial positive CAMS bias.



### 8.1 November 12



The daily station measurements showed elevated PM2.5 concentrations across all three monitoring locations.



| Station | Observations | Mean | Maximum | Median |

|---|---:|---:|---:|---:|

| Bloomsbury | 24 | 11.96 | 34.65 | 10.19 |

| Camden Kerbside | 24 | 15.79 | 38.00 | 15.00 |

| Marylebone Road | 24 | 15.79 | 49.00 | 14.00 |



At 00:00 UTC, the CAMS value was 19.009 µg/m³, while the corresponding AURN hour-start measurements were:



- Bloomsbury: 34.646 µg/m³

- Camden Kerbside: 38.000 µg/m³

- Marylebone Road: 49.000 µg/m³



At 01:00 UTC, CAMS measured 16.449 µg/m³, while the corresponding station measurements were:



- Bloomsbury: 27.901 µg/m³

- Camden Kerbside: 31.000 µg/m³

- Marylebone Road: 40.000 µg/m³



All three stations recorded elevated concentrations during this period.



This indicates that the November 12 discrepancy was not limited to an isolated Bloomsbury measurement. CAMS was lower than all three station measurements during the highlighted early-morning observations.



The station measurements also demonstrate that the magnitude of the observed concentrations differed between monitoring locations.



### 8.2 November 16



The November 16 comparison produced the following daily metrics:



| Station | Matched observations | CAMS mean | AURN mean | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|---:|

| Bloomsbury | 24 | 17.002 | 10.532 | 6.470 | 6.961 | +6.470 |

| Camden Kerbside | 24 | 17.002 | 14.292 | 3.502 | 4.230 | +2.710 |

| Marylebone Road | 24 | 17.002 | 13.250 | 4.408 | 5.060 | +3.752 |



CAMS showed positive bias at all three monitoring stations.



Bloomsbury exhibited the largest discrepancy, followed by Marylebone Road and Camden Kerbside.



The consistent positive bias across all three stations indicates that the overestimation was not exclusively a Bloomsbury-specific discrepancy on this date. However, its magnitude varied by station.



### 8.3 Monthly Station Coverage



Ratified PM2.5 observation coverage during November was:



| Station | Ratified observations | Monthly coverage |

|---|---:|---:|

| Bloomsbury | 720/720 | 100.0% |

| Camden Kerbside | 719/720 | 99.9% |

| Marylebone Road | 691/720 | 96.0% |



The selected November 12 and November 16 investigations each had 24 matched observations at all three stations.



Missing observations elsewhere in the monthly station records were retained as missing and were not imputed.



### 8.4 Interpretation



The multi-station investigation demonstrates that CAMS–AURN discrepancies vary across monitoring locations and dates.



November 12 showed elevated measurements across all three stations, while CAMS was substantially lower during the highlighted early-morning hours.



November 16 showed positive CAMS bias at all three stations, with the strongest overestimation relative to Bloomsbury.



These findings demonstrate that the direction and magnitude of CAMS discrepancies can vary depending on the date and monitoring station.



Spatial representativeness and local monitoring conditions should therefore be considered when validating gridded atmospheric composition data.



However, the investigation does not independently establish the meteorological or chemical causes of these differences.



The three stations are ground-based point measurements, whereas CAMS represents conditions over a spatial grid cell. Their measurements should not automatically be assumed to be interchangeable.



## 9. Limitations



The following limitations should be considered:



1. The primary monthly validation uses one reference station, Bloomsbury.

2. The multi-station investigation covers two selected dates rather than the entire month.

3. Ground monitoring stations represent local conditions that may differ from grid-cell averages.

4. Camden Kerbside had 719 ratified observations and Marylebone Road had 691 ratified observations across November.

5. The investigation identifies statistical discrepancies but does not establish their meteorological or chemical causes.

6. The 25–50 µg/m³ concentration band contains only three observations, limiting the reliability of its error metrics.

7. November results alone are insufficient to establish general model performance across other months or locations.



## 10. Data Integrity and Reproducibility



The original CAMS and AURN source files were not modified.



The investigation retained the original measurements and used separate processed outputs.



The following monthly validation files were generated.



### Monthly validation



- `data/processed/cams_aurn_pm25_validation_nov2023.csv`

- `data/processed/cams_aurn_pm25_validation_nov2023_hourly.csv`

- `data/processed/cams_aurn_pm25_validation_nov2023_concentration_bands.csv`

- `data/processed/cams_aurn_pm25_validation_nov2023_daily.csv`

- `data/processed/cams_aurn_pm25_validation_nov2023_worst_errors.csv`



### Source datasets



- `data/raw/cams_test/cams_pm25_2023_11_ranged.nc`

- `data/raw/uk_air_historical/CLL2_2023_hourly_site.csv`

- `data/raw/uk_air_historical/CA1_2023.csv`

- `data/raw/uk_air_historical/MY1_2023.csv`



The November validator was based on the October PM2.5 validation procedure, with the reporting period and source archive updated for November.



## 11. Conclusion



The November 2023 validation achieved complete hourly temporal coverage against Bloomsbury AURN.



CAMS showed a correlation of 0.7269, an MAE of 2.4130 µg/m³, an RMSE of 3.2665 µg/m³ and a positive bias of 0.9444 µg/m³.



Zero-hour timestamp alignment was retained because it performed best in the alignment sensitivity analysis.



The multi-station investigation identified two notable patterns. November 12 showed elevated PM2.5 measurements across all three stations, with CAMS underestimating the highlighted early-morning observations. November 16 showed positive CAMS bias across all three stations, strongest at Bloomsbury.



These findings highlight the importance of considering spatial representativeness, station-level variation and date-specific discrepancies when using CAMS observations for downstream modelling.



No blanket bias correction was applied. Original observations were preserved for future feature engineering and model development.



**November 2023 CAMS–AURN PM2.5 validation and selected multi-station investigations: completed.**
