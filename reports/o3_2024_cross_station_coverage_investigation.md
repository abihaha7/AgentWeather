# O3 2024 Cross-Station Coverage Investigation

## Scope

Coverage-only comparison of AURN O3 observations at CLL2 (Bloomsbury)
and MY1 (Marylebone Road).

CA1 was excluded because its 2024 source file contains no O3 measurement.

## Method

- Calendar year: 2024 (8,784 hours).
- AURN 24:00 records advanced to midnight on the following date.
- AURN hour-ending timestamps converted to UTC hour-start by subtracting
  exactly one hour.
- Only status R, numeric, nonnegative observations counted as valid.
- Exact timestamp matching only.
- No imputation, timestamp shifting, or station substitution.
- This is a coverage audit, not a concentration-equivalence analysis.

## Annual Coverage

| Measure | Hours |
|---|---:|
| Calendar hours | 8784 |
| CLL2 valid O3 | 8207 |
| MY1 valid O3 | 8603 |
| Both stations valid | 8036 |
| At least one station valid | 8774 |
| CLL2 gaps | 577 |
| CLL2 gaps covered by MY1 | 567 |
| Neither station valid | 10 |

## Monthly Coverage

|   month |   total_hours |   CLL2_valid |   MY1_valid |   both_valid |   either_valid |   CLL2_gaps_covered_by_MY1 |   neither_valid |
|--------:|--------------:|-------------:|------------:|-------------:|---------------:|---------------------------:|----------------:|
|       1 |           744 |          739 |         739 |          734 |            744 |                          5 |               0 |
|       2 |           696 |          662 |         677 |          650 |            689 |                         27 |               7 |
|       3 |           744 |          743 |         669 |          669 |            743 |                          0 |               1 |
|       4 |           720 |          717 |         717 |          714 |            720 |                          3 |               0 |
|       5 |           744 |          743 |         716 |          715 |            744 |                          1 |               0 |
|       6 |           720 |          720 |         719 |          719 |            720 |                          0 |               0 |
|       7 |           744 |          744 |         740 |          740 |            744 |                          0 |               0 |
|       8 |           744 |          716 |         740 |          712 |            744 |                         28 |               0 |
|       9 |           720 |          720 |         690 |          690 |            720 |                          0 |               0 |
|      10 |           744 |          740 |         740 |          736 |            744 |                          4 |               0 |
|      11 |           720 |          260 |         715 |          257 |            718 |                        458 |               2 |
|      12 |           744 |          703 |         741 |          700 |            744 |                         41 |               0 |

## Interpretation

This comparison identifies whether MY1 has a valid O3 observation during
hours when CLL2 does not.

Coverage at another station does not establish that CLL2 experienced
equipment failure. The stations are not interchangeable, and MY1 values
are not used to fill CLL2 gaps or replace the official validation station.

No concentration-equivalence or bias comparison is performed here.

## Output Files

- `data/processed/o3_2024_cross_station_coverage_audit.csv`
- `data/processed/o3_2024_cross_station_monthly_coverage.csv`
- `data/processed/o3_2024_bloomsbury_gaps_covered_by_my1.csv`
