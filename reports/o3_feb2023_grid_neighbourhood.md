\# February 2023 CAMS–AURN Ozone Grid-Neighbourhood Analysis



\## 1. Objective



Evaluate the February 2023 CAMS ozone reanalysis against ratified hourly AURN ozone observations at Bloomsbury, London, using the established nine-cell neighbourhood surrounding the original CAMS grid cell.



The purpose is to assess spatial variation in model performance, not to select a replacement grid cell based solely on the lowest monthly error.



\## 2. Data sources



\### CAMS



\- Archive: `data/raw/cams\_test/cams\_o3\_2023\_02\_ranged.nc`

\- Variable: `o3`

\- Period: 1–28 February 2023

\- Expected hourly records: 672

\- Units: µg/m³

\- Product: Validated reanalysis, ensemble median, surface level.



\### AURN



\- Source file: `data/raw/uk\_air\_historical/CLL2\_2023\_hourly\_site.csv`

\- Station: Bloomsbury (CLL2)

\- Pollutant: Ozone (O₃)

\- Value column: 14

\- Status column: 15

\- Accepted observations: ratified (`R`), numeric and nonnegative.



AURN timestamps follow the GMT hour-ending convention. The 24:00 rollover was handled before subtracting one hour to obtain UTC hour-start timestamps.



\## 3. Methodology



The original CAMS cell was `(215,248)`, with the following nine-cell neighbourhood:



| Grid row | Grid columns |

|---|---|

| 214 | 247, 248, 249 |

| 215 | 247, 248, 249 |

| 216 | 247, 248, 249 |



The original cell coordinates are approximately 51.55° N, 0.15° W.



The analysis:



1\. Loaded the February CAMS archive and verified the ozone variable and hourly timestamps.

2\. Prepared February AURN ozone observations using the established timestamp conversion.

3\. Retained only ratified, numeric, nonnegative AURN observations.

4\. Matched CAMS and AURN using exact UTC timestamps.

5\. Evaluated all nine CAMS grid cells against the same matched AURN observations.

6\. Calculated correlation, MAE, RMSE and bias for each cell.

7\. Ranked cells by RMSE for spatial comparison.



No AURN observations were imputed. CAMS timestamps were not shifted. No bias correction or modification of source values was applied.



\## 4. Data coverage and timestamp verification



| Check | Result |

|---|---:|

| Expected CAMS hourly records | 672 |

| CAMS records processed | 672 |

| Raw AURN rows | 8,760 |

| Parsed AURN timestamps | 8,760 |

| February AURN records | 672 |

| Ratified February AURN observations | 671 |

| Matched observations per grid cell | 671 |

| Matched coverage of February CAMS hours | 99.85% |



CAMS timestamp continuity passed. The period covered 1 February 2023 00:00 UTC through 28 February 2023 23:00 UTC.



One February AURN hour did not have an accepted ratified ozone observation. It was excluded from matching rather than imputed.



\## 5. Nine-cell results



All nine cells were evaluated against the same 671 matched observations.



| Grid cell | Latitude | Longitude | Correlation | MAE | RMSE | Bias |

|---|---:|---:|---:|---:|---:|---:|

| 214,247 | 51.4500 | -0.2500 | 0.8316 | 10.1437 | 13.2704 | +1.9600 |

| 214,248 | 51.4500 | -0.1500 | 0.8331 | 9.8162 | 13.0460 | +0.1472 |

| 214,249 | 51.4500 | -0.0500 | 0.8320 | 9.8228 | 12.9265 | +0.7457 |

| 215,247 | 51.5500 | -0.2500 | 0.7939 | 11.5732 | 15.0702 | +1.7195 |

| \*\*215,248 (original)\*\* | \*\*51.5500\*\* | \*\*-0.1500\*\* | \*\*0.7967\*\* | \*\*11.2109\*\* | \*\*14.9076\*\* | \*\*-0.3895\*\* |

| 215,249 | 51.5500 | -0.0500 | 0.7964 | 11.3011 | 14.9302 | -1.2090 |

| 216,247 | 51.6500 | -0.2500 | 0.7619 | 13.3914 | 16.8590 | +5.1065 |

| 216,248 | 51.6500 | -0.1500 | 0.7635 | 13.1194 | 16.6702 | +4.1358 |

| 216,249 | 51.6500 | -0.0500 | 0.7603 | 13.0298 | 16.6329 | +3.6403 |



\*MAE, RMSE and bias are in µg/m³. Bias is calculated as CAMS minus AURN.\*



\## 6. RMSE ranking



| Rank | Grid cell | RMSE (µg/m³) |

|---:|---|---:|

| 1 | 214,249 | 12.9265 |

| 2 | 214,248 | 13.0460 |

| 3 | 214,247 | 13.2704 |

| 4 | \*\*215,248 (original)\*\* | \*\*14.9076\*\* |

| 5 | 215,249 | 14.9302 |

| 6 | 215,247 | 15.0702 |

| 7 | 216,249 | 16.6329 |

| 8 | 216,248 | 16.6702 |

| 9 | 216,247 | 16.8590 |



The lowest RMSE was observed at cell `(214,249)`, with an RMSE of 12.9265 µg/m³. The original cell `(215,248)` had an RMSE of 14.9076 µg/m³.



The three cells in row 214 had lower RMSE values than the original cell. The three cells in row 216 had higher RMSE values. This indicates spatial variation in the CAMS–AURN comparison across the neighbourhood.



\## 7. Original-cell consistency check



The original cell `(215,248)` produced:



| Metric | February monthly validation | Nine-cell analysis |

|---|---:|---:|

| Matched observations | 671 | 671 |

| Correlation | 0.7967 | 0.7967 |

| MAE (µg/m³) | 11.2109 | 11.2109 |

| RMSE (µg/m³) | 14.9076 | 14.9076 |

| Bias (µg/m³) | -0.3895 | -0.3895 |



The exact agreement confirms that the original-cell calculation in the nine-cell analysis is consistent with the separate February monthly validation.



\## 8. Interpretation and decision



The nine-cell comparison shows that CAMS ozone performance varies spatially around the Bloomsbury station. The northern row (214) produced lower errors than the original cell for February, while the southern row (216) produced higher errors.



Although cell `(214,249)` had the lowest February RMSE, selecting a different cell based only on one month's results would introduce location-selection bias and break consistency with the established project methodology.



The original CAMS cell `(215,248)` will therefore remain the reference cell. The neighbouring cells are retained as spatial diagnostics, not as replacements.



This analysis evaluates agreement between a gridded model product and a station measurement. It does not establish that the lowest-error cell is universally the most representative location, nor does it independently establish the accuracy of either source.



\## 9. Data integrity and output



\- All nine grid cells were evaluated.

\- CAMS hourly timestamp continuity passed.

\- Exact timestamp matching was used.

\- No missing AURN observations were imputed.

\- No CAMS timestamp shifts were applied.

\- No source values were modified.

\- No bias correction was applied.

\- No CSV files were created by this grid-neighbourhood script.

\- Original CAMS and AURN source files remain unchanged.



\## 10. Conclusion



The February 2023 ozone grid-neighbourhood analysis completed successfully.



All nine CAMS cells were compared against 671 ratified AURN observations. The original cell `(215,248)` reproduced the February monthly validation metrics exactly.



Spatial differences were observed, with cell `(214,249)` producing the lowest RMSE. Nevertheless, the established original cell is retained to preserve methodological consistency and avoid selecting a location based on a single month's performance.



The February nine-cell analysis is complete.



