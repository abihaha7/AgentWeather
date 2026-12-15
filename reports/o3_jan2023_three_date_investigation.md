\# O₃ CAMS–AURN Targeted Investigation — January 2023



\## 1. Purpose



This investigation examines the CAMS–AURN ozone discrepancies on three specific dates:



\- 24 January 2023

\- 28 January 2023

\- 29 January 2023



The investigation is diagnostic only. It does not modify the source observations, CAMS data, timestamps, or original validation results.



\## 2. Data and validation conventions



\*\*AURN source:\*\* `data/raw/uk\_air\_historical/CLL2\_2023\_hourly\_site.csv`



\*\*CAMS source:\*\* `data/raw/cams\_test/cams\_o3\_2023\_01\_ranged.nc`



\- AURN station: Bloomsbury (CLL2)

\- CAMS variable: `o3`

\- CAMS grid cell: latitude index 215, longitude index 248

\- Grid-cell coordinates: approximately 51.55°N, 0.15°W

\- CAMS units: µg/m³

\- AURN ozone units: `ugm-3`

\- AURN observations retained only when status was `R` and the numeric concentration was nonnegative.

\- CAMS timestamps were retained unchanged.

\- AURN hour-ending timestamps were converted to UTC hour-start timestamps using the established project convention.



The CAMS and AURN ozone measurements use equivalent concentration units. No unit conversion was required.



\## 3. Original January validation results



| Metric | Result |

|---|---:|

| CAMS hourly records | 744 |

| Matched records | 579 |

| CAMS timestamp coverage | 77.82% |

| Correlation | 0.8255 |

| MAE | 9.0709 µg/m³ |

| RMSE | 12.6538 µg/m³ |

| Bias (CAMS − AURN) | −2.4412 µg/m³ |



There were 165 unmatched CAMS timestamps. The unmatched-record diagnostic found missing AURN values/statuses for 164 records and one negative ratified ozone value, which was excluded under the established nonnegative-observation rule.



The original validation output remains preserved at:



`data/processed/cams\_aurn\_o3\_validation\_jan2023.csv`



\## 4. Targeted date findings



\### 24 January 2023



CAMS ozone concentrations were substantially lower than AURN during several early and late hours. The two sources approached one another around parts of the middle of the day.



\### 28 January 2023



The discrepancy was particularly pronounced during the early morning. AURN ozone was approximately 41–50 µg/m³ during several hours when the original CAMS cell remained much lower.



CAMS concentrations increased around the middle of the day, and some neighbouring grid cells approached or exceeded the AURN measurements. The spatial variation did not consistently eliminate the discrepancy.



\### 29 January 2023



CAMS was substantially lower than AURN during some early-morning hours. The values approached one another during parts of the afternoon, although agreement was not consistent across the day.



\## 5. Nine-cell spatial diagnostic



The original CAMS grid cell and its eight surrounding cells were examined for the three selected dates.



The neighbouring cells showed meaningful spatial variation, including north–south concentration gradients.



However, the neighbouring cells did not consistently explain the differences between CAMS and AURN.



The original grid cell was therefore retained. No neighbouring cell was substituted to improve the validation metrics.



\## 6. AURN nitrogen-pollutant diagnostic



Ratified, nonnegative observations for ozone, nitric oxide (NO), nitrogen dioxide (NO₂), and nitrogen oxides (NOx) were examined for the three dates.



There were 71 usable ozone observations and 72 usable observations for each nitrogen pollutant.



Pooled correlations across the selected observations were:



| Pollutant pair | Correlation |

|---|---:|

| Ozone – NO | −0.415 |

| Ozone – NO₂ | −0.762 |

| Ozone – NOx | −0.660 |

| NO – NOx | +0.922 |

| NO₂ – NOx | +0.970 |



The negative ozone relationships with nitrogen pollutants are consistent with common urban atmospheric patterns. The hourly observations also showed coherent changes in ozone and nitrogen pollutant concentrations.



These relationships provide contextual evidence about the station observations. Correlation alone does not prove measurement accuracy or establish the cause of the CAMS–AURN disagreement.



\## 7. Interpretation and limitations



The investigation found:



\- No unit mismatch between CAMS and AURN ozone concentrations.

\- No identified reason to reject the ratified AURN observations.

\- Meaningful spatial variation across the CAMS nine-cell neighbourhood.

\- Persistent disagreements that were not consistently resolved by neighbouring grid cells.

\- Atmospheric relationships among the AURN ozone and nitrogen-pollutant observations that were broadly coherent.



The available diagnostics do not establish the precise cause of the discrepancies. They should therefore be reported as observed model-to-station validation differences rather than attributed to a confirmed instrument, station, or model failure.



\## 8. Conclusion



The three selected dates were investigated without changing the established validation methodology or source data.



The original CAMS grid cell and January validation results are retained. No cherry-picking of neighbouring grid cells, artificial timestamp shifts, imputation, or bias correction was performed.



The discrepancies should be documented as a limitation observed during January 2023 ozone validation.



\*\*Investigation status:\*\* Complete.



\*\*Scope:\*\* 24, 28, and 29 January 2023 only.



\*\*Data modification:\*\* None.



