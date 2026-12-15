\# July 2023 PM2.5 — CAMS and AURN Validation Investigation



\## 1. Objective



Validate July 2023 CAMS Europe PM2.5 reanalysis against ratified hourly measurements from the AURN Bloomsbury monitoring station (CLL2).



Investigate unusual daily discrepancies using additional AURN stations at Camden (CA1) and Marylebone Road (MY1).



\## 2. Data sources and methodology



\*\*CAMS\*\*

\- Dataset: CAMS Europe Air Quality Reanalyses

\- Variable: `pm2p5`

\- Model request: `ensemble`

\- Selected grid cell: latitude index 215, longitude index 248

\- Approximate coordinates: 51.5500°N, 0.1500°W

\- Units: µg/m³

\- Archive: `data/raw/cams\_test/cams\_pm25\_2023\_07\_ranged.nc`



\*\*AURN\*\*

\- Bloomsbury: `CLL2\_2023\_hourly\_site.csv`

\- Camden: `CA1\_2023.csv`

\- Marylebone: `MY1\_2023.csv`



AURN records were parsed using the established date/time conversion, including conversion of `24:00` to the following midnight and subtraction of one hour. Only ratified (`R`), non-negative, numeric PM2.5 observations were retained.



The established 0-hour CAMS/AURN alignment convention and original CAMS grid cell were preserved.



\## 3. Full-month validation results



| Metric | July 2023 |

|---|---:|

| CAMS observations | 744 |

| Ratified AURN observations | 712 |

| Matched observations | 712 |

| Coverage | 95.70% |

| Correlation | 0.5960 |

| MAE | 2.0701 µg/m³ |

| RMSE | 2.5824 µg/m³ |

| Bias | +1.4907 µg/m³ |



CAMS generally overestimated low-concentration observations. The largest hourly discrepancies included both overestimation and underestimation, indicating that the error was not a constant offset.



\## 4. July 21–24 multi-station investigation



The investigation used the same CAMS grid cell to compare hourly CAMS estimates against three independent AURN monitoring stations.



\### Station coverage



| Station | Available observations | Coverage |

|---|---:|---:|

| Bloomsbury | 96/96 | 100% |

| Camden | 10/96 | 10.42% |

| Marylebone | 79/96 | 82.29% |



Camden had 86 rows with missing PM2.5 values and missing status codes. Marylebone had 17 such rows. These were missing source observations, not numeric measurements excluded by the ratified-status filter.



\### July 21



Both Bloomsbury and Marylebone had 24 hourly observations.



CAMS substantially underestimated the early-morning elevation reported by both stations. At 01:00 UTC:



\- CAMS: 7.36 µg/m³

\- Bloomsbury: 20.307 µg/m³

\- Marylebone: 15 µg/m³



At 03:00 UTC:



\- CAMS: 5.66 µg/m³

\- Bloomsbury: 13.868 µg/m³

\- Marylebone: 15 µg/m³



Around midday, the readings became closer. Later in the day, CAMS was generally higher than Bloomsbury, while Marylebone showed a different pattern.



\### July 23



Bloomsbury and Marylebone both had 24 hourly observations.



| Measure | Bloomsbury | Marylebone |

|---|---:|---:|

| AURN daily mean | 2.7389 | 6.1250 |

| CAMS daily mean | 7.7487 | 7.7487 |

| MAE | 5.0098 | 2.2212 |

| Bias | +5.0098 | +1.6237 |



CAMS overestimated both station measurements on average, but the size of the discrepancy differed considerably between locations.



\### July 24



Camden supplied only 10 ratified measurements, and Marylebone supplied 7. Their daily comparisons are therefore incomplete and should not be treated as full-day validation results.



\## 5. Interpretation



The investigation identified different discrepancy patterns on July 21 and July 23:



\- July 21: CAMS underestimated early-morning concentrations at both Bloomsbury and Marylebone.

\- July 23: CAMS overestimated daily concentrations at both stations, with a larger discrepancy at Bloomsbury.

\- Station measurements differed, demonstrating that local spatial variability matters.

\- Camden's missing measurements and Marylebone's partial July 24 coverage limit the strength of the multi-station comparison.



The investigation did not establish a definitive physical cause for these discrepancies.



There is insufficient evidence to attribute the discrepancies to a timestamp error, an incorrect grid cell, or faulty AURN measurements.



\## 6. Decisions



The following decisions were retained:



1\. Keep CAMS grid cell `(215, 248)`.

2\. Keep the established 0-hour timestamp alignment.

3\. Do not modify original CAMS or AURN source files.

4\. Do not remove anomalous observations solely to improve validation metrics.

5\. Preserve the station coverage limitations and daily discrepancies as documented data-quality findings.



\## 7. Investigation outputs



The investigation generated:



\- `data/processed/jul2023\_pm25\_three\_station\_observations.csv`

\- `data/processed/jul2023\_pm25\_three\_station\_daily.csv`

\- `data/processed/jul2023\_pm25\_three\_station\_comparison.csv`

\- `data/processed/jul2023\_pm25\_three\_station\_hourly\_comparison.csv`

\- `data/processed/jul2023\_pm25\_three\_station\_daily\_comparison.csv`

\- `data/processed/jul2023\_pm25\_three\_station\_hourly\_summary.csv`

\- `data/processed/jul2023\_pm25\_july23\_detail.csv`



The separate AURN coverage diagnosis also confirmed that missing observations explain the reduced Camden and Marylebone coverage.



\## 8. Conclusion



July 2023 validation is complete. The full-month metrics are retained, and the unusual July 21 and July 23 discrepancies have been investigated using additional monitoring stations.



The findings and limitations are documented without changing the original data, selected CAMS grid cell, or timestamp convention.



The next validation period is August 2023.

