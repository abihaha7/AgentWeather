# March 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis compares March 2023 CAMS ozone with ratified AURN Bloomsbury observations at the original CAMS grid cell and its eight neighbouring cells.

- CAMS source: March 2023 validated reanalysis.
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
- Ratified AURN observations: 744
- Original-cell matched observations: 744
- Original-cell coverage: 100.00%

## 3. Nine-cell comparison metrics

| lat_idx | lon_idx | latitude | longitude | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 744.0000 | 0.8048 | 9.4464 | 12.6381 | 3.1299 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 744.0000 | 0.7965 | 9.6753 | 13.0183 | 1.2746 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 744.0000 | 0.8017 | 9.5741 | 12.7263 | 1.9916 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 744.0000 | 0.7805 | 9.6474 | 12.9092 | 2.1937 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 744.0000 | 0.7686 | 10.0127 | 13.4847 | 0.4233 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 744.0000 | 0.7663 | 10.1061 | 13.5217 | 0.2330 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 744.0000 | 0.7189 | 10.5408 | 14.3294 | 4.3492 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 744.0000 | 0.7077 | 10.7265 | 14.5336 | 3.6659 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 744.0000 | 0.7025 | 10.8594 | 14.6658 | 3.7048 |

## 4. Original-cell daily diagnostics

| date | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 2023-03-01 | 24 | 0.0937 | 11.9911 | 14.5212 | -3.2240 |
| 2023-03-02 | 24 | 0.8311 | 6.8708 | 8.0806 | 3.9909 |
| 2023-03-03 | 24 | 0.2596 | 11.6699 | 14.1022 | 5.5165 |
| 2023-03-04 | 24 | 0.4609 | 13.8036 | 16.5122 | 5.7873 |
| 2023-03-05 | 24 | 0.7295 | 13.7209 | 16.5407 | -4.1703 |
| 2023-03-06 | 24 | 0.8431 | 12.5363 | 14.0014 | -9.3759 |
| 2023-03-07 | 24 | 0.5445 | 14.9191 | 16.2871 | -1.5561 |
| 2023-03-08 | 24 | 0.8759 | 15.0155 | 16.8341 | 14.8105 |
| 2023-03-09 | 24 | 0.4658 | 15.1795 | 18.0749 | -0.2158 |
| 2023-03-10 | 24 | 0.7811 | 15.9761 | 19.7486 | 10.0245 |
| 2023-03-11 | 24 | 0.9475 | 8.6082 | 11.9940 | -7.3824 |
| 2023-03-12 | 24 | 0.9727 | 3.8218 | 4.5619 | 3.5556 |
| 2023-03-13 | 24 | 0.9268 | 5.0665 | 6.0335 | 1.5465 |
| 2023-03-14 | 24 | 0.4581 | 21.0312 | 23.4006 | 21.0312 |
| 2023-03-15 | 24 | 0.8714 | 8.0180 | 9.9570 | -2.1060 |
| 2023-03-16 | 24 | 0.8559 | 5.8059 | 7.7787 | -3.5878 |
| 2023-03-17 | 24 | 0.7830 | 6.9056 | 9.4712 | -4.4596 |
| 2023-03-18 | 24 | 0.3450 | 12.0384 | 15.2547 | -10.9797 |
| 2023-03-19 | 24 | 0.1771 | 17.1046 | 18.0502 | 3.1638 |
| 2023-03-20 | 24 | 0.6781 | 4.5256 | 5.8050 | -2.7515 |
| 2023-03-21 | 24 | 0.9255 | 3.1256 | 3.5746 | 1.6229 |
| 2023-03-22 | 24 | 0.6785 | 3.6686 | 4.5983 | -1.8894 |
| 2023-03-23 | 24 | 0.7193 | 4.5491 | 5.7837 | -1.5371 |
| 2023-03-24 | 24 | 0.4418 | 5.1362 | 6.5240 | 3.4546 |
| 2023-03-25 | 24 | 0.4801 | 8.9770 | 11.3966 | 0.5643 |
| 2023-03-26 | 24 | -0.2600 | 17.0943 | 20.8386 | -0.9120 |
| 2023-03-27 | 24 | 0.5229 | 16.5732 | 23.8504 | -10.2676 |
| 2023-03-28 | 24 | 0.4245 | 8.8041 | 12.4736 | -0.0737 |
| 2023-03-29 | 24 | 0.6905 | 7.5987 | 8.8265 | 2.2364 |
| 2023-03-30 | 24 | 0.2226 | 5.5328 | 6.6330 | -0.1950 |
| 2023-03-31 | 24 | 0.9607 | 4.7242 | 6.6092 | 0.5022 |

## 5. Original-cell monthly summary

| observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- |
| 744.0000 | 0.7686 | 10.0127 | 13.4847 | 0.4233 |

## 6. Interpretation

- Lowest RMSE: cell (214,247), 12.6381 µg/m³.
- Lowest MAE: cell (214,247), 9.4464 µg/m³.
- Neighbouring-cell metrics are diagnostic only; they do not justify replacing the established original cell.

## 7. Data handling decisions

- Original CAMS cell remains `(215,248)`.
- No neighbouring cell is substituted.
- CAMS timestamps are unchanged.
- AURN timestamps retain the established conversion.
- No values are imputed or modified.
- No bias correction is applied.

## 8. Conclusion

The nine-cell analysis documents the spatial sensitivity of March 2023 CAMS ozone comparison against ratified AURN Bloomsbury measurements. The original grid cell is retained for consistency with the established project methodology.
