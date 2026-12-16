

\# October 2023 CAMS–AURN NO₂ Validation Notes



\## 1. Overview



This document records the validation of October 2023 hourly nitrogen dioxide (NO₂) concentrations from the Copernicus Atmosphere Monitoring Service (CAMS) against ratified observations from the UK Automatic Urban and Rural Network (AURN).



The comparison uses the CAMS ensemble validated reanalysis at model level 0 and the London Bloomsbury AURN monitoring station (CLL2).



The purpose is to evaluate timestamp alignment, data coverage, correlation, prediction error, hourly error patterns, concentration-dependent performance, and daily variations.



\*\*Validation period:\*\* 1–31 October 2023  

\*\*Pollutant:\*\* Nitrogen dioxide (NO₂)  

\*\*Unit:\*\* µg/m³  

\*\*CAMS product:\*\* European air quality validated reanalysis  

\*\*CAMS model:\*\* Ensemble  

\*\*CAMS level:\*\* 0  

\*\*AURN station:\*\* London Bloomsbury (CLL2)  

\*\*AURN station code:\*\* UKA00211



\## 2. Source Data



\### CAMS



\- File: `data/raw/cams\_test/cams\_no2\_2023\_10\_ranged.nc`

\- Dataset: `cams-europe-air-quality-reanalyses`

\- Variable: `nitrogen\_dioxide`

\- NetCDF variable: `no2`

\- Model: Ensemble

\- Level: 0

\- Type: Validated reanalysis

\- Temporal resolution: Hourly

\- Expected October records: 744

\- Actual records: 744

\- Units: µg/m³



The CAMS data represents a model grid-cell estimate, not a direct measurement at the AURN monitoring station.



The selected London grid cell uses:



\- Latitude index: 215

\- Longitude index: 248

\- Approximate grid location: 51.55° N, 0.15° W



\### AURN



\- File: `data/raw/uk\_air\_historical/CLL2\_2023\_hourly\_site.csv`

\- Station: London Bloomsbury

\- Station code: CLL2

\- Network identifier: UKA00211

\- Station type: Urban Background

\- Coordinates: 51.522290, -0.125889



The annual AURN file contains 8,760 hourly records.



Status counts:



| Status | Records |

|---|---:|

| Ratified (R) | 8,678 |

| Missing status | 82 |

| Total | 8,760 |



All 8,760 timestamps were successfully parsed.



Only ratified, non-missing and non-negative NO₂ observations were retained for validation.



The original unfiltered AURN records were preserved for diagnosing unmatched timestamps.



\## 3. Timestamp Processing and Alignment



\### CAMS timestamps



CAMS timestamps were read from the NetCDF time coordinate.



The time units were:



`hours since 2023-10-1 00:00:00`



The timestamps were converted to UTC.



Observed CAMS timestamp range:



\- Start: 2023-10-01 00:00:00 UTC

\- End: 2023-10-31 23:00:00 UTC



\### AURN timestamps



The AURN source uses GMT hour-ending timestamps.



The following processing was applied:



1\. Parse the date and time values.

2\. Handle `24:00` by advancing to midnight of the following day.

3\. Subtract one hour to convert hour-ending timestamps to the corresponding hourly timestamp.

4\. Localize the resulting timestamps to UTC.



The adjustment was applied exactly once.



\### Alignment comparison



Three possible CAMS timestamp alignments were evaluated:



\- CAMS shifted one hour earlier (-1 hour).

\- CAMS timestamps unchanged (0 hours).

\- CAMS shifted one hour later (+1 hour).



All three comparisons produced 743 matched observations.



| Alignment | Matched records | Correlation | MAE (µg/m³) | RMSE (µg/m³) | Bias (µg/m³) |

|---|---:|---:|---:|---:|---:|

| -1 hour | 743 | 0.6723 | 8.8112 | 11.7734 | +3.5294 |

| Unchanged | 743 | 0.7170 | 8.2960 | 11.0588 | +3.5168 |

| +1 hour | 743 | 0.6929 | 8.5623 | 11.4437 | +3.5069 |



\*\*Selected alignment: Unchanged timestamps (0 hours).\*\*



The unchanged alignment achieved:



\- Highest correlation.

\- Lowest MAE.

\- Lowest RMSE.



The number of matched observations was identical across all three comparisons, making the performance comparison directly comparable.



The unchanged timestamp convention is retained for October and is consistent with the established working convention used in the other monthly validations.



This empirical comparison does not independently establish the exact physical averaging interval represented by each CAMS timestamp.



\## 4. Missing Observation Diagnosis



There was one unmatched CAMS observation.



| Timestamp (UTC) | CAMS NO₂ (µg/m³) | AURN status | AURN NO₂ |

|---|---:|---|---|

| 2023-10-18 09:00 | 25.7618 | Missing | Missing |



The corresponding raw AURN record exists, but its NO₂ value and status are missing.



Unmatched record diagnosis:



| Category | Records |

|---|---:|

| Unmatched CAMS records with a raw AURN record | 1 |

| Unmatched CAMS records without a raw AURN record | 0 |

| Total unmatched CAMS records | 1 |



The missing AURN value was not replaced with zero, interpolated, or otherwise imputed.



The observation was excluded from the direct CAMS–AURN comparison.



\## 5. Overall Validation Results



| Metric | Result |

|---|---:|

| CAMS records | 744 |

| Ratified usable AURN records in 2023 | 8,678 |

| Matched October records | 743 |

| Match coverage | 99.87% |

| Correlation | 0.7170 |

| MAE | 8.2960 µg/m³ |

| RMSE | 11.0588 µg/m³ |

| Mean bias (CAMS − AURN) | +3.5168 µg/m³ |



\### Interpretation



The October comparison achieved 99.87% temporal match coverage.



The correlation of 0.717 indicates a moderately strong positive association between CAMS and AURN hourly NO₂ concentrations.



The positive mean bias indicates that CAMS generally reported higher concentrations than the AURN station during the matched hours.



The MAE of 8.2960 µg/m³ represents the average absolute difference between the matched CAMS and AURN observations.



The RMSE of 11.0588 µg/m³ gives greater weight to larger errors.



These results should be interpreted as a comparison between a CAMS grid-cell estimate and an individual urban-background monitoring station, rather than as a direct measurement-to-measurement comparison at an identical spatial scale.



\## 6. Error by Hour of Day



Hourly error statistics were calculated using the matched observations.



Bias is defined as:



`CAMS NO₂ − AURN NO₂`



Positive bias indicates CAMS overestimation, while negative bias indicates CAMS underestimation.



| Hour (UTC) | Observations | MAE | RMSE | Bias |

|---:|---:|---:|---:|---:|

| 00 | 31 | 8.8445 | 10.8990 | +6.0727 |

| 01 | 31 | 7.3486 | 9.6386 | +5.6760 |

| 02 | 31 | 5.1082 | 6.8175 | +3.2611 |

| 03 | 31 | 5.6641 | 7.3038 | +1.3967 |

| 04 | 31 | 4.5161 | 6.0431 | +2.6243 |

| 05 | 31 | 4.6633 | 6.1860 | +0.6317 |

| 06 | 31 | 7.0729 | 9.5684 | +1.7449 |

| 07 | 31 | 7.8883 | 10.6603 | +3.9962 |

| 08 | 31 | 7.5596 | 9.6339 | +3.1409 |

| 09 | 30 | 7.2845 | 9.2489 | +0.9714 |

| 10 | 31 | 6.7254 | 8.6824 | -2.6989 |

| 11 | 31 | 5.6720 | 7.6934 | -3.0672 |

| 12 | 31 | 6.9557 | 9.9520 | -3.6509 |

| 13 | 31 | 6.2607 | 8.1135 | -3.4900 |

| 14 | 31 | 6.0094 | 7.7920 | -3.4687 |

| 15 | 31 | 6.3667 | 7.8780 | -2.4625 |

| 16 | 31 | 7.4158 | 9.2091 | +1.5480 |

| 17 | 31 | 10.3062 | 12.4003 | +7.7424 |

| 18 | 31 | 13.4143 | 16.2074 | +11.3341 |

| 19 | 31 | 15.0207 | 17.7997 | +12.6233 |

| 20 | 31 | 13.3491 | 16.5517 | +12.1008 |

| 21 | 31 | 13.5126 | 17.0378 | +11.9878 |

| 22 | 31 | 12.0313 | 14.4939 | +9.7053 |

| 23 | 31 | 10.0826 | 12.2250 | +6.6018 |



\### Hourly findings



The largest hourly MAE occurred at 19:00 UTC:



\- MAE: 15.0207 µg/m³

\- RMSE: 17.7997 µg/m³

\- Bias: +12.6233 µg/m³



A clear change in bias direction is visible throughout the day:



\- Overnight and early morning hours generally show positive bias.

\- Hours from 10:00 to 15:00 generally show negative bias.

\- The evening period from 17:00 to 23:00 shows substantial positive bias.



The evening overestimation is an important pattern to investigate in subsequent analysis.



\## 7. Error by AURN Concentration Band



The matched observations were grouped according to their AURN NO₂ concentration.



| AURN concentration band (µg/m³) | Observations | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|

| 0–10 | 71 | 3.9437 | 5.4718 | +3.6406 |

| 10–20 | 274 | 6.2335 | 8.6530 | +4.6152 |

| 20–40 | 315 | 10.3022 | 13.0111 | +3.8782 |

| 40–60 | 78 | 11.4454 | 13.5572 | -2.0532 |

| 60–100 | 5 | 7.6114 | 10.6038 | +5.6891 |



\### Concentration-band findings



The largest MAE occurred in the 40–60 µg/m³ band, at 11.4454 µg/m³.



The 20–40 µg/m³ band contained the largest number of observations (315) and had an MAE of 10.3022 µg/m³.



Only five observations were available in the 60–100 µg/m³ band. Its statistics should therefore be treated cautiously.



The bias changes direction in the 40–60 µg/m³ band, where CAMS slightly underestimates AURN on average.



\## 8. Worst 15 Individual Hours



The following table lists the 15 largest absolute differences between CAMS and AURN.



| Timestamp (UTC) | CAMS NO₂ | AURN NO₂ | Error | Absolute error |

|---|---:|---:|---:|---:|

| 2023-10-25 19:00 | 75.2412 | 35.8380 | +39.4032 | 39.4032 |

| 2023-10-27 07:00 | 55.3906 | 21.3606 | +34.0300 | 34.0300 |

| 2023-10-30 21:00 | 61.1094 | 27.3378 | +33.7715 | 33.7715 |

| 2023-10-26 20:00 | 62.4558 | 29.5528 | +32.9030 | 32.9030 |

| 2023-10-26 19:00 | 66.9714 | 34.1266 | +32.8449 | 32.8449 |

| 2023-10-09 21:00 | 62.5938 | 29.7883 | +32.8054 | 32.8054 |

| 2023-10-09 22:00 | 58.4312 | 26.8549 | +31.5763 | 31.5763 |

| 2023-10-27 08:00 | 60.8138 | 29.8600 | +30.9538 | 30.9538 |

| 2023-10-30 20:00 | 62.7031 | 32.0139 | +30.6893 | 30.6893 |

| 2023-10-20 18:00 | 54.0791 | 23.9270 | +30.1521 | 30.1521 |

| 2023-10-31 21:00 | 49.6716 | 19.5987 | +30.0729 | 30.0729 |

| 2023-10-10 00:00 | 50.0343 | 21.3768 | +28.6575 | 28.6575 |

| 2023-10-31 20:00 | 53.6284 | 25.2275 | +28.4009 | 28.4009 |

| 2023-10-08 12:00 | 22.7113 | 50.7300 | -28.0187 | 28.0187 |

| 2023-10-26 21:00 | 57.4231 | 29.4528 | +27.9703 | 27.9703 |



Most of the largest errors are CAMS overestimates. However, the October 8 observation at 12:00 UTC is a notable underestimation.



These observations were retained. No outlier removal was applied.



\## 9. Worst 10 Days



Daily statistics were calculated from the matched hourly observations.



| Date | Observations | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|

| 2023-10-27 | 24 | 15.1996 | 17.5031 | +14.5050 |

| 2023-10-30 | 24 | 13.2987 | 16.7380 | +3.8566 |

| 2023-10-09 | 24 | 12.6934 | 16.0004 | +3.6958 |

| 2023-10-31 | 24 | 12.2232 | 14.9613 | +10.3484 |

| 2023-10-02 | 24 | 12.1373 | 13.7122 | +10.7240 |

| 2023-10-26 | 24 | 11.8665 | 15.7195 | +11.8151 |

| 2023-10-25 | 24 | 11.4005 | 15.0720 | +2.3325 |

| 2023-10-08 | 24 | 11.1990 | 13.8481 | +7.2978 |

| 2023-10-20 | 24 | 10.8729 | 14.3429 | +10.4760 |

| 2023-10-16 | 24 | 10.7452 | 11.7019 | +1.8293 |



October 27 was the worst-performing day:



\- MAE: 15.1996 µg/m³

\- RMSE: 17.5031 µg/m³

\- Bias: +14.5050 µg/m³



All ten days shown have 24 matched hourly observations.



\## 10. Data Quality and Processing Decisions



The following decisions were maintained throughout the October validation:



1\. Only ratified AURN observations were used.

2\. Missing AURN NO₂ values were not replaced with zero.

3\. Missing observations were not interpolated.

4\. Negative NO₂ values were excluded from usable validation records.

5\. The original AURN records were retained for unmatched-record diagnosis.

6\. No outliers were removed.

7\. CAMS timestamps were compared using -1, 0 and +1 hour shifts.

8\. The unchanged timestamp alignment was selected based on the October comparison results.

9\. All validation metrics were calculated using matched CAMS–AURN observations.



\## 11. Limitations



\### Spatial representativeness



CAMS provides a grid-cell estimate, while AURN provides a point measurement at London Bloomsbury.



Differences may reflect spatial representativeness as well as model error.



\### Temporal interpretation



The unchanged timestamp alignment performed best in the October comparison. However, this does not prove the precise physical averaging interval associated with the CAMS timestamp.



\### Missing AURN observation



One October CAMS record could not be matched to a usable ratified AURN NO₂ observation because the corresponding raw AURN value and status were missing.



\### Monthly scope



These results describe October 2023 only. They should not be treated as a complete assessment of CAMS performance across all seasons or locations.



\### Model interpretation



Correlation, MAE, RMSE and bias describe different aspects of agreement. A relatively high correlation does not necessarily imply low absolute error.



\## 12. Output Files



\### Main validation output



`data/processed/cams\_aurn\_no2\_validation\_oct2023.csv`



Contains the matched October CAMS–AURN observations used in the main validation.



\### Alignment diagnostic outputs



`data/processed/cams\_aurn\_alignment\_diagnostic\_oct2023.csv`



Contains the comparison of the three timestamp alignments.



`data/processed/cams\_aurn\_alignment\_oct2023\_shift\_-1h.csv`



Contains matched observations with CAMS shifted one hour earlier.



`data/processed/cams\_aurn\_alignment\_oct2023\_shift\_+0h.csv`



Contains matched observations using unchanged CAMS timestamps.



`data/processed/cams\_aurn\_alignment\_oct2023\_shift\_+1h.csv`



Contains matched observations with CAMS shifted one hour later.



\### Additional diagnostic outputs



`data/processed/cams\_aurn\_alignment\_oct2023\_same\_timestamp.csv`



Contains the same-timestamp matched validation data.



`data/processed/cams\_aurn\_alignment\_oct2023\_hourly.csv`



Contains hourly error statistics.



`data/processed/cams\_aurn\_alignment\_oct2023\_concentration\_bands.csv`



Contains error statistics grouped by AURN concentration band.



`data/processed/cams\_aurn\_alignment\_oct2023\_daily.csv`



Contains daily validation statistics.



\## 13. Final October Conclusion



October 2023 CAMS NO₂ data achieved 99.87% match coverage against ratified AURN observations from London Bloomsbury.



The unchanged timestamp alignment performed best among the three tested options, achieving a correlation of 0.7170, MAE of 8.2960 µg/m³ and RMSE of 11.0588 µg/m³.



CAMS showed an overall positive bias of 3.5168 µg/m³. The strongest overestimation occurred during the evening, particularly around 19:00 UTC. October 27 was the worst-performing day.



One missing AURN observation was identified and excluded without imputation. No outliers were removed.



The October validation is complete, and its results are documented for use in the broader 2023 CAMS NO₂ assessment.



