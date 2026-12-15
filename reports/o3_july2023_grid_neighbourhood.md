# July 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis compares July 2023 CAMS ozone with ratified AURN Bloomsbury observations at the original CAMS grid cell and its eight neighbouring cells.

- CAMS source: July 2023 validated reanalysis.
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
- Ratified AURN observations: 742
- Original-cell matched observations: 742
- Original-cell coverage: 99.73%

## 3. Nine-cell comparison metrics

| lat_idx | lon_idx | latitude | longitude | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 742.0000 | 0.7790 | 7.7950 | 10.2059 | 0.2714 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 742.0000 | 0.7735 | 8.0349 | 10.5013 | -0.2247 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 742.0000 | 0.7727 | 8.0100 | 10.5895 | -0.0709 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 742.0000 | 0.7790 | 7.9846 | 10.2280 | -0.5614 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 742.0000 | 0.7724 | 8.2658 | 10.6135 | -1.1552 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 742.0000 | 0.7701 | 8.4584 | 10.8945 | -1.5890 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 742.0000 | 0.7746 | 7.8953 | 10.1189 | -0.3006 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 742.0000 | 0.7698 | 8.0332 | 10.3840 | -0.2873 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 742.0000 | 0.7682 | 8.1223 | 10.5603 | -0.2760 |

## 4. Original-cell daily diagnostics

| date | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 2023-07-01 | 24 | 0.9283 | 7.4282 | 8.9297 | 6.1389 |
| 2023-07-02 | 24 | 0.9367 | 5.0997 | 6.3860 | -1.3410 |
| 2023-07-03 | 24 | 0.8123 | 6.0189 | 6.8669 | -5.7929 |
| 2023-07-04 | 24 | 0.3073 | 13.4140 | 14.7202 | -1.7349 |
| 2023-07-05 | 24 | 0.8690 | 7.3580 | 9.0172 | 5.3699 |
| 2023-07-06 | 24 | 0.9639 | 8.6189 | 10.0911 | -8.3630 |
| 2023-07-07 | 24 | 0.9174 | 11.2859 | 12.7702 | 3.6491 |
| 2023-07-08 | 24 | 0.4031 | 17.0967 | 22.4122 | 12.5150 |
| 2023-07-09 | 24 | 0.9233 | 11.9330 | 14.5818 | -11.9330 |
| 2023-07-10 | 24 | 0.9117 | 10.5806 | 12.3031 | -10.5806 |
| 2023-07-11 | 24 | 0.7810 | 9.2642 | 10.3541 | -9.0678 |
| 2023-07-12 | 24 | 0.8784 | 3.4273 | 4.0359 | -1.2154 |
| 2023-07-13 | 24 | 0.9198 | 3.3771 | 5.3633 | -1.9243 |
| 2023-07-14 | 24 | -0.0562 | 18.2049 | 20.6386 | 4.9429 |
| 2023-07-15 | 24 | 0.8291 | 4.3824 | 5.8523 | -3.0247 |
| 2023-07-16 | 24 | 0.8998 | 8.0613 | 9.2825 | -8.0613 |
| 2023-07-17 | 24 | 0.9739 | 5.1470 | 6.1686 | -4.8568 |
| 2023-07-18 | 22 | 0.9821 | 10.1177 | 10.9834 | -10.0728 |
| 2023-07-19 | 24 | 0.6638 | 9.9190 | 11.3286 | 0.7987 |
| 2023-07-20 | 24 | 0.9590 | 8.5002 | 9.1299 | -0.3846 |
| 2023-07-21 | 24 | 0.8474 | 7.0857 | 8.3392 | -1.8381 |
| 2023-07-22 | 24 | 0.3774 | 10.5893 | 11.6607 | -0.8919 |
| 2023-07-23 | 24 | 0.9217 | 4.7859 | 5.6174 | -0.4251 |
| 2023-07-24 | 24 | 0.5998 | 11.1274 | 13.1798 | 6.5728 |
| 2023-07-25 | 24 | 0.8903 | 6.7794 | 8.8005 | 2.5243 |
| 2023-07-26 | 24 | 0.9316 | 6.4837 | 8.2333 | -1.3164 |
| 2023-07-27 | 24 | 0.7528 | 4.4306 | 5.5925 | 2.6829 |
| 2023-07-28 | 24 | 0.9201 | 3.6978 | 4.5897 | -1.6507 |
| 2023-07-29 | 24 | 0.9270 | 7.4729 | 8.2975 | -6.2352 |
| 2023-07-30 | 24 | 0.2652 | 7.4679 | 8.7286 | 2.2290 |
| 2023-07-31 | 24 | 0.8879 | 7.2384 | 8.5689 | 6.7337 |

## 5. Original-cell monthly summary

| observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- |
| 742.0000 | 0.7724 | 8.2658 | 10.6135 | -1.1552 |

## 6. Interpretation

- Lowest RMSE: cell (216,247), 10.1189 µg/m³.
- Lowest MAE: cell (214,247), 7.7950 µg/m³.
- Neighbouring-cell metrics are diagnostic only; they do not justify replacing the established original cell.

## 7. Data handling decisions

- Original CAMS cell remains `(215,248)`.
- No neighbouring cell is substituted.
- CAMS timestamps are unchanged.
- AURN timestamps retain the established conversion.
- No values are imputed or modified.
- No bias correction is applied.

## 8. Conclusion

The nine-cell analysis documents the spatial sensitivity of July 2023 CAMS ozone comparison against ratified AURN Bloomsbury measurements. The original grid cell is retained for consistency with the established project methodology.
