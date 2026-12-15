# 2024 PM10 Cross-Station Coverage Investigation

## Method

- Stations: CLL2 Bloomsbury, CA1 Camden Kerbside, MY1 Marylebone Road.
- Pollutant: PM10.
- CLL2 and CA1 value/status columns: 2/3.
- MY1 value/status columns: 5/6.
- Only status `R`, numeric, non-negative measurements are valid.
- AURN hour-ending timestamps converted to UTC hour-start timestamps.
- Exact timestamp matching only.
- No imputation, timestamp shifting, concentration substitution, or cross-station concentration comparison.

## Annual station coverage

| Station | Valid hours | Coverage |
|---|---:|---:|
| CLL2 Bloomsbury | 8255 | 93.98% |
| CA1 Camden Kerbside | 8263 | 94.07% |
| MY1 Marylebone Road | 8066 | 91.83% |

## Coverage of CLL2 missing hours

- CLL2 missing/unusable hours: 529.
- Covered by CA1: 526.
- Covered by MY1: 472.
- Covered by both: 469.
- Covered by either station: 529.
- Covered by neither station: 0.

## Monthly coverage

| Month | CLL2 valid | CA1 valid | MY1 valid | CLL2 gaps | CA1 covers | MY1 covers | Either | Neither |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 706 | 617 | 504 | 38 | 38 | 37 | 38 | 0 |
| 2 | 692 | 694 | 690 | 4 | 4 | 4 | 4 | 0 |
| 3 | 743 | 733 | 738 | 1 | 1 | 1 | 1 | 0 |
| 4 | 720 | 710 | 669 | 0 | 0 | 0 | 0 | 0 |
| 5 | 744 | 741 | 646 | 0 | 0 | 0 | 0 | 0 |
| 6 | 719 | 717 | 690 | 1 | 1 | 1 | 1 | 0 |
| 7 | 744 | 528 | 741 | 0 | 0 | 0 | 0 | 0 |
| 8 | 742 | 738 | 632 | 2 | 2 | 0 | 2 | 0 |
| 9 | 720 | 714 | 621 | 0 | 0 | 0 | 0 | 0 |
| 10 | 744 | 742 | 740 | 0 | 0 | 0 | 0 | 0 |
| 11 | 276 | 716 | 663 | 444 | 441 | 390 | 444 | 0 |
| 12 | 705 | 613 | 732 | 39 | 39 | 39 | 39 | 0 |

## Interpretation

This is a data-availability audit only. Coverage at CA1 or MY1 does not establish that their PM10 concentrations are equivalent to those at CLL2.

Other stations are not used to fill, replace, or validate Bloomsbury concentration values.

If other stations cover CLL2 gaps, this supports a station-specific availability limitation. It does not, by itself, establish the cause of the missing CLL2 observations or prove equipment failure.
