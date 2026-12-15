\# December 2023 CAMS–AURN PM10 Anomaly Investigation



\## 1. Purpose



This report documents the investigation of five significant CAMS PM10 versus AURN surface-observation discrepancies identified during December 2023 validation.



The five investigated dates are:



\- December 2, 2023

\- December 6, 2023

\- December 10, 2023

\- December 21, 2023

\- December 22, 2023



The investigation compares CAMS modelled PM10 concentrations against ratified AURN observations from three London monitoring stations:



\- CLL2 — Bloomsbury

\- CA1 — Camden Kerbside

\- MY1 — Marylebone Road



AURN PM2.5 observations are also considered as supplementary context.



All concentrations are expressed in µg/m³.



\## 2. Data and methodology



\### CAMS data



\- Dataset: `cams-europe-air-quality-reanalyses`

\- Variable: `pm10`

\- Model: `ensemble`

\- Level: `0`

\- Type: `validated\_reanalysis`

\- Year: 2023

\- Selected central grid cell: latitude index 215, longitude index 248.

\- Neighbourhood: 3 × 3 cells, latitude indices 214–216 and longitude indices 247–249.



For each investigated hour, the central value and nine-cell minimum, median and maximum were examined.



\### AURN data



\- Only ratified observations (`R` status) were considered.

\- Negative and non-numeric concentrations were excluded.

\- GMT hour-ending timestamps were converted to UTC hour-start timestamps.

\- `24:00` rollover was handled before subtracting one hour.

\- No missing observations were imputed.



\### Investigation principles



1\. Compare all three AURN stations rather than relying only on CLL2.

2\. Examine consecutive hourly observations to understand temporal behaviour.

3\. Use PM2.5 as supplementary evidence, not as proof of a PM10 source.

4\. Check whether the CAMS central cell is unusual relative to its surrounding neighbourhood.

5\. Preserve all original measurements and timestamps.

6\. Do not delete, cap, replace, average, shift, impute or bias-correct observations based on these investigations.

7\. Do not claim a physical cause without independent supporting evidence.



\## 3. December 2, 2023



\### Early-morning discrepancy



CAMS was substantially higher than the AURN observations during the early hours.



| UTC | CAMS centre | CLL2 | CA1 | MY1 |

|---|---:|---:|---:|---:|

| 00:00 | 22.930 | 9.900 | 19.324 | 2.899 |

| 01:00 | 23.867 | 9.500 | 11.594 | 11.594 |

| 02:00 | 23.383 | 8.175 | 8.696 | 5.797 |

| 03:00 | 23.569 | 8.050 | 7.730 | 7.730 |

| 04:00 | 23.281 | 9.375 | 13.527 | 16.425 |



The CAMS nine-cell field was spatially coherent. The elevated central values were not isolated spikes in one grid cell.



\### Daytime discrepancy



During 11:00–15:00 UTC, AURN stations recorded a substantial PM10 increase.



\- CLL2 reached 28.400 at 13:00.

\- CA1 reached 33.817 at 14:00.

\- MY1 reached 46.378 at 13:00 and 14:00.



CAMS remained considerably lower, around 21–24 µg/m³ during much of this period.



\### Classification



\- Early morning: CAMS overestimation relative to station observations.

\- Daytime: CAMS underrepresents the AURN-observed increase.

\- Spatial consistency: CAMS neighbourhood was coherent.

\- Physical cause: Not established.



\## 4. December 6, 2023



\### Main discrepancy



At 14:00 and 16:00 UTC, CLL2 was substantially lower than CAMS, whereas CA1 and MY1 recorded higher concentrations.



| UTC | CAMS centre | CLL2 | CA1 | MY1 |

|---|---:|---:|---:|---:|

| 14:00 | 26.603 | 11.925 | 31.885 | 37.682 |

| 16:00 | 30.164 | 15.675 | 29.952 | 29.952 |



\### CAMS nine-cell neighbourhood



| UTC | Centre | Minimum | Median | Maximum |

|---|---:|---:|---:|---:|

| 14:00 | 26.603 | 18.207 | 25.660 | 29.831 |

| 15:00 | 26.507 | 20.135 | 26.323 | 30.819 |

| 16:00 | 30.164 | 20.068 | 28.914 | 31.615 |

| 17:00 | 28.691 | 21.279 | 27.899 | 30.909 |



The CAMS neighbourhood remained elevated and spatially coherent.



All three stations recorded a daytime increase, although the magnitude differed. CA1 and MY1 independently corroborated elevated concentrations during the key discrepancy hours, while CLL2 remained lower.



\### Classification



\- Daytime episode: Elevated concentrations independently observed at multiple AURN stations.

\- 14:00 and 16:00: CAMS closer to CA1 and MY1 than CLL2.

\- Spatial consistency: Elevated and coherent CAMS neighbourhood.

\- Physical cause: Not established.



\## 5. December 10, 2023



\### Evening discrepancy



At 21:00 UTC, all three AURN stations recorded higher PM10 concentrations than the entire CAMS nine-cell neighbourhood.



| Source | PM10 |

|---|---:|

| CAMS centre | 12.327 |

| CAMS nine-cell median | 12.383 |

| CAMS nine-cell minimum | 12.092 |

| CAMS nine-cell maximum | 13.077 |

| CLL2 | 24.900 |

| CA1 | 20.290 |

| MY1 | 30.918 |



CAMS and AURN both showed a broad afternoon decline. However, AURN concentrations subsequently increased during the evening, while CAMS remained substantially lower.



At 21:00, the PM2.5 observations were:



\- CLL2: 13.160

\- CA1: 12.000

\- MY1: 12.000



These values provide supplementary context but do not establish the cause of the PM10 discrepancy.



\### Classification



\- Afternoon: Broad decline observed in both datasets.

\- Evening: CAMS underestimates all three station observations.

\- Spatial consistency: CAMS neighbourhood was relatively narrow and coherent.

\- Physical cause: Not established.



\## 6. December 21, 2023



\### Early-morning discrepancy



CAMS recorded elevated PM10 concentrations while all three AURN stations recorded relatively low concentrations.



| UTC | CAMS centre | CLL2 | CA1 | MY1 |

|---|---:|---:|---:|---:|

| 02:00 | 15.156 | 2.550 | 2.899 | 4.831 |

| 03:00 | 17.016 | 2.650 | 4.831 | 2.899 |

| 04:00 | 15.790 | 3.150 | 4.831 | 1.932 |

| 06:00 | 15.883 | 2.450 | 4.831 | 11.594 |

| 07:00 | 15.769 | 3.350 | 5.797 | 7.730 |

| 08:00 | 16.099 | 5.150 | 4.831 | 5.797 |



\### CAMS nine-cell neighbourhood



| UTC | Centre | Minimum | Median | Maximum |

|---|---:|---:|---:|---:|

| 02:00 | 15.156 | 14.215 | 15.156 | 16.492 |

| 03:00 | 17.016 | 15.199 | 16.596 | 17.089 |

| 04:00 | 15.790 | 15.668 | 15.790 | 16.022 |

| 06:00 | 15.883 | 14.305 | 15.748 | 16.148 |

| 07:00 | 15.769 | 14.721 | 15.923 | 18.721 |



The nine-cell field was consistently elevated. The discrepancy was therefore not caused by an isolated central grid-cell value.



During the evening, both CAMS and AURN showed increasing PM10 concentrations, although their magnitudes differed.



An unusual MY1 PM2.5 observation was also recorded at 05:00: PM2.5 was 18.000 while PM10 was 6.763. This observation was retained as reported and not independently corrected.



\### Classification



\- 02:00–04:00: Strong CAMS overestimation relative to all three stations.

\- 06:00–08:00: CAMS remained higher, with station-to-station variation.

\- Evening: Both datasets showed increasing concentrations.

\- Spatial consistency: CAMS neighbourhood was coherent.

\- Physical cause: Not established.



\## 7. December 22, 2023



\### Main discrepancy at 13:00 UTC



| Source | PM10 |

|---|---:|

| CAMS centre | 9.062 |

| CAMS nine-cell median | 9.094 |

| CAMS nine-cell minimum | 7.856 |

| CAMS nine-cell maximum | 10.426 |

| CLL2 | 22.025 |

| CA1 | 9.662 |

| MY1 | 15.459 |



CLL2 recorded a substantially higher concentration than the entire CAMS neighbourhood. CA1 closely agreed with CAMS, while MY1 was intermediate.



CLL2 recorded 9.475 at 12:00, increased to 22.025 at 13:00, and declined to 6.775 at 14:00.



\### CAMS nine-cell neighbourhood evolution



| UTC | Centre | Minimum | Median | Maximum |

|---|---:|---:|---:|---:|

| 10:00 | 10.586 | 9.259 | 10.320 | 10.773 |

| 11:00 | 9.660 | 8.320 | 9.418 | 9.875 |

| 12:00 | 8.832 | 7.725 | 8.750 | 8.980 |

| 13:00 | 9.062 | 7.856 | 9.094 | 10.426 |

| 14:00 | 9.317 | 8.725 | 9.881 | 11.836 |

| 15:00 | 9.622 | 9.059 | 9.941 | 12.267 |

| 16:00 | 10.431 | 10.073 | 10.497 | 12.804 |



The CAMS neighbourhood remained relatively low and spatially coherent throughout the period.



At 13:00, PM2.5 was:



\- CLL2: 5.000

\- CA1: 8.000

\- MY1: 8.000



There was no comparable CLL2 PM2.5 increase.



\### Classification



\- 13:00: Strong disagreement concentrated at CLL2.

\- CA1: Closely agrees with CAMS.

\- MY1: Intermediate concentration.

\- Spatial consistency: CAMS neighbourhood was coherent.

\- Physical cause: Not established.



\## 8. Cross-date comparison



| Date | Main discrepancy | Interpretation |

|---|---|---|

| December 2 | CAMS higher early; AURN higher during daytime | Direction changes during the day |

| December 6 | CLL2 differs from CAMS while CA1 and MY1 are higher | Station disagreement |

| December 10 | CAMS lower than all three stations during evening | Modelled field underrepresents station observations |

| December 21 | CAMS higher than all three stations during early morning | Modelled field overestimates station observations |

| December 22 | CLL2 spike at 13:00 | Discrepancy concentrated at one station |



\## 9. Overall conclusions



1\. The five investigated dates demonstrate different types of CAMS–AURN disagreement.

2\. Some discrepancies are shared across multiple AURN stations, while others are concentrated at one station.

3\. The CAMS nine-cell analysis shows that the major discrepancies were not simply isolated central-cell anomalies.

4\. Spatial consistency within CAMS does not establish that the modelled values are accurate.

5\. PM2.5 observations provide supplementary context but do not independently establish the source of PM10 discrepancies.

6\. No physical cause has been confirmed.

7\. Original measurements and timestamps have been preserved.

8\. No anomaly-driven correction, deletion, averaging, capping, replacement, timestamp shifting or imputation has been applied.



\## 10. Investigation status



The five dates selected for the December 2023 PM10 anomaly-investigation scope have been investigated:



\- December 2

\- December 6

\- December 10

\- December 21

\- December 22



This report documents those five investigations only. Other dates appearing in the top-30 error ranking were not automatically added to the investigation scope.



The investigation is complete for the agreed five-date scope. This does not mean that every December validation discrepancy has been physically explained.



\### Remaining PM10 workflow



After saving this report:



1\. Generate and inspect the December PM10 alignment diagnostic.

2\. Resolve the separate November AURN count discrepancy (720 in validation versus 744 in alignment).

3\. Verify all twelve monthly PM10 validation and alignment outputs.

4\. Run the full-year 2023 PM10 nine-cell neighbourhood analysis.

5\. Retain this report as the December anomaly-investigation record for AgentWeather.



