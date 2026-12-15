\# PM10 Anomaly Investigation — 4 September 2023



\## 1. Purpose



Investigate the unusually large disagreement between CAMS PM10 reanalysis and ratified AURN Bloomsbury (CLL2) observations on 4 September 2023.



The investigation follows the same source-preserving methodology used for the 27 May 2023 PM10 anomaly.



\## 2. Original CAMS–AURN discrepancies



All timestamps below are UTC comparison timestamps.



| Timestamp | CAMS PM10 (µg/m³) | AURN PM10 (µg/m³) | Error (CAMS − AURN) |

|---|---:|---:|---:|

| 09:00 | 26.544106 | 194.125 | -167.580894 |

| 10:00 | 23.661627 | 104.975 | -81.313373 |

| 11:00 | 18.524755 | 163.625 | -145.100245 |



All three observations are included in the September validation dataset.



\## 3. Original AURN source verification



Source file:



`data/raw/uk\_air\_historical/CLL2\_2023\_hourly\_site.csv`



Station: Bloomsbury (CLL2), UKA00211.



The original source confirms:



\- 10:00 source hour-ending: PM10 194.125 µg/m³

\- 11:00 source hour-ending: PM10 104.975 µg/m³

\- 12:00 source hour-ending: PM10 163.625 µg/m³



All three PM10 observations have:



\- Status: `R` (ratified)

\- Unit: `ugm-3 (FIDAS)`



The AURN file uses hour-ending timestamps. Therefore, the source observations map to 09:00, 10:00 and 11:00 UTC respectively under the established hour-ending to hour-start conversion.



The discrepancies are present in the original source file and were not introduced by the validation script.



\## 4. Other pollutant observations at CLL2



| UTC timestamp | PM10 | PM2.5 |

|---|---:|---:|

| 09:00 | 194.125 | 33.420 |

| 10:00 | 104.975 | 18.656 |

| 11:00 | 163.625 | 24.906 |



PM2.5 also rises during the event, but its increase is substantially smaller than the PM10 increase.



This is consistent with a particulate discrepancy that is more pronounced in the coarse-particle fraction. It does not independently establish the cause.



\## 5. Independent AURN station comparison



\### Marylebone Road (MY1)



The corresponding source hour-ending PM10 observations were:



| Source hour-ending | PM10 (µg/m³) | Status |

|---|---:|---|

| 10:00 | 28.986 | R |

| 11:00 | 20.290 | R |

| 12:00 | 16.425 | R |



MY1 does not show a comparable PM10 spike.



\### Camden Kerbside (CA1)



PM10 observations were unavailable for the entire date.



PM2.5 was available, but CA1 cannot be used to corroborate or contradict the PM10 event.



\## 6. CAMS nine-cell neighbourhood investigation



Original CAMS cell: `(215,248)`, coordinates approximately 51.55° N, -0.15° E.



All nine cells in the surrounding 3 × 3 neighbourhood were inspected.



| Grid cell | 09:00 | 10:00 | 11:00 |

|---|---:|---:|---:|

| 214/247 | 25.501 | 22.205 | 16.352 |

| 214/248 | 27.010 | 21.764 | 16.623 |

| 214/249 | 26.158 | 21.400 | 17.072 |

| 215/247 | 29.179 | 24.609 | 18.839 |

| 215/248 | 26.544 | 23.662 | 18.525 |

| 215/249 | 29.821 | 22.603 | 18.323 |

| 216/247 | 24.449 | 22.516 | 16.781 |

| 216/248 | 23.530 | 21.604 | 15.565 |

| 216/249 | 24.613 | 21.977 | 18.127 |



CAMS values remain relatively consistent across all nine cells. None shows a spike comparable to the Bloomsbury AURN measurements.



\## 7. Interpretation



The evidence establishes:



1\. The high PM10 observations are present in the original AURN source.

2\. All three observations are ratified and have valid PM10 units.

3\. Marylebone Road does not show a comparable PM10 increase.

4\. Camden Kerbside PM10 data are unavailable.

5\. All nine surrounding CAMS cells remain relatively consistent.

6\. CLL2 PM2.5 increases moderately, but not in proportion to the PM10 increase.



The evidence supports a localized CAMS–AURN representativeness discrepancy or a Bloomsbury-specific particulate event.



A station-specific measurement issue remains possible, but instrument failure has not been established. The physical cause remains undetermined.



\## 8. Final data-handling decision



\- Preserve all original AURN values.

\- Preserve all original timestamps.

\- Preserve ratification status.

\- Do not delete, cap, replace, average or impute these observations.

\- Do not shift CAMS timestamps.

\- Retain all three observations in September validation and alignment metrics.

\- Disclose their contribution when interpreting September errors.



\*\*Final classification:\*\* Investigated, significant station-specific discrepancy; cause unresolved.



\## 9. Project scope



This investigation is a data-quality and representativeness diagnostic. It does not change the established CAMS–AURN validation methodology or the original source data.



