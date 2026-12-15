# April 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis compares April 2023 CAMS ozone with ratified AURN Bloomsbury observations at the original CAMS grid cell and its eight neighbouring cells.

- CAMS source: April 2023 validated reanalysis.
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
- Ratified AURN observations: 716
- Original-cell matched observations: 716
- Original-cell coverage: 99.44%

## 3. Nine-cell comparison metrics

| lat_idx | lon_idx | latitude | longitude | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 716.0000 | 0.7582 | 12.1286 | 16.2199 | -3.4043 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 716.0000 | 0.7636 | 12.0943 | 16.1340 | -4.1829 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 716.0000 | 0.7691 | 11.4227 | 15.2588 | -3.1267 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 716.0000 | 0.7200 | 13.1845 | 17.7949 | -4.5676 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 716.0000 | 0.7172 | 13.3879 | 18.1160 | -5.3719 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 716.0000 | 0.7141 | 13.0856 | 17.8319 | -5.0167 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 716.0000 | 0.6871 | 13.0020 | 17.2887 | -2.1451 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 716.0000 | 0.6819 | 13.1703 | 17.4037 | -1.8710 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 716.0000 | 0.6759 | 13.1464 | 17.3280 | -1.1292 |

## 4. Original-cell daily diagnostics

| date | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 2023-04-01 | 24 | 0.3370 | 11.1843 | 13.2954 | 10.6302 |
| 2023-04-02 | 24 | 0.5348 | 11.3578 | 12.4845 | 6.4905 |
| 2023-04-03 | 24 | 0.8519 | 8.3236 | 9.6278 | 0.8688 |
| 2023-04-04 | 24 | 0.7242 | 11.9752 | 20.2273 | -10.1380 |
| 2023-04-05 | 24 | 0.7382 | 32.3635 | 37.5146 | -32.3635 |
| 2023-04-06 | 24 | 0.0742 | 12.0391 | 14.6304 | 5.3860 |
| 2023-04-07 | 24 | 0.9397 | 8.7600 | 11.3124 | -2.8203 |
| 2023-04-08 | 24 | 0.8358 | 19.5647 | 24.3532 | -17.9983 |
| 2023-04-09 | 24 | 0.9022 | 23.4254 | 28.1693 | -23.4254 |
| 2023-04-10 | 24 | 0.7595 | 7.7277 | 8.8376 | -2.3777 |
| 2023-04-11 | 24 | 0.8658 | 2.7880 | 3.4045 | -0.7201 |
| 2023-04-12 | 24 | 0.8615 | 4.6957 | 5.8408 | -0.8655 |
| 2023-04-13 | 24 | 0.8233 | 9.0428 | 11.2684 | 1.9947 |
| 2023-04-14 | 24 | 0.6928 | 12.1414 | 15.5125 | -9.2358 |
| 2023-04-15 | 24 | 0.6672 | 14.7329 | 19.0688 | -2.0868 |
| 2023-04-16 | 24 | 0.9053 | 31.3638 | 34.9394 | -31.3638 |
| 2023-04-17 | 24 | 0.9195 | 16.1821 | 18.7594 | -9.1304 |
| 2023-04-18 | 24 | -0.5785 | 10.8396 | 12.4234 | -1.7117 |
| 2023-04-19 | 24 | 0.9278 | 6.6087 | 8.4653 | 0.6817 |
| 2023-04-20 | 24 | 0.8394 | 9.0075 | 10.1066 | 6.9463 |
| 2023-04-21 | 24 | 0.6321 | 13.0333 | 17.6289 | -12.8284 |
| 2023-04-22 | 24 | 0.9748 | 8.6003 | 11.6335 | -7.3798 |
| 2023-04-23 | 24 | 0.4678 | 11.8348 | 12.9492 | -1.9937 |
| 2023-04-24 | 24 | 0.6946 | 13.6510 | 15.3034 | 13.6510 |
| 2023-04-25 | 24 | 0.3894 | 14.9874 | 19.0151 | 0.8425 |
| 2023-04-26 | 20 | -0.0855 | 18.7408 | 22.5920 | -10.0144 |
| 2023-04-27 | 24 | 0.7337 | 9.2587 | 11.8301 | -0.3224 |
| 2023-04-28 | 24 | 0.5425 | 10.7648 | 12.2594 | 2.2714 |
| 2023-04-29 | 24 | 0.9424 | 12.0625 | 14.0009 | -9.4481 |
| 2023-04-30 | 24 | 0.8487 | 25.4706 | 30.7165 | -25.4706 |

## 5. Original-cell monthly summary

| observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- |
| 716.0000 | 0.7172 | 13.3879 | 18.1160 | -5.3719 |

## 6. Interpretation

- Lowest RMSE: cell (214,249), 15.2588 µg/m³.
- Lowest MAE: cell (214,249), 11.4227 µg/m³.
- Neighbouring-cell metrics are diagnostic only; they do not justify replacing the established original cell.

## 7. Data handling decisions

- Original CAMS cell remains `(215,248)`.
- No neighbouring cell is substituted.
- CAMS timestamps are unchanged.
- AURN timestamps retain the established conversion.
- No values are imputed or modified.
- No bias correction is applied.

## 8. Conclusion

The nine-cell analysis documents the spatial sensitivity of April 2023 CAMS ozone comparison against ratified AURN Bloomsbury measurements. The original grid cell is retained for consistency with the established project methodology.
