\# PM10 October 11, 2023 — Anomaly Investigation



\## 1. Purpose



Investigate the unusually large CAMS–AURN PM10 differences observed on October 11, 2023, during the October 2023 validation.



The investigation examined:

\- Original AURN CLL2 observations and ratification statuses.

\- PM2.5 and other pollutant measurements at CLL2.

\- Independent AURN observations from MY1 and CA1.

\- CAMS values across the original grid cell and its eight neighbouring cells.

\- Adjacent-day observations on October 10 and October 12.



\## 2. Initial CAMS–AURN discrepancy



October validation identified several large positive CAMS errors on October 11:



| Comparison time (UTC) | CAMS PM10 | AURN CLL2 PM10 | Error |

|---|---:|---:|---:|

| 09:00 | 36.815 | 17.650 | +19.165 |

| 10:00 | 40.792 | 19.975 | +20.817 |

| 16:00 | 39.039 | 21.525 | +17.514 |



Concentrations are in µg/m³. Error is CAMS minus AURN.



All 24 October 11 hours had matching CAMS and ratified CLL2 observations.



\## 3. Original AURN CLL2 source inspection



The original source file was:



`data/raw/uk\_air\_historical/CLL2\_2023\_hourly\_site.csv`



The PM10 concentration and status columns are 2 and 3. PM2.5 concentration and status columns are 17 and 18.



The source uses GMT hour-ending timestamps. The comparison pipeline converts these to UTC hour-start timestamps by interpreting `24:00` as midnight of the following date and subtracting one hour.



All October 11 PM10 and PM2.5 readings examined had status `R`.



During the earlier discrepancy period, CLL2 recorded:



| Source hour ending | PM10 | PM2.5 |

|---|---:|---:|

| 10:00 | 17.650 | 8.703 |

| 11:00 | 19.975 | 9.080 |

| 12:00 | 22.800 | 11.156 |



Later, both particulate measurements increased:



| Source hour ending | PM10 | PM2.5 |

|---|---:|---:|

| 13:00 | 40.950 | 17.123 |

| 14:00 | 46.700 | 18.892 |

| 15:00 | 47.775 | 18.774 |



This indicates that the later particulate increase was visible in both PM10 and PM2.5.



\## 4. Other pollutant channels at CLL2



The following additional pollutant channels were inspected: NO, NO2, NOx, O3 and SO2.



\- NO2 remained broadly around 15–18 µg/m³ during the later particulate increase.

\- NO and NOx showed changes during the morning but did not reproduce the exact PM10 pattern.

\- SO2 remained low.

\- Ozone readings were missing for two hours during the later particulate increase.



These observations do not establish a specific cause for the particulate event.



\## 5. Independent AURN station comparison



Two additional AURN stations were examined:



\- CA1 — Camden Kerbside

\- MY1 — Marylebone Road



CA1 PM10 observations were unavailable for October 11, but its PM2.5 readings increased later in the day.



MY1 independently recorded a later PM10 increase, reaching approximately 53.141 µg/m³. Its PM2.5 observations also increased.



The independent station evidence supports the presence of a particulate episode beyond CLL2.



However, the earlier period of high CAMS PM10 was not similarly corroborated by the available surface-station PM10 measurements.



\## 6. CAMS spatial neighbourhood inspection



The original CAMS grid cell was:



\- Latitude index: 215

\- Longitude index: 248

\- Approximate coordinates: 51.55°N, 0.15°W



The original cell and its eight neighbouring cells were inspected for October 11.



All nine cells showed elevated PM10 during the earlier discrepancy period. Around 10:00 UTC, values were approximately 39–41 µg/m³ across the neighbourhood.



This indicates that the elevated CAMS values were spatially coherent and not an isolated anomaly in the selected grid cell.



Spatial consistency does not independently establish that the modelled concentrations were accurate at the surface.



\## 7. Adjacent-day comparison



October 10:

\- CLL2 PM10 was mostly around 16–26 µg/m³.

\- MY1 PM10 was mostly around 18–35 µg/m³.

\- No comparable October 11-sized particulate increase was observed.



October 12:

\- CLL2 PM10 decreased substantially, reaching approximately 2.375 µg/m³.

\- MY1 also recorded substantially lower values, including some negative reported PM10 measurements.

\- These original reported readings were retained without correction.



The adjacent-day comparison supports the interpretation that October 11 was a relatively short-lived particulate episode.



\## 8. Interpretation



The evidence supports two observations:



1\. A genuine particulate increase occurred later on October 11. This is supported by PM10 and PM2.5 measurements at CLL2 and independent particulate observations at MY1 and CA1.

2\. CAMS showed elevated PM10 across the nine-cell neighbourhood during earlier hours when available surface-station PM10 observations were substantially lower.



The investigation cannot determine the precise reason for the earlier CAMS–AURN difference. Possible explanations should not be presented as established facts without further evidence.



No confirmed instrument failure, station fault, or meteorological cause was established.



\## 9. Data-handling decision



The following decisions apply:



\- Retain all original CAMS observations.

\- Retain all original AURN observations with their source statuses.

\- Preserve the established timestamp conversion convention.

\- Do not delete, cap, replace, average, or impute observations based on this investigation.

\- Do not introduce a timestamp shift to reduce the discrepancy.

\- Include the October 11 observations in the validation and alignment analysis.

\- Document the discrepancy and its investigation alongside the validation results.



\## 10. Final status



\*\*Investigation completed.\*\*



The October 11 PM10 discrepancy has been examined using original source observations, additional pollutant channels, independent monitoring stations, CAMS neighbouring grid cells, and adjacent-day comparisons.



The evidence supports a later particulate episode but does not fully explain the earlier CAMS overestimation.



The original data will remain unchanged for subsequent October alignment and full-year analysis.

