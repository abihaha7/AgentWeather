# May 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis compares May 2023 CAMS ozone with ratified AURN Bloomsbury observations at the original CAMS grid cell and its eight neighbouring cells.

- CAMS source: May 2023 validated reanalysis.
- CAMS variable: `o3`.
- CAMS units: µg/m³.
- Original cell: `(215,248)`.
- Neighbourhood: rows 214–216 and columns 247–249.
- AURN station: Bloomsbury, CLL2.
- AURN observations: ratified (`R`), numeric and nonnegative.
- Matching: exact UTC hour-start timestamps.
- No imputation, timestamp shifts or bias correction.
- NetCDF member extracted in 1 MB chunks.
- Only the nine selected grid cells were loaded.

## 2. Source coverage and matching

- CAMS hourly records: 744
- Ratified AURN observations: 743
- Original-cell matched observations: 743
- Original-cell coverage: 99.87%

## 3. Nine-cell comparison metrics

| lat_idx | lon_idx | latitude | longitude | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 743.0000 | 0.7317 | 10.2008 | 13.4402 | 0.5808 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 743.0000 | 0.7338 | 10.2652 | 13.5383 | -0.2820 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 743.0000 | 0.7355 | 10.2014 | 13.3954 | 0.2319 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 743.0000 | 0.7165 | 10.4671 | 13.6734 | 0.7509 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 743.0000 | 0.7178 | 10.5473 | 13.8973 | -0.1426 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 743.0000 | 0.7219 | 10.6051 | 13.9022 | -0.3625 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 743.0000 | 0.7026 | 10.3973 | 13.4461 | 2.2781 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 743.0000 | 0.7055 | 10.5253 | 13.5432 | 2.4594 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 743.0000 | 0.7110 | 10.5509 | 13.5093 | 2.7974 |

## 4. Original-cell daily diagnostics

| date | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 2023-05-01 | 24 | 0.5733 | 10.4225 | 15.0977 | -8.8686 |
| 2023-05-02 | 24 | 0.9382 | 8.6939 | 10.1868 | -6.6458 |
| 2023-05-03 | 24 | 0.9317 | 5.1056 | 6.2778 | 0.8100 |
| 2023-05-04 | 24 | 0.6678 | 9.4592 | 11.9758 | -1.3945 |
| 2023-05-05 | 24 | 0.6537 | 10.2733 | 12.2598 | -9.5101 |
| 2023-05-06 | 24 | 0.6391 | 12.2265 | 14.4330 | -9.5909 |
| 2023-05-07 | 24 | 0.7139 | 14.1183 | 17.1464 | -10.7624 |
| 2023-05-08 | 24 | 0.9193 | 8.3448 | 10.1215 | -7.9859 |
| 2023-05-09 | 24 | 0.8214 | 8.4820 | 9.8288 | -6.9921 |
| 2023-05-10 | 24 | 0.8625 | 7.2924 | 8.6522 | 3.3617 |
| 2023-05-11 | 24 | 0.3677 | 12.9299 | 16.1597 | 6.4687 |
| 2023-05-12 | 24 | 0.8791 | 12.2142 | 14.2393 | 11.8981 |
| 2023-05-13 | 24 | -0.3153 | 16.5394 | 22.1449 | 13.9738 |
| 2023-05-14 | 24 | 0.7601 | 13.4461 | 16.9010 | -5.2710 |
| 2023-05-15 | 24 | 0.8818 | 13.5535 | 16.0354 | 12.6362 |
| 2023-05-16 | 24 | 0.9287 | 14.1819 | 16.0901 | 8.6716 |
| 2023-05-17 | 24 | 0.5923 | 13.1901 | 16.0690 | -4.1288 |
| 2023-05-18 | 24 | 0.7233 | 19.9322 | 25.3350 | -14.2401 |
| 2023-05-19 | 24 | 0.7013 | 12.7431 | 16.8056 | -7.7152 |
| 2023-05-20 | 24 | 0.9221 | 5.8972 | 8.1668 | 4.5206 |
| 2023-05-21 | 24 | 0.8738 | 7.0387 | 8.5124 | 5.5837 |
| 2023-05-22 | 24 | 0.5200 | 12.4004 | 15.3354 | 12.1406 |
| 2023-05-23 | 24 | 0.6738 | 11.4640 | 13.2585 | 6.6246 |
| 2023-05-24 | 24 | 0.8156 | 13.2455 | 17.9819 | -7.9900 |
| 2023-05-25 | 24 | 0.8377 | 16.1399 | 17.8012 | 1.6350 |
| 2023-05-26 | 24 | 0.9444 | 6.6277 | 7.9291 | 4.9220 |
| 2023-05-27 | 24 | 0.9294 | 5.1354 | 7.3111 | -0.6575 |
| 2023-05-28 | 24 | 0.9599 | 5.0645 | 7.2037 | -2.7880 |
| 2023-05-29 | 24 | 0.7370 | 5.2722 | 6.1484 | 1.3800 |
| 2023-05-30 | 24 | -0.2156 | 9.2945 | 12.0231 | 2.5537 |
| 2023-05-31 | 23 | 0.2125 | 6.0510 | 7.8247 | 3.0747 |

## 5. Original-cell monthly summary

| observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- |
| 743.0000 | 0.7178 | 10.5473 | 13.8973 | -0.1426 |

## 6. Interpretation

- Lowest RMSE: cell (214,249), 13.3954 µg/m³.
- Lowest MAE: cell (214,247), 10.2008 µg/m³.
- Neighbouring-cell metrics are diagnostic only; they do not justify replacing the established original cell.

## 7. Data handling decisions

- Original CAMS cell remains `(215,248)`.
- No neighbouring cell is substituted.
- CAMS timestamps are unchanged.
- AURN timestamps retain the established conversion.
- No values are imputed or modified.
- No bias correction is applied.

## 8. Conclusion

The nine-cell analysis documents the spatial sensitivity of May 2023 CAMS ozone comparison against ratified AURN Bloomsbury measurements. The original grid cell is retained for consistency with the established project methodology.
