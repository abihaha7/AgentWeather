# 2024 PM2.5 Cross-Station Coverage Investigation

## Method

- Stations: CLL2 Bloomsbury, CA1 Camden Kerbside, MY1 Marylebone Road.
- Exact UTC hour-start timestamp matching.
- AURN hour-ending timestamps converted by subtracting one hour.
- Only ratified (R), numeric, non-negative observations count as valid.
- No imputation or timestamp shifting.
- CA1 and MY1 are coverage diagnostics only; they do not replace CLL2.

## Overall coverage

- CLL2: 8255/8784 (93.98%).
- CA1: 8416/8784 (95.81%).
- MY1: 8292/8784 (94.40%).

## CLL2 missing-hour coverage

- CLL2 unusable hours: 529
- Covered by CA1: 525
- Covered by MY1: 465
- Covered by both: 461
- Covered by either: 529
- Covered by neither: 0

## Monthly coverage

```
 month month_name  expected_hours  cll2_valid  ca1_valid  my1_valid  cll2_missing  cll2_gaps_ca1_covers  cll2_gaps_my1_covers  cll2_gaps_either_covers  cll2_gaps_neither_covers
     1    January             744         706        618        609            38                    38                    38                       38                         0
     2   February             696         692        694        692             4                     4                     4                        4                         0
     3      March             744         743        735        734             1                     1                     1                        1                         0
     4      April             720         720        688        711             0                     0                     0                        0                         0
     5        May             744         744        740        646             0                     0                     0                        0                         0
     6       June             720         719        713        690             1                     1                     0                        1                         0
     7       July             744         744        598        737             0                     0                     0                        0                         0
     8     August             744         742        738        665             2                     2                     2                        2                         0
     9  September             720         720        714        683             0                     0                     0                        0                         0
    10    October             744         744        742        737             0                     0                     0                        0                         0
    11   November             720         276        715        657           444                   440                   383                      444                         0
    12   December             744         705        721        731            39                    39                    37                       39                         0
```

## Interpretation

- Coverage at another station does not establish the concentration at Bloomsbury.
- Station records are not interchangeable.
- Cross-station coverage identifies whether an hour was observed elsewhere, not whether CLL2 had an equipment failure.
- Original CLL2 values and validation matches remain unchanged.

## Output files

- station_coverage: `data\processed\pm25_2024_cross_station_coverage_audit.csv`
- cll2_gaps: `data\processed\pm25_2024_bloomsbury_gaps_covered_by_other_stations.csv`
- monthly: `data\processed\pm25_2024_cross_station_monthly_coverage.csv`
- daily: `data\processed\pm25_2024_cross_station_daily_coverage.csv`