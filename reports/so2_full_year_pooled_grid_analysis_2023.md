# Full-Year 2023 Sulphur dioxide: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis pools hourly CAMS sulphur dioxide and ratified AURN Bloomsbury observations across January–December 2023. All nine cells in the established 3×3 CAMS neighbourhood are evaluated independently.

- CAMS variable: `so2`.
- CAMS units: µg/m³.
- Original reference cell: `(215,248)`.
- Neighbourhood: rows 214–216 and columns 247–249.
- AURN station: Bloomsbury, CLL2.
- AURN filter: ratified (`R`), numeric, nonnegative.
- Matching: exact UTC hour-start timestamps.
- AURN source hour-ending timestamps are shifted back exactly one hour.
- CAMS timestamps are not shifted.
- No imputation or bias correction.
- Annual metrics are calculated from pooled hourly observations.
- No monthly metric averaging is used.

## 2. Annual source coverage

- Expected CAMS hours: 8,760.
- Ratified usable AURN observations: 8,017.
- Original-cell matched observations: 8,017.
- Original-cell annual coverage: 91.52%.

### Monthly original-cell coverage

| month | expected_hours | matched_original_cell | coverage_percent |
| --- | --- | --- | --- |
| January | 744 | 735 | 98.7903 |
| February | 672 | 638 | 94.9405 |
| March | 744 | 144 | 19.3548 |
| April | 720 | 716 | 99.4444 |
| May | 744 | 741 | 99.5968 |
| June | 720 | 708 | 98.3333 |
| July | 744 | 728 | 97.8495 |
| August | 744 | 691 | 92.8763 |
| September | 720 | 714 | 99.1667 |
| October | 744 | 742 | 99.7312 |
| November | 720 | 718 | 99.7222 |
| December | 744 | 742 | 99.7312 |

## 3. Pooled annual nine-cell metrics

| lat_idx | lon_idx | latitude | longitude | observations | coverage_percent | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 8017.0000 | 91.5183 | 0.1603 | 0.9967 | 2.2750 | 0.6133 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 8017.0000 | 91.5183 | 0.1554 | 1.2042 | 2.4816 | 0.8946 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 8017.0000 | 91.5183 | 0.1512 | 1.1578 | 2.4206 | 0.8435 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 8017.0000 | 91.5183 | 0.1577 | 1.0801 | 2.3515 | 0.7348 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 8017.0000 | 91.5183 | 0.1543 | 1.2160 | 2.4871 | 0.9212 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 8017.0000 | 91.5183 | 0.1464 | 1.2868 | 2.5569 | 1.0077 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 8017.0000 | 91.5183 | 0.1561 | 0.8103 | 2.0853 | 0.3173 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 8017.0000 | 91.5183 | 0.1526 | 0.8787 | 2.1477 | 0.4401 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 8017.0000 | 91.5183 | 0.1474 | 0.9401 | 2.1951 | 0.5434 |

## 4. Original-cell annual metrics

| observations | coverage_percent | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 8017.0000 | 91.5183 | 0.1543 | 1.2160 | 2.4871 | 0.9212 |

## 5. Original-cell daily diagnostics

Daily metrics are supplementary diagnostics. They are not averaged to obtain the annual metrics.

- Days represented: 340.
- Days in 2023: 365.

## 6. Spatial sensitivity

- Lowest annual RMSE: cell (216,247), 2.0853 µg/m³.
- Lowest annual MAE: cell (216,247), 0.8103 µg/m³.
- Neighbouring-cell results are sensitivity diagnostics only. The original cell remains the official reference.

## 7. Data quality and interpretation

- All 12 monthly original-cell match counts were checked against the existing monthly validation CSV record counts.
- The annual original-cell matched count is the sum of the monthly matched observations.
- Missing or unratified AURN observations were not imputed.
- Monthly coverage differences are retained as observed; missing or unratified observations are not imputed.
- Correlation, MAE, RMSE and bias are pooled from hourly records separately for each grid cell.

## 8. Conclusion

This report provides a full-year 2023 comparison of CAMS sulphur dioxide against ratified AURN Bloomsbury observations across the established nine-cell neighbourhood. The original CAMS cell `(215,248)` remains the official reference; neighbouring cells are retained for spatial sensitivity analysis and are not substituted.
