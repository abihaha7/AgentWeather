# Full-Year 2023 Ozone: Nine-Cell Grid-Neighbourhood Analysis

## 1. Scope and methodology

This analysis pools hourly CAMS ozone and ratified AURN Bloomsbury observations across January–December 2023. All nine cells in the established 3×3 CAMS neighbourhood are evaluated independently.

- CAMS variable: `o3`.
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
- Ratified usable AURN observations: 7,940.
- Original-cell matched observations: 7,940.
- Original-cell annual coverage: 90.64%.

### Monthly original-cell coverage

| month | expected_hours | matched_original_cell | coverage_percent |
| --- | --- | --- | --- |
| January | 744 | 579 | 77.8226 |
| February | 672 | 671 | 99.8512 |
| March | 744 | 744 | 100.0000 |
| April | 720 | 716 | 99.4444 |
| May | 744 | 743 | 99.8656 |
| June | 720 | 720 | 100.0000 |
| July | 744 | 742 | 99.7312 |
| August | 744 | 717 | 96.3710 |
| September | 720 | 719 | 99.8611 |
| October | 744 | 727 | 97.7151 |
| November | 720 | 120 | 16.6667 |
| December | 744 | 742 | 99.7312 |

## 3. Pooled annual nine-cell metrics

| lat_idx | lon_idx | latitude | longitude | observations | coverage_percent | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 214.0000 | 247.0000 | 51.4500 | -0.2500 | 7940.0000 | 90.6393 | 0.8408 | 9.7965 | 13.1653 | -0.8166 |
| 214.0000 | 248.0000 | 51.4500 | -0.1500 | 7940.0000 | 90.6393 | 0.8427 | 9.8406 | 13.3026 | -1.9449 |
| 214.0000 | 249.0000 | 51.4500 | -0.0500 | 7940.0000 | 90.6393 | 0.8441 | 9.7363 | 13.1173 | -1.5086 |
| 215.0000 | 247.0000 | 51.5500 | -0.2500 | 7940.0000 | 90.6393 | 0.8310 | 10.2266 | 13.7301 | -1.7497 |
| 215.0000 | 248.0000 | 51.5500 | -0.1500 | 7940.0000 | 90.6393 | 0.8309 | 10.4403 | 14.1214 | -3.0288 |
| 215.0000 | 249.0000 | 51.5500 | -0.0500 | 7940.0000 | 90.6393 | 0.8308 | 10.5431 | 14.2436 | -3.4247 |
| 216.0000 | 247.0000 | 51.6500 | -0.2500 | 7940.0000 | 90.6393 | 0.8172 | 10.4532 | 13.8136 | -0.0526 |
| 216.0000 | 248.0000 | 51.6500 | -0.1500 | 7940.0000 | 90.6393 | 0.8179 | 10.5175 | 13.9180 | -0.3866 |
| 216.0000 | 249.0000 | 51.6500 | -0.0500 | 7940.0000 | 90.6393 | 0.8179 | 10.5592 | 13.9768 | -0.4092 |

## 4. Original-cell annual metrics

| observations | coverage_percent | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| 7940.0000 | 90.6393 | 0.8309 | 10.4403 | 14.1214 | -3.0288 |

## 5. Original-cell daily diagnostics

Daily metrics are supplementary diagnostics. They are not averaged to obtain the annual metrics.

- Days represented: 336.
- Days in 2023: 365.

## 6. Spatial sensitivity

- Lowest annual RMSE: cell (214,249), 13.1173 µg/m³.
- Lowest annual MAE: cell (214,249), 9.7363 µg/m³.
- Neighbouring-cell results are sensitivity diagnostics only. The original cell remains the official reference.

## 7. Data quality and interpretation

- All 12 monthly original-cell match counts were checked against the existing monthly validation CSV record counts.
- The annual original-cell matched count is the sum of the monthly matched observations.
- Missing or unratified AURN observations were not imputed.
- November has substantially lower coverage than the other months and must be considered when interpreting annual results.
- Correlation, MAE, RMSE and bias are pooled from hourly records separately for each grid cell.

## 8. Conclusion

This report provides a full-year 2023 comparison of CAMS ozone against ratified AURN Bloomsbury observations across the established nine-cell neighbourhood. The original CAMS cell `(215,248)` remains the official reference; neighbouring cells are retained for spatial sensitivity analysis and are not substituted.
