# December 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis compares December 2023 CAMS ozone with ratified AURN Bloomsbury observations at the original CAMS grid cell and its eight neighbouring cells.

- CAMS source: December 2023 validated reanalysis.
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
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 742.0000 | 0.9151 | 7.8601 | 10.2166 | 4.4400 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 742.0000 | 0.9171 | 7.3087 | 9.6802 | 3.0411 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 742.0000 | 0.9159 | 7.2032 | 9.7280 | 3.1775 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 742.0000 | 0.9075 | 7.7692 | 10.0763 | 2.8148 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 742.0000 | 0.9066 | 7.4341 | 9.8428 | 1.1972 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 742.0000 | 0.9045 | 7.3174 | 9.8247 | 0.4692 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 742.0000 | 0.8935 | 8.6122 | 10.8471 | 3.8464 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 742.0000 | 0.8889 | 8.5021 | 10.7949 | 2.9663 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 742.0000 | 0.8828 | 8.5179 | 10.9125 | 2.4515 |

## 4. Original-cell daily diagnostics

| date | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 2023-12-01 | 24 | 0.4210 | 9.5846 | 11.1015 | 4.6551 |
| 2023-12-02 | 24 | -0.1377 | 10.7971 | 14.7607 | -8.7717 |
| 2023-12-03 | 23 | 0.2362 | 14.1580 | 16.8354 | -4.4286 |
| 2023-12-04 | 24 | 0.8616 | 7.3018 | 9.2272 | 4.8057 |
| 2023-12-05 | 24 | 0.0746 | 6.6000 | 8.9839 | 1.3073 |
| 2023-12-06 | 23 | 0.7422 | 6.2581 | 9.0245 | -6.0505 |
| 2023-12-07 | 24 | 0.6804 | 6.2147 | 7.3874 | 3.8516 |
| 2023-12-08 | 24 | 0.8129 | 7.2071 | 8.9364 | -4.4577 |
| 2023-12-09 | 24 | 0.4102 | 7.9877 | 8.6926 | 4.6357 |
| 2023-12-10 | 24 | 0.6765 | 7.7447 | 9.0406 | 7.2493 |
| 2023-12-11 | 24 | 0.9213 | 8.5488 | 11.3897 | 1.9063 |
| 2023-12-12 | 24 | 0.3934 | 10.2944 | 12.7675 | -0.0645 |
| 2023-12-13 | 24 | 0.4849 | 6.7874 | 8.7725 | 4.8377 |
| 2023-12-14 | 24 | 0.9307 | 3.9758 | 4.7655 | 2.8966 |
| 2023-12-15 | 24 | -0.3548 | 11.1790 | 13.0917 | 0.1076 |
| 2023-12-16 | 24 | 0.3338 | 8.4477 | 9.8790 | -1.9380 |
| 2023-12-17 | 24 | 0.3127 | 6.1540 | 7.4717 | -4.8652 |
| 2023-12-18 | 24 | 0.7027 | 7.9458 | 8.7356 | -7.9458 |
| 2023-12-19 | 24 | 0.5470 | 10.4585 | 14.5160 | 7.7835 |
| 2023-12-20 | 24 | 0.4433 | 12.1475 | 13.6959 | 12.1475 |
| 2023-12-21 | 24 | 0.2146 | 9.0532 | 9.9174 | 9.0532 |
| 2023-12-22 | 24 | 0.4148 | 12.7905 | 13.8447 | 12.7905 |
| 2023-12-23 | 24 | 0.6147 | 4.2773 | 5.1749 | 4.1990 |
| 2023-12-24 | 24 | 0.6379 | 2.6213 | 3.2870 | 2.2285 |
| 2023-12-25 | 24 | 0.5605 | 3.2616 | 4.1282 | -2.3883 |
| 2023-12-26 | 24 | 0.9503 | 9.3018 | 12.8549 | -6.7877 |
| 2023-12-27 | 24 | 0.9224 | 4.4993 | 6.2755 | -1.9943 |
| 2023-12-28 | 24 | 0.5901 | 3.6831 | 4.4804 | 1.2437 |
| 2023-12-29 | 24 | 0.7396 | 3.6799 | 4.7845 | 1.0685 |
| 2023-12-30 | 24 | 0.8724 | 2.6450 | 3.5136 | 0.0151 |
| 2023-12-31 | 24 | 0.8576 | 5.0820 | 7.1031 | -0.5128 |

## 5. Original-cell monthly summary

| observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- |
| 742.0000 | 0.9066 | 7.4341 | 9.8428 | 1.1972 |

## 6. Interpretation

- Lowest RMSE: cell (214,248), 9.6802 µg/m³.
- Lowest MAE: cell (214,249), 7.2032 µg/m³.
- Neighbouring-cell metrics are diagnostic only; they do not justify replacing the established original cell.

## 7. Data handling decisions

- Original CAMS cell remains `(215,248)`.
- No neighbouring cell is substituted.
- CAMS timestamps are unchanged.
- AURN timestamps retain the established conversion.
- No values are imputed or modified.
- No bias correction is applied.

## 8. Conclusion

The nine-cell analysis documents the spatial sensitivity of December 2023 CAMS ozone comparison against ratified AURN Bloomsbury measurements. The original grid cell is retained for consistency with the established project methodology.
