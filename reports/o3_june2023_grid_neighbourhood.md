# June 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis compares June 2023 CAMS ozone with ratified AURN Bloomsbury observations at the original CAMS grid cell and its eight neighbouring cells.

- CAMS source: June 2023 validated reanalysis.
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
- Ratified AURN observations: 720
- Original-cell matched observations: 720
- Original-cell coverage: 100.00%

## 3. Nine-cell comparison metrics

| lat_idx | lon_idx | latitude | longitude | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 720.0000 | 0.8629 | 11.1774 | 14.9838 | -4.8373 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 720.0000 | 0.8618 | 11.3439 | 15.3397 | -5.6225 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 720.0000 | 0.8594 | 11.4445 | 15.4403 | -5.5277 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 720.0000 | 0.8757 | 10.7823 | 14.3825 | -5.0040 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 720.0000 | 0.8706 | 11.2679 | 15.0402 | -5.8577 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 720.0000 | 0.8716 | 11.5374 | 15.2051 | -6.3328 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 720.0000 | 0.8895 | 10.1751 | 13.3588 | -4.3258 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 720.0000 | 0.8891 | 10.1749 | 13.3495 | -4.1270 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 720.0000 | 0.8912 | 10.1593 | 13.2474 | -4.0595 |

## 4. Original-cell daily diagnostics

| date | observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 2023-06-01 | 24 | 0.5931 | 7.1036 | 8.4092 | 2.0157 |
| 2023-06-02 | 24 | 0.6438 | 7.1382 | 7.9172 | 1.0988 |
| 2023-06-03 | 24 | 0.9046 | 6.8466 | 9.0658 | 3.5831 |
| 2023-06-04 | 24 | 0.9575 | 5.5193 | 6.2541 | 4.1129 |
| 2023-06-05 | 24 | -0.0625 | 9.6912 | 11.2221 | 1.0514 |
| 2023-06-06 | 24 | -0.4067 | 9.8712 | 11.4716 | 1.1916 |
| 2023-06-07 | 24 | 0.3233 | 14.5371 | 16.5118 | -0.4123 |
| 2023-06-08 | 24 | 0.8009 | 9.3983 | 11.0741 | -0.9809 |
| 2023-06-09 | 24 | 0.9590 | 5.5807 | 6.6093 | 1.0754 |
| 2023-06-10 | 24 | 0.9808 | 16.2634 | 19.6988 | -13.4193 |
| 2023-06-11 | 24 | 0.8821 | 26.1660 | 29.7188 | -25.4454 |
| 2023-06-12 | 24 | 0.5834 | 28.7170 | 34.5060 | -20.0296 |
| 2023-06-13 | 24 | 0.9577 | 8.5458 | 10.9975 | -6.7431 |
| 2023-06-14 | 24 | 0.9608 | 10.0635 | 11.9183 | -7.7256 |
| 2023-06-15 | 24 | 0.9199 | 12.8340 | 16.0256 | -11.1557 |
| 2023-06-16 | 24 | 0.9235 | 12.3449 | 15.1999 | -10.6787 |
| 2023-06-17 | 24 | 0.9238 | 10.7312 | 12.6261 | -9.8102 |
| 2023-06-18 | 24 | 0.9037 | 12.3684 | 16.1225 | -11.5472 |
| 2023-06-19 | 24 | 0.8066 | 6.8973 | 11.9992 | -5.5627 |
| 2023-06-20 | 24 | 0.7496 | 14.6865 | 19.6431 | -8.3402 |
| 2023-06-21 | 24 | 0.8788 | 15.4595 | 18.1169 | -15.4595 |
| 2023-06-22 | 24 | 0.8888 | 14.5782 | 17.5018 | -7.1425 |
| 2023-06-23 | 24 | 0.9476 | 10.5960 | 12.9087 | -9.9495 |
| 2023-06-24 | 24 | 0.7266 | 9.0254 | 11.4368 | -2.9224 |
| 2023-06-25 | 24 | 0.9877 | 8.1460 | 9.4115 | -7.4111 |
| 2023-06-26 | 24 | 0.6915 | 7.5817 | 9.0317 | -4.6336 |
| 2023-06-27 | 24 | 0.9212 | 8.4744 | 10.1164 | -7.8090 |
| 2023-06-28 | 24 | 0.4982 | 8.1885 | 10.2635 | 0.0981 |
| 2023-06-29 | 24 | 0.8377 | 11.8869 | 13.7981 | 5.1830 |
| 2023-06-30 | 24 | 0.7546 | 8.7962 | 13.1494 | -7.9633 |

## 5. Original-cell monthly summary

| observations | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- |
| 720.0000 | 0.8706 | 11.2679 | 15.0402 | -5.8577 |

## 6. Interpretation

- Lowest RMSE: cell (216,249), 13.2474 µg/m³.
- Lowest MAE: cell (216,249), 10.1593 µg/m³.
- Neighbouring-cell metrics are diagnostic only; they do not justify replacing the established original cell.

## 7. Data handling decisions

- Original CAMS cell remains `(215,248)`.
- No neighbouring cell is substituted.
- CAMS timestamps are unchanged.
- AURN timestamps retain the established conversion.
- No values are imputed or modified.
- No bias correction is applied.

## 8. Conclusion

The nine-cell analysis documents the spatial sensitivity of June 2023 CAMS ozone comparison against ratified AURN Bloomsbury measurements. The original grid cell is retained for consistency with the established project methodology.
