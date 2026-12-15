# August 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis compares August 2023 CAMS ozone with ratified AURN Bloomsbury observations at the original CAMS grid cell and its eight neighbouring cells.

- CAMS source: August 2023 validated reanalysis.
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
- Ratified AURN observations: 717
- Original-cell matched observations: 717
- Original-cell coverage: 96.37%

## 3. Nine-cell comparison metrics

| lat_idx | lon_idx | latitude | longitude | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 717.0000 | 0.7861 | 8.9656 | 12.0308 | -3.6761 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 717.0000 | 0.7789 | 9.6069 | 12.8942 | -4.8168 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 717.0000 | 0.7814 | 9.6444 | 12.8789 | -4.8253 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 717.0000 | 0.7541 | 9.4818 | 12.8894 | -4.3149 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 717.0000 | 0.7457 | 10.0407 | 13.7915 | -5.4155 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 717.0000 | 0.7483 | 10.4851 | 14.2133 | -6.0110 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 717.0000 | 0.7351 | 9.2908 | 12.6120 | -3.1752 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 717.0000 | 0.7352 | 9.4360 | 12.7441 | -3.2083 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 717.0000 | 0.7403 | 9.5768 | 12.7162 | -3.1954 |

## 4. Original-cell daily diagnostics

| date | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 2023-08-01 | 24 | 0.8495 | 6.3113 | 7.1060 | 2.9470 |
| 2023-08-02 | 9 | 0.8951 | 7.2880 | 8.4502 | 2.4295 |
| 2023-08-03 | 12 | 0.4779 | 15.6174 | 17.2364 | 11.6851 |
| 2023-08-04 | 24 | 0.8053 | 6.9839 | 8.8215 | -3.7355 |
| 2023-08-05 | 24 | 0.1022 | 13.1561 | 15.9032 | -2.7101 |
| 2023-08-06 | 24 | 0.8303 | 10.1432 | 10.8689 | 8.4834 |
| 2023-08-07 | 24 | 0.9433 | 8.0059 | 9.3510 | -7.4325 |
| 2023-08-08 | 24 | 0.6803 | 10.5286 | 12.9101 | -10.5232 |
| 2023-08-09 | 24 | 0.8280 | 10.0809 | 15.9120 | -5.2755 |
| 2023-08-10 | 24 | 0.9165 | 22.4429 | 24.1441 | -22.4429 |
| 2023-08-11 | 24 | 0.8597 | 13.6226 | 14.4720 | -13.6226 |
| 2023-08-12 | 24 | 0.9712 | 9.1453 | 9.8462 | -9.1453 |
| 2023-08-13 | 24 | 0.8551 | 6.5847 | 8.3415 | -6.0195 |
| 2023-08-14 | 24 | 0.7819 | 5.6009 | 6.8773 | -0.5937 |
| 2023-08-15 | 24 | 0.8482 | 6.3395 | 9.3883 | -3.7395 |
| 2023-08-16 | 24 | 0.9001 | 10.8654 | 14.5947 | -7.9821 |
| 2023-08-17 | 24 | 0.9047 | 5.3906 | 7.1974 | -1.8301 |
| 2023-08-18 | 24 | 0.8664 | 6.4790 | 8.4558 | 2.1582 |
| 2023-08-19 | 24 | 0.6971 | 6.8660 | 9.4716 | 4.0929 |
| 2023-08-20 | 24 | 0.9699 | 4.3519 | 5.3507 | -2.2438 |
| 2023-08-21 | 24 | 0.9542 | 9.8948 | 12.1082 | -9.8163 |
| 2023-08-22 | 24 | 0.8149 | 8.8056 | 11.8872 | -5.0785 |
| 2023-08-23 | 24 | 0.7024 | 26.0099 | 31.7708 | -26.0099 |
| 2023-08-24 | 24 | 0.5159 | 20.5273 | 26.3090 | -14.0975 |
| 2023-08-25 | 24 | 0.9110 | 9.6956 | 11.5109 | -9.6903 |
| 2023-08-26 | 24 | 0.7401 | 9.5381 | 11.6155 | -1.6350 |
| 2023-08-27 | 24 | 0.9744 | 3.1811 | 3.8425 | -1.2007 |
| 2023-08-28 | 24 | 0.9433 | 4.3874 | 5.5404 | 0.2907 |
| 2023-08-29 | 24 | 0.8911 | 10.9857 | 13.6833 | -9.1155 |
| 2023-08-30 | 24 | 0.7843 | 8.3050 | 9.7317 | 1.0054 |
| 2023-08-31 | 24 | 0.7079 | 15.1963 | 19.1604 | -13.5798 |

## 5. Original-cell monthly summary

| observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- |
| 717.0000 | 0.7457 | 10.0407 | 13.7915 | -5.4155 |

## 6. Interpretation

- Lowest RMSE: cell (214,247), 12.0308 µg/m³.
- Lowest MAE: cell (214,247), 8.9656 µg/m³.
- Neighbouring-cell metrics are diagnostic only; they do not justify replacing the established original cell.

## 7. Data handling decisions

- Original CAMS cell remains `(215,248)`.
- No neighbouring cell is substituted.
- CAMS timestamps are unchanged.
- AURN timestamps retain the established conversion.
- No values are imputed or modified.
- No bias correction is applied.

## 8. Conclusion

The nine-cell analysis documents the spatial sensitivity of August 2023 CAMS ozone comparison against ratified AURN Bloomsbury measurements. The original grid cell is retained for consistency with the established project methodology.
