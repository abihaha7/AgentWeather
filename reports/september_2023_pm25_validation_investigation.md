

\# September 2023 CAMS–AURN PM2.5 Validation and Anomaly Investigation



\## 1. Overview



This report documents the September 2023 validation of CAMS European air-quality reanalysis PM2.5 against ratified hourly observations from the UK Automatic Urban and Rural Network (AURN).



The investigation evaluates:



\- Overall CAMS–AURN agreement.

\- Hourly and daily error patterns.

\- Performance across AURN concentration bands.

\- Sensitivity to alternative timestamp alignments.

\- Large-error episodes across September.

\- Whether discrepancies are specific to Bloomsbury or also appear at Camden and Marylebone.



The purpose is to assess the reliability and limitations of the CAMS data for the selected London grid cell. The investigation does not assume that CAMS and individual monitoring stations should produce identical measurements.



\## 2. Data sources and configuration



\### CAMS



\- Dataset: CAMS European air-quality reanalyses.

\- Product: Validated reanalysis.

\- Model selection used in the download: Ensemble.

\- Vertical level: 0.

\- Variable: PM2.5 (`pm2p5`).

\- Units: µg/m³.

\- Period: September 2023.

\- Selected grid cell: latitude index 215, longitude index 248.

\- Approximate grid-cell coordinates: 51.55°N, 0.15°W.



The original selected grid cell was retained throughout the investigation. Alternative cells were not substituted simply to improve validation metrics.



\### AURN



The primary comparison station was Bloomsbury:



\- Station: Bloomsbury (CLL2).

\- File: `data/raw/uk\_air\_historical/CLL2\_2023\_hourly\_site.csv`.

\- PM2.5 value column: 17.

\- PM2.5 status column: 18.



Two additional stations were used for the anomaly investigation:



| Station | File | PM2.5 value column | Status column |

|---|---|---:|---:|

| Bloomsbury | CLL2\_2023\_hourly\_site.csv | 17 | 18 |

| Camden | CA1\_2023.csv | 14 | 15 |

| Marylebone | MY1\_2023.csv | 20 | 21 |



AURN records were read after skipping the first four rows of metadata.



Only observations with ratified status `R`, valid numeric PM2.5 values, and nonnegative concentrations were retained.



\## 3. Timestamp handling and matching



AURN timestamps use the `DD-MM-YYYY` date format and include hour-ending notation.



The timestamp-processing procedure was:



1\. Parse the date and time.

2\. Convert `24:00` to `00:00` on the following calendar day.

3\. Subtract exactly one hour to apply the established comparison convention.

4\. Localize the resulting timestamps to UTC.

5\. Match CAMS and AURN observations using the resulting UTC timestamps.



Missing or invalid AURN measurements were not replaced with zero and were not imputed for validation.



\### September timestamp sensitivity



Three alignments were evaluated using the same CAMS observations and a common set of timestamps.



| CAMS/AURN alignment | Matched observations | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|

| -1 hour | 720 | 0.7870 | 3.8611 | 6.5235 | +1.4850 |

| 0 hours | 720 | 0.7890 | 3.7984 | 6.4922 | +1.4784 |

| +1 hour | 720 | 0.7687 | 3.9934 | 6.7794 | +1.4725 |



The zero-hour alignment produced the highest correlation and the lowest MAE and RMSE.



The +1-hour alignment produced a marginally lower absolute bias, but its other performance measures were worse.



\*\*Decision:\*\* Retain the established zero-hour comparison convention.



This is an empirical choice based on the September comparison. It does not independently prove the exact physical measurement interval represented by either dataset.



\## 4. Overall September validation



The September validation contained:



| Measure | Result |

|---|---:|

| CAMS observations | 720 |

| Ratified Bloomsbury observations | 720 |

| Matched observations | 720 |

| Coverage | 100% |

| Correlation | 0.7890 |

| MAE | 3.7984 µg/m³ |

| RMSE | 6.4922 µg/m³ |

| Mean bias | +1.4784 µg/m³ |



The positive overall bias indicates that CAMS was higher than Bloomsbury on average.



However, the overall statistics conceal substantial variation between individual days and hours.



\## 5. Hourly error behaviour



CAMS generally overestimated Bloomsbury PM2.5 during September.



The highest hourly mean absolute errors occurred around the early morning period, particularly 04:00–08:00 UTC.



The lowest hourly errors were generally observed around 14:00–15:00 UTC.



The mean bias was particularly positive during:



\- 06:00 UTC: approximately +3.732 µg/m³.

\- 07:00 UTC: approximately +4.259 µg/m³.

\- 08:00 UTC: approximately +3.859 µg/m³.



At 23:00 UTC, the mean bias was slightly negative.



These patterns indicate that the disagreement was time-dependent rather than a uniform offset throughout the day.



\## 6. Performance across concentration bands



The following bands are based on observed AURN PM2.5 concentrations. They are concentration ranges, not AQI categories.



| AURN PM2.5 band (µg/m³) | Observations | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|

| 0–5 | 192 | 1.8730 | 2.4443 | +1.7853 |

| 5–10 | 295 | 2.1182 | 3.5310 | +0.6757 |

| 10–15 | 101 | 7.8006 | 10.6820 | +5.8205 |

| 15–25 | 92 | 5.3915 | 7.6277 | +2.4547 |

| 25–50 | 30 | 9.0249 | 10.8165 | -3.1883 |

| 50+ | 10 | 19.5716 | 22.6602 | -19.5716 |



The errors were substantially larger in the higher observed concentration bands.



At concentrations above 25 µg/m³, the bias became negative, indicating that CAMS tended to underestimate the larger observed values in those bands.



The 50+ band contained only ten observations, so its statistics should be interpreted cautiously.



\## 7. Daily validation performance



The five days with the largest daily MAE were:



| Date | Matched observations | CAMS mean | AURN mean | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|---:|

| September 8 | 24 | 29.0880 | 14.8851 | 16.0305 | 17.5033 | +14.2029 |

| September 6 | 24 | 29.9810 | 19.9766 | 11.4939 | 13.1246 | +10.0044 |

| September 10 | 24 | 25.8442 | 33.4819 | 10.2521 | 15.1300 | -7.6377 |

| September 9 | 24 | 25.6175 | 17.3468 | 9.8423 | 13.4457 | +8.2707 |

| September 7 | 24 | 33.9916 | 27.5590 | 7.6780 | 8.7427 | +6.4326 |



September 8 had the largest daily error and a substantial positive bias.



September 10 behaved differently: CAMS underestimated the daily mean despite large hourly discrepancies in both directions.



This variation justified investigating the five dates individually rather than treating September as one consistent error episode.



\## 8. Three-station anomaly investigation



\### Method



CAMS observations from the original grid cell were compared with ratified hourly PM2.5 measurements from:



\- Bloomsbury.

\- Camden.

\- Marylebone.



The same timestamp-processing convention and station-specific column positions were retained.



The investigation covered September 6–10. Each station was evaluated independently against the same CAMS grid-cell series.



\### September 6



| Station | Matches | CAMS mean | AURN mean | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|---:|---:|

| Bloomsbury | 24 | 29.9810 | 19.9766 | 0.5026 | 11.4939 | 13.1246 | +10.0044 |

| Camden | 24 | 29.9810 | 23.0417 | 0.4264 | 9.2658 | 10.6453 | +6.9393 |

| Marylebone | 24 | 29.9810 | 25.1667 | 0.4551 | 7.6432 | 9.7508 | +4.8143 |



All three stations showed positive bias.



The discrepancy was therefore not exclusive to Bloomsbury. However, its magnitude varied between stations.



Correlations were relatively weak across all three locations.



\### September 7



| Station | Matches | CAMS mean | AURN mean | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|---:|---:|

| Bloomsbury | 24 | 33.9916 | 27.5590 | 0.8960 | 7.6780 | 8.7427 | +6.4326 |

| Camden | 22 | 35.6999 | 33.5909 | 0.6658 | 8.4810 | 9.8983 | +2.1090 |

| Marylebone | 24 | 33.9916 | 34.9167 | 0.8235 | 5.9666 | 7.5951 | -0.9250 |



Bloomsbury and Camden showed positive bias, whereas Marylebone showed a small negative bias.



The two missing Camden matches were retained as missing observations rather than imputed.



The results show that agreement was station-dependent even on the same date.



\### September 8



| Station | Matches | CAMS mean | AURN mean | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|---:|---:|

| Bloomsbury | 24 | 29.0880 | 14.8851 | 0.0669 | 16.0305 | 17.5033 | +14.2029 |

| Camden | 24 | 29.0880 | 24.0417 | 0.0502 | 11.1951 | 13.8803 | +5.0463 |

| Marylebone | 24 | 29.0880 | 21.8333 | 0.1719 | 10.3374 | 12.5330 | +7.2547 |



All three stations showed positive bias and very weak hourly correlation with CAMS.



The large disagreement was not limited to one monitoring station.



\### September 9



| Station | Matches | CAMS mean | AURN mean | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|---:|---:|

| Bloomsbury | 24 | 25.6175 | 17.3468 | -0.1205 | 9.8423 | 13.4457 | +8.2707 |

| Camden | 24 | 25.6175 | 22.5000 | 0.2297 | 8.2738 | 10.4792 | +3.1175 |

| Marylebone | 24 | 25.6175 | 22.3333 | 0.1625 | 7.3738 | 9.7723 | +3.2841 |



All three stations showed positive daily bias.



The hourly comparison revealed that this was not a constant overestimation: CAMS was higher during much of the morning but lower than the station observations during some late-evening hours.



For example, at 23:00 UTC, CAMS was approximately 27.66 µg/m³, compared with approximately 41.86 at Bloomsbury, 49 at Camden, and 41 at Marylebone.



\### September 10



| Station | Matches | CAMS mean | AURN mean | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|---:|---:|

| Bloomsbury | 24 | 25.8442 | 33.4819 | 0.8970 | 10.2521 | 15.1300 | -7.6377 |

| Camden | 24 | 25.8442 | 31.9583 | 0.8842 | 8.9774 | 12.5180 | -6.1141 |

| Marylebone | 24 | 25.8442 | 35.5833 | 0.9110 | 10.6195 | 16.6048 | -9.7391 |



All three stations showed negative daily bias.



The hourly analysis identified particularly large underestimation during the early morning.



At 03:00 UTC:



\- CAMS: approximately 34.92 µg/m³.

\- Bloomsbury: approximately 71.96 µg/m³.

\- Camden: approximately 62 µg/m³.

\- Marylebone: approximately 79 µg/m³.



By approximately 10:00 UTC, CAMS and station observations were much closer.



The strong hourly correlations indicate that the temporal patterns were more closely aligned on this date, despite the substantial underestimation of the early-morning peak.



\## 9. Hourly interpretation of the major episodes



The hourly investigations of September 8–10 revealed distinct patterns.



\### September 8



CAMS substantially overestimated during much of the morning, particularly around 07:00–10:00 UTC.



At 08:00 UTC, CAMS was approximately 44.01 µg/m³, compared with:



\- Bloomsbury: 14.245 µg/m³.

\- Camden: 20 µg/m³.

\- Marylebone: 27 µg/m³.



\### September 9



CAMS overestimated during much of the morning.



However, the late-evening comparison showed the opposite direction, with station measurements considerably higher than CAMS.



This explains why the daily bias alone does not fully describe the hourly disagreement.



\### September 10



CAMS underestimated the early-morning peak across all three stations.



The largest recorded discrepancy in the investigation occurred at 03:00 UTC, when CAMS was approximately 34.92 µg/m³ compared with Marylebone's 79 µg/m³.



The difference became considerably smaller later in the morning.



\## 10. Overall findings



The investigation supports the following conclusions:



1\. September's overall validation coverage was complete, with 720 matched hourly observations.

2\. The zero-hour timestamp alignment performed best on correlation, MAE, and RMSE.

3\. CAMS generally overestimated at lower observed concentrations, while underestimation became more evident in the highest concentration bands.

4\. September 6 showed positive bias across all three stations.

5\. September 7 showed station-dependent bias.

6\. September 8 showed substantial overestimation across all three stations.

7\. September 9 showed positive daily bias but hourly reversals.

8\. September 10 showed substantial early-morning underestimation across all three stations.

9\. The largest discrepancies were not exclusive to Bloomsbury.

10\. The magnitude and direction of errors varied by date, hour, concentration, and monitoring station.



The additional station comparisons provide evidence that the discrepancies are not simply a Bloomsbury-specific issue.



They also demonstrate that the selected CAMS grid cell does not represent all three monitoring locations equally well.



\## 11. Limitations and unresolved questions



This investigation identifies the observed patterns but does not establish their exact physical or technical cause.



Potential contributing factors include:



\- Spatial differences between a CAMS grid-cell estimate and individual monitoring locations.

\- Local emissions and near-road influences.

\- Differences in spatial and temporal representativeness.

\- Variations in observed concentration levels and their hourly evolution.



These are possible explanations, not confirmed causes.



The three AURN stations are not interchangeable measurements of the same exact location. Their different local environments and measurement characteristics must be considered.



September 7 Camden also had only 22 matched observations, rather than 24.



The investigation does not justify changing the selected CAMS grid cell, modifying the original observations, or changing the timestamp convention.



\## 12. Final decision



\*\*September 2023 validation is accepted with documented limitations.\*\*



The original CAMS grid cell (215,248), ratified AURN filtering, and zero-hour comparison convention are retained.



The September discrepancy is considered investigated, but its precise cause remains unresolved.



No source observations were altered to improve the validation metrics.



The findings should be considered when interpreting September performance and when evaluating the suitability of CAMS PM2.5 as an input to the wider forecasting pipeline.



\## 13. Output files



\### Validation outputs



\- `data/processed/cams\_aurn\_pm25\_validation\_sep2023.csv`

\- `data/processed/cams\_aurn\_pm25\_validation\_sep2023\_hourly.csv`

\- `data/processed/cams\_aurn\_pm25\_validation\_sep2023\_concentration\_bands.csv`

\- `data/processed/cams\_aurn\_pm25\_validation\_sep2023\_daily.csv`

\- `data/processed/cams\_aurn\_pm25\_validation\_sep2023\_worst\_errors.csv`



\### Timestamp sensitivity outputs



\- `data/processed/cams\_aurn\_alignment\_sep2023\_shift\_-1h.csv`

\- `data/processed/cams\_aurn\_alignment\_sep2023\_shift\_+0h.csv`

\- `data/processed/cams\_aurn\_alignment\_sep2023\_shift\_+1h.csv`

\- `data/processed/cams\_aurn\_alignment\_diagnostic\_sep2023.csv`



\### Three-station investigation outputs



\- `data/processed/cams\_aurn\_pm25\_sep06\_07\_three\_station\_summary.csv`

\- `data/processed/cams\_aurn\_pm25\_sep06\_07\_three\_station\_hourly.csv`

\- `data/processed/cams\_aurn\_pm25\_sep08\_10\_three\_station\_summary.csv`

\- `data/processed/cams\_aurn\_pm25\_sep08\_10\_three\_station\_hourly.csv`



\## 14. Reproducibility



The principal scripts used for the September work were:



\- `validate\_cams\_aurn\_pm25\_sep2023.py`

\- `compare\_cams\_aurn\_pm25\_alignment\_sep2023.py`

\- `investigate\_sep08\_10\_pm25\_aurn\_stations.py`



The three-station script was subsequently adapted to investigate September 6–7. The same CAMS source, station files, filtering rules, timestamp convention, and grid cell were retained.



All reported comparisons were calculated from matched hourly observations. Missing observations were not filled with artificial values.



