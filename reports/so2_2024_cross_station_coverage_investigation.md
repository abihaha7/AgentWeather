# SO2 2024 Cross-Station Coverage Investigation

## Scope
Coverage-only comparison of CLL2 (Bloomsbury) and MY1 (Marylebone Road).
CA1 excluded because its 2024 source file has no SO2 measurement.

## Method
- 2024 calendar: 8,784 hourly timestamps.
- AURN 24:00 advanced to midnight on the following date.
- AURN hour-ending converted to UTC hour-start by subtracting one hour.
- Only status R, numeric, nonnegative observations counted as valid.
- Exact timestamp matching; no imputation or station substitution.
- This is a coverage audit, not concentration-equivalence analysis.

## Annual results

| Measure | Hours |
|---|---:|
| Calendar hours | 8784 |
| CLL2 valid | 7382 |
| MY1 valid | 8641 |
| Both valid | 7253 |
| Either valid | 8770 |
| CLL2 gaps | 1402 |
| CLL2 gaps covered by MY1 | 1388 |
| Neither valid | 14 |

## Monthly results

|   month |   total_hours |   CLL2_valid |   MY1_valid |   both_valid |   either_valid |   CLL2_gaps_covered_by_MY1 |   neither_valid |
|--------:|--------------:|-------------:|------------:|-------------:|---------------:|---------------------------:|----------------:|
|       1 |           744 |          740 |         732 |          728 |            744 |                          4 |               0 |
|       2 |           696 |          660 |         684 |          650 |            694 |                         34 |               2 |
|       3 |           744 |          738 |         734 |          728 |            744 |                          6 |               0 |
|       4 |           720 |          719 |         717 |          716 |            720 |                          1 |               0 |
|       5 |           744 |          742 |         716 |          714 |            744 |                          2 |               0 |
|       6 |           720 |          718 |         713 |          711 |            720 |                          2 |               0 |
|       7 |           744 |          658 |         736 |          651 |            743 |                         85 |               1 |
|       8 |           744 |          710 |         735 |          702 |            743 |                         33 |               1 |
|       9 |           720 |          686 |         685 |          652 |            719 |                         33 |               1 |
|      10 |           744 |          737 |         737 |          730 |            744 |                          7 |               0 |
|      11 |           720 |          274 |         711 |          271 |            714 |                        440 |               6 |
|      12 |           744 |            0 |         741 |            0 |            741 |                        741 |               3 |

## Interpretation

MY1 coverage during CLL2 gaps indicates whether another station has
valid SO2 records during those hours. It does not establish equipment
failure at CLL2. The stations are not interchangeable. MY1 values
must not be substituted for CLL2 measurements.

No concentration-equivalence analysis is performed.

## Output files
- data/processed/so2_2024_cross_station_coverage_audit.csv
- data/processed/so2_2024_cross_station_monthly_coverage.csv
- data/processed/so2_2024_bloomsbury_gaps_covered_by_my1.csv
