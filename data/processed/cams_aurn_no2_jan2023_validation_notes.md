

\# CAMS and AURN NO2 Check — January 2023



\## Data used



\- CAMS January 2023 NO2 reanalysis (`no2` variable, µg/m³).

\- AURN London Bloomsbury station (CLL2).

\- CAMS grid cell: latitude index 215, longitude index 248.

\- AURN file: `CLL2\_2023\_hourly\_site.csv`.



\## Timestamp handling



CAMS timestamps were read directly from the NetCDF time coordinate (`hours since 2023-1-1 00:00:00`).



The AURN file uses hour-ending timestamps. I converted these to hour-start timestamps by subtracting one hour. Any `24:00` entries were first moved to midnight on the following date.



Both datasets were then compared in UTC.



\## Checking the time alignment



Before using the CAMS data for further processing, I tested three possible alignments: shifting CAMS back by one hour, keeping the timestamps unchanged, and shifting them forward by one hour.



| CAMS adjustment | Matched hours | Correlation | MAE | RMSE |

|---|---:|---:|---:|---:|

| -1 hour | 735 | 0.8150 | 9.2585 | 12.8932 |

| No shift | 736 | 0.8263 | 8.9414 | 12.5442 |

| +1 hour | 736 | 0.8005 | 9.5315 | 13.3323 |



Keeping the original CAMS timestamps gave the best results, with the highest correlation and lowest MAE and RMSE.



For now, I'll use the no-shift alignment for the remaining comparisons.



One thing is still not fully confirmed: the NetCDF metadata identifies the data as hourly means, but it does not clearly specify the exact start and end of each averaging interval. The comparison supports the chosen alignment, but it doesn't prove the averaging convention.



\## January results



Out of 744 CAMS hourly records, 736 could be matched with usable, ratified AURN NO2 observations.



The remaining eight hours had AURN rows, but their NO2 values and status fields were blank. I left these out of the comparison rather than filling them with zero or estimating values.



\*\*Results using the unchanged timestamps:\*\*



\- Matched hours: 736

\- Coverage: 98.92%

\- Correlation: 0.8263

\- MAE: 8.9414 µg/m³

\- RMSE: 12.5442 µg/m³

\- Bias (CAMS - AURN): -3.9087 µg/m³



\## Files saved



\- `cams\_aurn\_no2\_validation\_jan2023.csv`

\- `cams\_aurn\_alignment\_diagnostic\_jan2023.csv`

\- `cams\_aurn\_alignment\_jan2023\_shift\_-1h.csv`

\- `cams\_aurn\_alignment\_jan2023\_shift\_+0h.csv`

\- `cams\_aurn\_alignment\_jan2023\_shift\_+1h.csv`



The hourly, daily and concentration-band diagnostic outputs are also saved in `data/processed/`.



\## Decision



January's comparison is complete. I'll keep the original CAMS timestamps for now and use the same approach when processing the next month.



The hourly averaging boundary is still an open documentation point, so I'll keep that limitation in mind rather than treating the alignment as scientifically confirmed.



