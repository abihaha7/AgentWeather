# October 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis compares October 2023 CAMS ozone with ratified AURN Bloomsbury observations at the original CAMS grid cell and its eight neighbouring cells.

- CAMS source: October 2023 validated reanalysis.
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
- Ratified AURN observations: 727
- Original-cell matched observations: 727
- Original-cell coverage: 97.72%

## 3. Nine-cell comparison metrics

| lat_idx | lon_idx | latitude | longitude | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 727.0000 | 0.8032 | 9.6522 | 12.4608 | -1.5234 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 727.0000 | 0.8021 | 9.7683 | 12.6449 | -2.3567 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 727.0000 | 0.8033 | 9.5087 | 12.2599 | -1.4787 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 727.0000 | 0.7974 | 10.3524 | 13.4404 | -4.3759 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 727.0000 | 0.7922 | 10.7902 | 14.0695 | -5.5932 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 727.0000 | 0.7831 | 10.8842 | 14.2352 | -5.6973 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 727.0000 | 0.7764 | 10.1683 | 13.1545 | -2.6912 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 727.0000 | 0.7684 | 10.4353 | 13.5462 | -3.3043 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 727.0000 | 0.7514 | 10.7890 | 13.9536 | -3.2833 |

## 4. Original-cell daily diagnostics

| date | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 2023-10-01 | 24 | 0.8185 | 9.7916 | 12.6148 | -8.7219 |
| 2023-10-02 | 24 | 0.2354 | 14.4676 | 16.8450 | -7.1070 |
| 2023-10-03 | 24 | 0.6277 | 7.2227 | 9.0956 | 6.1005 |
| 2023-10-04 | 24 | 0.8830 | 7.3547 | 9.0194 | -6.7843 |
| 2023-10-05 | 24 | 0.8510 | 9.3314 | 10.6252 | -8.6404 |
| 2023-10-06 | 24 | 0.5931 | 7.3002 | 11.2439 | -6.2418 |
| 2023-10-07 | 24 | 0.9566 | 13.4410 | 14.9237 | -13.4410 |
| 2023-10-08 | 24 | 0.8457 | 16.5702 | 19.3201 | -15.0324 |
| 2023-10-09 | 24 | 0.4913 | 16.2047 | 18.7454 | -11.5894 |
| 2023-10-10 | 24 | 0.9209 | 17.8882 | 20.4349 | -15.8995 |
| 2023-10-11 | 22 | 0.6072 | 9.5638 | 11.5633 | -6.6978 |
| 2023-10-12 | 24 | 0.4634 | 12.3373 | 14.5362 | 0.9799 |
| 2023-10-13 | 24 | 0.5231 | 9.5164 | 13.5078 | 5.0817 |
| 2023-10-14 | 24 | 0.9149 | 8.4087 | 9.0956 | 6.9051 |
| 2023-10-15 | 24 | 0.9114 | 8.9484 | 11.7755 | 2.6474 |
| 2023-10-16 | 24 | 0.8705 | 7.7993 | 9.1692 | -3.0511 |
| 2023-10-17 | 24 | 0.7803 | 5.8545 | 7.7080 | -2.3898 |
| 2023-10-18 | 24 | 0.7557 | 4.7972 | 5.8401 | 0.8193 |
| 2023-10-19 | 24 | 0.9553 | 4.3121 | 5.6210 | -2.4562 |
| 2023-10-20 | 24 | 0.2636 | 15.9240 | 19.0084 | -14.5637 |
| 2023-10-21 | 24 | 0.8218 | 6.8424 | 9.1912 | -3.0710 |
| 2023-10-22 | 24 | 0.8389 | 12.0308 | 14.7950 | -10.1089 |
| 2023-10-23 | 24 | 0.6604 | 10.3709 | 13.5360 | -6.3528 |
| 2023-10-24 | 24 | 0.9050 | 25.7700 | 27.4018 | -25.7700 |
| 2023-10-25 | 24 | 0.8413 | 6.6584 | 8.3739 | -0.7393 |
| 2023-10-26 | 24 | 0.7849 | 17.9004 | 22.0489 | -17.8004 |
| 2023-10-27 | 24 | 0.7777 | 8.7722 | 11.3594 | -4.1328 |
| 2023-10-28 | 24 | 0.7108 | 9.6956 | 11.0788 | 7.6095 |
| 2023-10-29 | 24 | 0.0933 | 4.0832 | 5.7596 | 0.9681 |
| 2023-10-30 | 23 | 0.7494 | 12.8146 | 16.5558 | -4.4798 |
| 2023-10-31 | 10 | 0.2227 | 14.9084 | 18.0275 | -14.9084 |

## 5. Original-cell monthly summary

| observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- |
| 727.0000 | 0.7922 | 10.7902 | 14.0695 | -5.5932 |

## 6. Interpretation

- Lowest RMSE: cell (214,249), 12.2599 µg/m³.
- Lowest MAE: cell (214,249), 9.5087 µg/m³.
- Neighbouring-cell metrics are diagnostic only; they do not justify replacing the established original cell.

## 7. Data handling decisions

- Original CAMS cell remains `(215,248)`.
- No neighbouring cell is substituted.
- CAMS timestamps are unchanged.
- AURN timestamps retain the established conversion.
- No values are imputed or modified.
- No bias correction is applied.

## 8. Conclusion

The nine-cell analysis documents the spatial sensitivity of October 2023 CAMS ozone comparison against ratified AURN Bloomsbury measurements. The original grid cell is retained for consistency with the established project methodology.
