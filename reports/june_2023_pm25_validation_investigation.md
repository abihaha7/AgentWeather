

\# June 2023 CAMS PM2.5 Validation Investigation



\## 1. Objective



Investigate the disagreement between CAMS Europe air-quality reanalysis PM2.5 concentrations and ratified UK AURN observations at London Bloomsbury during June 2023.



The investigation aimed to determine whether the discrepancy was caused by:

\- Incorrect timestamp alignment.

\- Selection of an unsuitable CAMS grid cell.

\- An isolated Bloomsbury monitoring-station anomaly.

\- A broader CAMS temporal-profile disagreement.



No source measurements were modified, corrected, or removed.



\## 2. Data Sources



\### CAMS

\- Dataset: CAMS Europe air-quality reanalyses.

\- Pollutant: PM2.5 (`pm2p5`).

\- Model field: Ensemble median, as identified in the downloaded dataset.

\- Level: 0.

\- Type: Validated reanalysis.

\- Period investigated: June 2023.

\- Original selected grid cell: latitude index 215, longitude index 248.

\- Approximate grid coordinates: 51.55°N, 0.15°W.

\- Units: µg/m³.



\### AURN

Ratified hourly PM2.5 observations were used from:

\- London Bloomsbury (CLL2).

\- Camden Kerbside (CA1).

\- London Marylebone Road (MY1).



The three stations use different locations and monitoring environments. Bloomsbury uses FIDAS, while Camden Kerbside and Marylebone Road use BAM instruments.



Only observations with status `R`, valid numeric values, non-negative concentrations and valid timestamps were retained.



\## 3. Timestamp Handling



AURN timestamps use hour-ending notation.



The processing convention:

1\. Parse dates in DD-MM-YYYY format.

2\. Convert `24:00` to `00:00` on the following date.

3\. Subtract one hour to obtain the hour-start timestamp.

4\. Localize the resulting timestamps as UTC, consistent with the established comparison workflow.



CAMS and AURN were compared using the established same-timestamp convention.



Alternative offsets of -1 hour and +1 hour were also evaluated. Results showed some month-specific sensitivity, but no evidence justified changing the established working convention.



This convention is an empirical working choice, not proof of the precise physical measurement interval.



\## 4. January–June Validation Overview



Original selected-cell monthly validation results:



| Month | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|

| January | 0.8197 | 2.8850 | 4.3982 | +0.9498 |

| February | 0.9083 | 3.3102 | 4.7111 | +1.9168 |

| March | 0.6295 | 2.4777 | 3.1996 | +0.8496 |

| April | 0.8295 | 3.1045 | 4.2719 | +2.0299 |

| May | 0.6322 | 2.6152 | 3.4939 | +1.8160 |

| June | 0.8156 | 2.7482 | 3.7198 | +1.7959 |



June overall validation:

\- CAMS observations: 720.

\- Ratified Bloomsbury observations: 720.

\- Matched observations: 720.

\- Coverage: 100%.

\- MAE: 2.7482 µg/m³.

\- RMSE: 3.7198 µg/m³.

\- Correlation: 0.8156.

\- Bias: +1.7959 µg/m³.



The June monthly metrics alone do not reveal the unusual one-day behaviour on June 12.



\## 5. June 12 Anomaly



At the original grid cell, June 12 produced:

\- MAE: 7.7011 µg/m³.

\- RMSE: 8.3553 µg/m³.

\- Bias: +3.6728 µg/m³.



The hourly pattern was:



\### 00:00–10:00

CAMS generally overestimated observed PM2.5.



\### 11:00

CAMS and AURN concentrations approached one another.



\### 12:00–19:00

CAMS generally underestimated observed PM2.5.



\### 21:00–23:00

CAMS again exceeded Bloomsbury and Camden Kerbside, while agreement with Marylebone varied.



The discrepancy was therefore not a constant positive or negative bias.



\## 6. Timestamp Sensitivity



June full-month comparison:



| Offset | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|

| -1 hour | 0.8208 | 2.7213 | 3.6805 | +1.7916 |

| 0 hours | 0.8156 | 2.7482 | 3.7198 | +1.7959 |

| +1 hour | 0.7923 | 2.8441 | 3.8840 | +1.8005 |



The -1-hour offset performed marginally better for June overall.



However, this did not eliminate the June 12 discrepancy. For consistency and to avoid choosing an offset solely to improve results, the established zero-offset convention was retained.



\## 7. Spatial Sensitivity Investigation



\### Initial nine-cell comparison



The alternative grid cell (216, 247) performed better than the original cell for June overall.



However, it was geographically farther from Bloomsbury.



\### June 12 five-by-five grid investigation



A 5×5 CAMS grid surrounding the original selected cell was examined across June 11–13.



Results:

\- All 25 grid cells had 72 matched observations over June 11–13.

\- The best June 12 cell was (214, 250), with MAE approximately 5.428 µg/m³.

\- The original cell (215, 248) had June 12 MAE approximately 7.701 µg/m³.

\- Even the best alternative cell did not eliminate the disagreement.



The surrounding grid showed a broadly similar temporal pattern.



Conclusion: a simple incorrect grid-cell selection is insufficient to explain the discrepancy.



The original cell was retained because it is the geographically selected comparison cell. The statistically best cell was not substituted solely to improve validation scores.



\## 8. Independent AURN Station Investigation



To determine whether the unusual observations were specific to Bloomsbury, two additional AURN stations were examined.



\### June 11–13 daily observations



| Date | Bloomsbury mean | Camden mean | Marylebone mean |

|---|---:|---:|---:|

| June 11 | 17.8234 | 18.9583 | 23.7917 |

| June 12 | 19.3908 | 20.0000 | 24.0833 |

| June 13 | 12.6760 | 13.0833 | 16.7083 |



All three stations recorded higher daily mean PM2.5 on June 12 than June 11, followed by lower concentrations on June 13.



The broad hourly behaviour on June 12 was also visible across all three stations:

\- Elevated overnight and early-morning concentrations.

\- A substantial late-morning decrease.

\- Afternoon and evening fluctuations.



This provides independent evidence that the observed daily pollution variation was not exclusive to Bloomsbury.



\### CAMS comparison against each station



June 11–13:



| Station | Matched hours | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|

| Bloomsbury | 72 | 0.7992 | 4.0855 | 5.3459 | +1.7526 |

| Camden Kerbside | 71 | 0.6882 | 4.6984 | 6.0461 | +1.0662 |

| Marylebone Road | 72 | 0.7593 | 4.9777 | 6.1716 | -3.1451 |



The common three-station comparison contained 71 timestamps.



The different biases reflect the stations' different absolute concentration levels and environments. They should not be treated as interchangeable measurements.



\### Daily CAMS validation metrics



| Date | Station | MAE | RMSE | Bias |

|---|---|---:|---:|---:|

| June 11 | Bloomsbury | 2.8788 | 3.3126 | +0.9157 |

| June 11 | Camden | 3.5517 | 4.5908 | -0.2193 |

| June 11 | Marylebone | 5.1439 | 6.4393 | -5.0526 |

| June 12 | Bloomsbury | 7.7011 | 8.3553 | +3.6728 |

| June 12 | Camden | 7.7124 | 8.5324 | +3.2467 |

| June 12 | Marylebone | 5.8123 | 7.1962 | -1.0198 |

| June 13 | Bloomsbury | 1.6768 | 2.2251 | +0.6694 |

| June 13 | Camden | 2.9566 | 4.1593 | +0.2620 |

| June 13 | Marylebone | 3.9769 | 4.5844 | -3.3630 |



June 12 had the highest daily MAE at all three stations.



\## 9. Interpretation



The investigation established:



1\. June 12 was a genuine validation deterioration, not merely a Bloomsbury-only observation anomaly.

2\. Independent AURN stations recorded a similar broad daily concentration pattern.

3\. The selected CAMS cell was not the sole explanation; alternative cells also showed substantial disagreement.

4\. A simple timestamp shift did not resolve the hourly mismatch.

5\. The discrepancy varied throughout the day, changing from overestimation to underestimation.

6\. CAMS performance recovered substantially on June 13.



The exact physical or modelling cause has not been established.



Potential explanations requiring further evidence include:

\- Differences between modelled grid-cell averages and point-monitor observations.

\- Spatially varying pollution sources and transport.

\- Differences in temporal representation between model outputs and hourly observations.

\- Local meteorological or atmospheric processes.



These remain hypotheses, not confirmed causes.



\## 10. Final Data and Methodology Decisions



The following decisions were made:



\- Retain the original CAMS data.

\- Retain the original grid cell (215, 248).

\- Retain the established same-timestamp comparison convention.

\- Retain all ratified AURN observations.

\- Do not remove June 12.

\- Do not apply an unsupported bias correction.

\- Do not replace the original grid cell with a statistically better alternative solely to improve validation metrics.

\- Record June 12 as an event-specific temporal-profile disagreement.

\- Preserve the additional station and spatial sensitivity analyses.



\## 11. Generated Investigation Files



\### Three-station comparison

\- `cams\_pm25\_three\_stations\_june11\_13.csv`

\- `cams\_pm25\_three\_stations\_june12\_hourly.csv`

\- `cams\_pm25\_three\_stations\_june11\_13\_metrics.csv`

\- `cams\_pm25\_three\_stations\_june11\_13\_daily\_metrics.csv`

\- `cams\_pm25\_three\_stations\_common\_timestamps.csv`



\### AURN station comparison

\- `aurn\_pm25\_june11\_13\_three\_stations.csv`

\- `aurn\_pm25\_june11\_13\_daily\_summary.csv`

\- `aurn\_pm25\_june12\_three\_stations.csv`



\### Spatial investigation

\- `cams\_pm25\_june11\_13\_5x5\_grid\_hourly.csv`

\- `cams\_pm25\_june11\_13\_5x5\_cell\_summary.csv`

\- `cams\_pm25\_june12\_5x5\_cell\_summary.csv`

\- `cams\_pm25\_june11\_13\_5x5\_spatial\_hourly.csv`



\### Original June validation

\- `cams\_aurn\_pm25\_validation\_jun2023.csv`

\- `cams\_aurn\_pm25\_validation\_jun2023\_hourly.csv`

\- `cams\_aurn\_pm25\_validation\_jun2023\_concentration\_bands.csv`

\- `cams\_aurn\_pm25\_validation\_jun2023\_daily.csv`

\- `cams\_aurn\_pm25\_validation\_jun2023\_worst\_errors.csv`



\## 12. Final Conclusion



June 2023 CAMS PM2.5 validation achieved an overall MAE of 2.7482 µg/m³ and RMSE of 3.7198 µg/m³ against Bloomsbury.



However, June 12 showed a substantial and independently corroborated deterioration across three AURN stations.



The disagreement is time-varying rather than a simple constant bias. Spatial and timestamp sensitivity tests did not eliminate it.



The original observations and methodology have therefore been retained, with the June 12 event documented as a limitation in the CAMS-versus-monitor validation.



Further investigation would be required to establish the exact cause.



