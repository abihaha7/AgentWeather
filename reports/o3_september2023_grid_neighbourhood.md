# September 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis compares September 2023 CAMS ozone with ratified AURN Bloomsbury observations at the original CAMS grid cell and its eight neighbouring cells.

- CAMS source: September 2023 validated reanalysis.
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

- CAMS hourly records: 720
- Ratified AURN observations: 719
- Original-cell matched observations: 719
- Original-cell coverage: 99.86%

## 3. Nine-cell comparison metrics

| lat_idx | lon_idx | latitude | longitude | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 719.0000 | 0.8661 | 12.3149 | 16.1997 | -7.2079 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 719.0000 | 0.8680 | 12.6117 | 16.4513 | -7.9861 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 719.0000 | 0.8679 | 12.4884 | 16.1733 | -7.4816 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 719.0000 | 0.8671 | 12.6556 | 16.6246 | -8.0658 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 719.0000 | 0.8637 | 13.3166 | 17.4327 | -9.1861 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 719.0000 | 0.8592 | 13.4661 | 17.8794 | -9.5555 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 719.0000 | 0.8689 | 11.9015 | 15.4326 | -5.9690 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 719.0000 | 0.8659 | 11.9997 | 15.6705 | -6.0079 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 719.0000 | 0.8627 | 11.8521 | 15.7988 | -5.8056 |

## 4. Original-cell daily diagnostics

| date | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 2023-09-01 | 24 | 0.6687 | 15.4250 | 18.1454 | -7.7715 |
| 2023-09-02 | 24 | 0.8784 | 13.6868 | 16.6067 | -13.2447 |
| 2023-09-03 | 24 | 0.9612 | 13.9978 | 15.2050 | -13.1995 |
| 2023-09-04 | 24 | 0.8924 | 12.4849 | 15.1787 | -6.2260 |
| 2023-09-05 | 24 | 0.8297 | 13.6506 | 18.4047 | -7.9283 |
| 2023-09-06 | 24 | 0.9055 | 20.3561 | 24.8689 | -16.0311 |
| 2023-09-07 | 24 | 0.9695 | 19.0199 | 21.1927 | -16.9087 |
| 2023-09-08 | 24 | 0.8605 | 24.6134 | 30.7146 | -15.9628 |
| 2023-09-09 | 24 | 0.9655 | 34.6481 | 37.5422 | -34.6481 |
| 2023-09-10 | 24 | 0.9137 | 19.8079 | 23.9290 | -17.9447 |
| 2023-09-11 | 24 | 0.7950 | 18.2621 | 19.4917 | -18.0844 |
| 2023-09-12 | 24 | 0.6600 | 11.8352 | 14.7320 | -5.4574 |
| 2023-09-13 | 24 | 0.1580 | 12.8420 | 14.9456 | 1.6014 |
| 2023-09-14 | 24 | 0.9729 | 16.6867 | 19.3278 | -16.6867 |
| 2023-09-15 | 24 | 0.8228 | 14.9274 | 19.8749 | -9.1284 |
| 2023-09-16 | 24 | 0.9671 | 13.9745 | 15.7958 | -13.4951 |
| 2023-09-17 | 24 | 0.7005 | 11.7664 | 14.0584 | -2.8456 |
| 2023-09-18 | 24 | 0.8348 | 4.3787 | 5.7998 | -0.1249 |
| 2023-09-19 | 24 | 0.8234 | 3.9302 | 4.4661 | 2.4631 |
| 2023-09-20 | 24 | 0.6457 | 7.4583 | 8.8800 | -2.8392 |
| 2023-09-21 | 24 | 0.6758 | 12.2874 | 14.7641 | -7.9190 |
| 2023-09-22 | 24 | 0.8313 | 7.6525 | 11.4254 | -3.3739 |
| 2023-09-23 | 24 | 0.9044 | 5.3315 | 7.1969 | -0.5215 |
| 2023-09-24 | 23 | 0.7438 | 3.8774 | 5.7378 | 1.3092 |
| 2023-09-25 | 24 | 0.6032 | 12.0077 | 14.4314 | -6.4974 |
| 2023-09-26 | 24 | 0.8182 | 16.1221 | 18.5770 | -15.4135 |
| 2023-09-27 | 24 | 0.8736 | 12.2726 | 16.0963 | -11.3705 |
| 2023-09-28 | 24 | 0.6408 | 7.7941 | 8.5537 | -5.2316 |
| 2023-09-29 | 24 | 0.8917 | 5.5781 | 6.3526 | 0.7635 |
| 2023-09-30 | 24 | 0.9862 | 12.4285 | 13.4007 | -12.4285 |

## 5. Original-cell monthly summary

| observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- |
| 719.0000 | 0.8637 | 13.3166 | 17.4327 | -9.1861 |

## 6. Interpretation

- Lowest RMSE: cell (216,247), 15.4326 µg/m³.
- Lowest MAE: cell (216,249), 11.8521 µg/m³.
- Neighbouring-cell metrics are diagnostic only; they do not justify replacing the established original cell.

## 7. Data handling decisions

- Original CAMS cell remains `(215,248)`.
- No neighbouring cell is substituted.
- CAMS timestamps are unchanged.
- AURN timestamps retain the established conversion.
- No values are imputed or modified.
- No bias correction is applied.

## 8. Conclusion

The nine-cell analysis documents the spatial sensitivity of September 2023 CAMS ozone comparison against ratified AURN Bloomsbury measurements. The original grid cell is retained for consistency with the established project methodology.
