# November 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis compares November 2023 CAMS ozone with ratified AURN Bloomsbury observations at the original CAMS grid cell and its eight neighbouring cells.

- CAMS source: November 2023 validated reanalysis.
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
- Ratified AURN observations: 120
- Original-cell matched observations: 120
- Original-cell coverage: 16.67%

## 3. Nine-cell comparison metrics

| lat_idx | lon_idx | latitude | longitude | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 120.0000 | 0.8730 | 7.4253 | 9.8756 | 4.7884 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 120.0000 | 0.8755 | 6.7586 | 9.3001 | 3.4144 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 120.0000 | 0.8575 | 7.4422 | 10.0397 | 4.1048 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 120.0000 | 0.8634 | 6.9833 | 9.1233 | 1.6154 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 120.0000 | 0.8574 | 7.2415 | 9.4062 | 0.0321 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 120.0000 | 0.8487 | 7.3663 | 9.6773 | -0.2629 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 120.0000 | 0.8223 | 7.8940 | 10.4363 | 3.3519 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 120.0000 | 0.8127 | 7.8569 | 10.4769 | 2.3128 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 120.0000 | 0.8115 | 7.8965 | 10.5012 | 2.1826 |

## 4. Original-cell daily diagnostics

| date | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 2023-11-01 | 13 | 0.8958 | 4.7495 | 5.1181 | 3.2740 |
| 2023-11-02 | 24 | 0.8206 | 6.0668 | 9.3098 | 4.2555 |
| 2023-11-03 | 24 | 0.9300 | 6.5490 | 8.2081 | -3.5056 |
| 2023-11-04 | 24 | 0.8029 | 9.3344 | 10.6509 | -4.8605 |
| 2023-11-05 | 24 | 0.7754 | 6.0992 | 8.7001 | -3.0879 |
| 2023-11-30 | 11 | 0.9442 | 12.1863 | 13.6194 | 12.1863 |

## 5. Original-cell monthly summary

| observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- |
| 120.0000 | 0.8574 | 7.2415 | 9.4062 | 0.0321 |

## 6. Interpretation

- Lowest RMSE: cell (215,247), 9.1233 µg/m³.
- Lowest MAE: cell (214,248), 6.7586 µg/m³.
- Neighbouring-cell metrics are diagnostic only; they do not justify replacing the established original cell.

## 7. Data handling decisions

- Original CAMS cell remains `(215,248)`.
- No neighbouring cell is substituted.
- CAMS timestamps are unchanged.
- AURN timestamps retain the established conversion.
- No values are imputed or modified.
- No bias correction is applied.

## 8. Conclusion

The nine-cell analysis documents the spatial sensitivity of November 2023 CAMS ozone comparison against ratified AURN Bloomsbury measurements. The original grid cell is retained for consistency with the established project methodology.
