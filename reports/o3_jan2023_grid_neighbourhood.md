\# O₃ CAMS–AURN Grid-Neighbourhood Validation — January 2023



\## 1. Purpose



This analysis evaluates the original CAMS grid cell and its eight surrounding cells against ratified AURN ozone observations for January 2023.



The objective is to examine spatial variation in CAMS ozone concentrations and determine how the neighbouring cells compare with the original reference cell.



This is a diagnostic comparison. It does not change the selected reference cell or modify the underlying data.



\## 2. Data sources and configuration



\*\*CAMS archive:\*\*



`data/raw/cams\_test/cams\_o3\_2023\_01\_ranged.nc`



\*\*AURN source:\*\*



`data/raw/uk\_air\_historical/CLL2\_2023\_hourly\_site.csv`



| Setting | Value |

|---|---|

| Pollutant | Ozone (O₃) |

| Period | January 2023 |

| AURN station | Bloomsbury (CLL2) |

| CAMS variable | `o3` |

| CAMS original cell | `(215, 248)` |

| Original cell coordinates | 51.55°N, 0.15°W |

| CAMS units | µg/m³ |

| AURN units | µg/m³ |

| Grid cells evaluated | 9 |



The nine-cell neighbourhood consists of latitude indices 214–216 and longitude indices 247–249.



\## 3. Validation methodology



The established CAMS–AURN validation conventions were retained:



\- AURN ozone values and status were read from columns 14 and 15, respectively.

\- Only ratified (`R`), numeric, non-negative AURN observations were retained.

\- AURN hour-ending timestamps were converted to corresponding hour-start timestamps and localized to UTC.

\- CAMS timestamps were retained unchanged.

\- CAMS hourly timestamp continuity was checked against the expected January sequence.

\- All nine CAMS cells were matched against the same AURN timestamps.

\- Missing observations were not imputed.

\- No bias correction or artificial timestamp shifting was applied.

\- No CSV output was created.



Metrics calculated for each cell:



\- Matched record count

\- Pearson correlation

\- Mean Absolute Error (MAE)

\- Root Mean Squared Error (RMSE)

\- Mean bias (CAMS − AURN)



\## 4. Data coverage and timestamp verification



| Check | Result |

|---|---:|

| Expected CAMS hourly records | 744 |

| Actual CAMS hourly records | 744 |

| Ratified January AURN observations | 579 |

| Matched hourly observations | 579 |

| Matched coverage of CAMS hours | 77.82% |

| CAMS timestamp continuity | PASS |



CAMS timestamps covered:



`2023-01-01 00:00:00 UTC` to `2023-01-31 23:00:00 UTC`



All 579 ratified AURN observations matched the corresponding CAMS timestamps.



The same 579 matched timestamps were used for all nine grid-cell comparisons.



\## 5. January results for all nine grid cells



| CAMS cell | Latitude | Longitude | Original cell | Matched records | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---|---:|---:|---:|---:|---:|

| 214,247 | 51.4500 | -0.2500 | No | 579 | 0.8435 | 8.3454 | 11.9862 | 0.3735 |

| 214,248 | 51.4500 | -0.1500 | No | 579 | 0.8539 | 8.0168 | 11.8274 | -1.4298 |

| 214,249 | 51.4500 | -0.0500 | No | 579 | 0.8563 | 7.9539 | 11.7622 | -1.3773 |

| 215,247 | 51.5500 | -0.2500 | No | 579 | 0.8117 | 9.1959 | 12.7243 | -0.2667 |

| \*\*215,248\*\* | \*\*51.5500\*\* | \*\*-0.1500\*\* | \*\*Yes\*\* | \*\*579\*\* | \*\*0.8255\*\* | \*\*9.0709\*\* | \*\*12.6538\*\* | \*\*-2.4412\*\* |

| 215,249 | 51.5500 | -0.0500 | No | 579 | 0.8301 | 9.2433 | 12.7824 | -3.3661 |

| 216,247 | 51.6500 | -0.2500 | No | 579 | 0.7701 | 10.3684 | 13.6147 | 2.3654 |

| 216,248 | 51.6500 | -0.1500 | No | 579 | 0.7701 | 10.2892 | 13.5893 | 1.1545 |

| 216,249 | 51.6500 | -0.0500 | No | 579 | 0.7714 | 10.2323 | 13.6070 | 0.3131 |



All concentrations and error metrics are in µg/m³.



\## 6. January RMSE ranking



| Rank | CAMS cell | Original cell | Correlation | MAE | RMSE | Bias |

|---:|---|---|---:|---:|---:|---:|

| 1 | 214,249 | No | 0.8563 | 7.9539 | 11.7622 | -1.3773 |

| 2 | 214,248 | No | 0.8539 | 8.0168 | 11.8274 | -1.4298 |

| 3 | 214,247 | No | 0.8435 | 8.3454 | 11.9862 | 0.3735 |

| 4 | 215,248 | Yes | 0.8255 | 9.0709 | 12.6538 | -2.4412 |

| 5 | 215,247 | No | 0.8117 | 9.1959 | 12.7243 | -0.2667 |

| 6 | 215,249 | No | 0.8301 | 9.2433 | 12.7824 | -3.3661 |

| 7 | 216,248 | No | 0.7701 | 10.2892 | 13.5893 | 1.1545 |

| 8 | 216,249 | No | 0.7714 | 10.2323 | 13.6070 | 0.3131 |

| 9 | 216,247 | No | 0.7701 | 10.3684 | 13.6147 | 2.3654 |



The lowest January RMSE was obtained by cell `(214,249)`:



\- RMSE: 11.7622 µg/m³

\- MAE: 7.9539 µg/m³

\- Correlation: 0.8563



The original cell `(215,248)` had:



\- RMSE: 12.6538 µg/m³

\- MAE: 9.0709 µg/m³

\- Correlation: 0.8255

\- Bias: -2.4412 µg/m³



\## 7. Spatial interpretation



The southernmost grid row (latitude index 214, approximately 51.45°N) produced the three lowest RMSE values.



The northernmost row (latitude index 216, approximately 51.65°N) produced the three highest RMSE values.



This indicates meaningful spatial variation in the CAMS ozone field around the original reference cell.



The best-performing cell was a neighbouring cell, not the original reference cell. This is an important diagnostic finding, but it does not establish that the neighbouring cell is universally more representative of the AURN station.



The comparison covers January 2023 only. It does not establish a full-year spatial ranking.



\## 8. Interpretation and limitations



The comparison demonstrates that:



\- All nine cells were evaluated using identical matched timestamps.

\- The original cell's metrics agree with the independent January validation results.

\- Spatial choice affects the resulting validation metrics.

\- The southernmost row performed better than the northernmost row during this month.

\- The best-performing neighbouring cell does not justify changing the project's established reference cell.



The results do not establish the precise cause of the spatial differences or the CAMS–AURN discrepancies.



\## 9. Conclusion



The January 2023 O₃ nine-cell grid-neighbourhood comparison completed successfully.



All 744 CAMS hourly records passed timestamp continuity checks. A total of 579 ratified AURN observations were matched and used to evaluate all nine grid cells.



Cell `(214,249)` achieved the lowest January RMSE of 11.7622 µg/m³. The original reference cell `(215,248)` retained an RMSE of 12.6538 µg/m³.



The original reference cell remains unchanged. No neighbouring cell was substituted, and no source observations or timestamps were modified.



\*\*Analysis status:\*\* Complete.



\*\*Period:\*\* January 2023 only.



\*\*Grid cells evaluated:\*\* Nine.



\*\*Output:\*\* Terminal results only; no CSV files created.



\*\*Source data modification:\*\* None.



