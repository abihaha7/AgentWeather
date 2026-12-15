\# AgentWeather — February 2023 O₃ Conflict Investigation



\## 1. Investigation objective



Investigate the substantial disagreement between CAMS ozone reanalysis and ratified AURN Bloomsbury ozone observations on 11 and 12 February 2023.



The investigation examines:



\- Hourly CAMS and AURN ozone observations.

\- All nine cells in the CAMS 3×3 grid neighbourhood.

\- Ratified AURN O₃, NO, NO₂ and NOx observations.

\- Whether the disagreement is isolated to the original CAMS grid cell or occurs across neighbouring cells.

\- Whether the AURN observations show a chemically plausible relationship with nitrogen oxides.



\## 2. Data and methodology



\*\*AURN source:\*\* `data/raw/uk\_air\_historical/CLL2\_2023\_hourly\_site.csv`



\*\*CAMS source:\*\* `data/raw/cams\_test/cams\_o3\_2023\_02\_ranged.nc`



\*\*AURN station:\*\* Bloomsbury (CLL2)



\*\*Original CAMS grid cell:\*\* Row 215, column 248



\*\*Original grid coordinates:\*\* 51.55° N, 0.15° W



\*\*Neighbourhood:\*\* Rows 214–216 and columns 247–249.



All concentrations are expressed in µg/m³.



AURN timestamps were interpreted using the established GMT hour-ending convention, converted to UTC hour-start timestamps, and matched against unchanged CAMS timestamps.



Only ratified (`R`), numeric, nonnegative observations were considered valid. No imputation, timestamp shifting, bias correction, or artificial replacement was applied.



\## 3. CAMS nine-cell investigation



\### 3.1 February 11, 2023



Between approximately 17:00 and 23:00 UTC, CAMS ozone concentrations declined sharply across the nine-cell neighbourhood.



At 21:00 UTC:



\- AURN O₃: 58.37

\- Original CAMS cell (215,248): 0.09

\- Highest neighbouring CAMS value: 4.19



At 22:00 UTC:



\- AURN O₃: 50.99

\- Original CAMS cell (215,248): 0.06

\- Highest neighbouring CAMS value: 4.69



At 23:00 UTC:



\- AURN O₃: 51.19

\- Original CAMS cell (215,248): 0.20

\- Highest neighbouring CAMS value: 4.66



Daily metrics for the original cell:



| Metric | Result |

|---|---:|

| Correlation | -0.4498 |

| MAE | 21.2920 |

| RMSE | 26.8044 |

| Bias (CAMS − AURN) | -15.5042 |



The disagreement was not confined to the original cell. All nine cells showed substantial underestimation during the late-evening collapse.



\### 3.2 February 12, 2023



CAMS ozone remained substantially below AURN during the overnight and morning hours.



At 04:00 UTC:



\- AURN O₃: 54.83

\- Original CAMS cell: 1.10

\- Highest neighbouring CAMS value: 7.48



At 08:00 UTC:



\- AURN O₃: 51.99

\- Original CAMS cell: 4.74

\- Highest neighbouring CAMS value: 19.48



At 10:00 UTC:



\- AURN O₃: 56.28

\- Original CAMS cell: 12.36

\- Highest neighbouring CAMS value: 32.97



CAMS values recovered during the daytime, with considerably closer agreement around 11:00–17:00 UTC.



Daily metrics for the original cell:



| Metric | Result |

|---|---:|

| Correlation | 0.3034 |

| MAE | 31.1198 |

| RMSE | 35.1346 |

| Bias (CAMS − AURN) | -27.4756 |



The nine-cell comparison confirms that the overnight and morning disagreement was not restricted to the original grid cell.



\## 4. AURN nitrogen-oxide investigation



All 48 hourly observations across the two dates were available for each of the four pollutants: O₃, NO, NO₂ and NOx.



\### 4.1 Daily mean concentrations



| Date | O₃ | NO | NO₂ | NOx |

|---|---:|---:|---:|---:|

| 2023-02-11 | 40.021 | 3.707 | 31.157 | 36.842 |

| 2023-02-12 | 47.346 | 1.020 | 21.312 | 22.876 |



\### 4.2 Correlation matrix



| Pollutant | O₃ | NO | NO₂ | NOx |

|---|---:|---:|---:|---:|

| O₃ | 1.000 | -0.509 | -0.826 | -0.749 |

| NO | -0.509 | 1.000 | 0.828 | 0.922 |

| NO₂ | -0.826 | 0.828 | 1.000 | 0.980 |

| NOx | -0.749 | 0.922 | 0.980 | 1.000 |



The negative relationship between ozone and nitrogen oxides is consistent with known atmospheric chemistry, including ozone consumption through reactions involving nitric oxide.



For example, on February 11 at 21:00 UTC:



\- O₃: 58.37

\- NO: 1.01

\- NO₂: 17.62

\- NOx: 19.17



The elevated ozone observation is therefore not obviously chemically implausible.



This relationship supports retaining the ratified AURN observation, but does not independently establish its accuracy.



\## 5. Interpretation



The investigation establishes three important findings:



1\. \*\*Temporal behaviour:\*\* The largest disagreement occurred during the late evening of February 11 and overnight/morning of February 12. CAMS values subsequently recovered during February 12 daytime.

2\. \*\*Spatial behaviour:\*\* The discrepancy appeared across the nine-cell neighbourhood. It was not an isolated failure of the original CAMS cell.

3\. \*\*AURN chemical consistency:\*\* The observed ozone and nitrogen-oxide relationships are chemically plausible. No evidence from this investigation justifies rejecting the ratified AURN observations.



The results indicate a substantial, time-dependent disagreement between the CAMS model field and the AURN station measurements.



The investigation cannot determine the definitive physical cause of this disagreement.



\## 6. Decision



The original CAMS grid cell (215,248) will remain the selected reference cell.



No neighbouring cell will be substituted based on its performance on these two dates. Such selection would introduce post-hoc cell selection and compromise the established validation methodology.



The following remain unchanged:



\- Original CAMS archive and values.

\- Ratified AURN observations.

\- Original timestamps.

\- February validation CSV.

\- Original grid-cell selection.



No imputation, timestamp shifting, bias correction, or manual adjustment will be applied.



\## 7. Final conclusion



The substantial ozone disagreement on February 11–12, 2023, is a spatially widespread and time-dependent discrepancy between CAMS reanalysis and ratified AURN Bloomsbury observations.



The AURN ozone observations are accompanied by nitrogen-oxide concentrations that are chemically consistent with elevated ozone. The nine-cell analysis confirms that the discrepancy is not isolated to the selected CAMS grid cell.



There is insufficient evidence to reject AURN observations, modify CAMS values, or replace the original grid cell.



\*\*The February 11–12 conflict investigation is complete. The original data and validation methodology are retained without modification.\*\*

