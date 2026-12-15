# 2024 NO2 Cross-Station Coverage Investigation

## Purpose

Investigate the 564 hours where the Bloomsbury AURN station (CLL2)
has no ratified NO2 observation in 2024, by checking two additional
AURN stations: Camden Kerbside (CA1) and Marylebone Road (MY1).

## Data sources

- CLL2: `data/raw/uk_air_historical/CLL2_2024_hourly_site.csv`
- CA1: `data/raw/uk_air_historical/CA1_2024.csv`
- MY1: `data/raw/uk_air_historical/MY1_2024.csv`

All three files contain 8,784 hourly rows for 2024.

## Processing and matching

- Parsed AURN dates and hour-ending times.
- Converted hour-ending timestamps to UTC hour-start timestamps.
- Treated `24:00` as midnight on the following date before subtracting
  one hour.
- Retained only ratified (`R`), numeric, nonnegative NO2 observations.
- Compared stations using exact UTC timestamps.
- No imputation or replacement of Bloomsbury observations was performed.

## Annual station coverage

| Station | Ratified NO2 observations |
|---|---:|
| CLL2 Bloomsbury | 8,220 / 8,784 |
| CA1 Camden Kerbside | 8,583 / 8,784 |
| MY1 Marylebone Road | 8,354 / 8,784 |

No duplicate timestamps were found in the prepared station series.

## Coverage of Bloomsbury's 564 missing hours

| Coverage result | Hours |
|---|---:|
| CA1 has a ratified observation | 562 |
| MY1 has a ratified observation | 559 |
| Both CA1 and MY1 have observations | 557 |
| At least one of CA1 or MY1 has an observation | 564 |
| Neither additional station has an observation | 0 |

Of the 564 missing Bloomsbury hours:
- 557 are covered by both additional stations.
- 5 are covered by CA1 only.
- 2 are covered by MY1 only.

## Monthly coverage of Bloomsbury gaps

| Month | CLL2 missing | CA1 covers | MY1 covers | Either covers |
|---|---:|---:|---:|---:|
| January | 2 | 2 | 2 | 2 |
| February | 33 | 33 | 32 | 33 |
| March | 3 | 3 | 3 | 3 |
| April | 1 | 1 | 1 | 1 |
| May | 2 | 2 | 2 | 2 |
| June | 1 | 1 | 1 | 1 |
| July | 1 | 1 | 1 | 1 |
| August | 31 | 30 | 31 | 31 |
| September | 2 | 2 | 2 | 2 |
| October | 3 | 3 | 3 | 3 |
| November | 445 | 444 | 441 | 445 |
| December | 40 | 40 | 40 | 40 |
| **Total** | **564** | **562** | **559** | **564** |

## November 13 to December 2 investigation

This 20-day interval contains 480 hours.

- CLL2 has 9 ratified observations.
- CA1 has 479 ratified observations.
- MY1 has 476 ratified observations.
- At least one additional station covers all 471 hours missing at CLL2
  during this interval.

From November 13 through December 1, CLL2 has zero ratified observations
on each day, while CA1 has 24 ratified observations per day.
MY1 has 22–24 ratified observations per day.

## Interpretation

The cross-station comparison indicates that the 564 missing CLL2
observations are station-specific coverage gaps rather than hours when
all three stations lack ratified NO2 data.

This investigation does not establish that measurements from CA1 or MY1
are interchangeable with Bloomsbury measurements. The stations represent
different monitoring locations and must remain separate.

## Effect on the existing CAMS–AURN analysis

- Retain CLL2 as the reference AURN station for the existing validation.
- Do not fill CLL2 gaps using CA1 or MY1.
- Do not alter CAMS timestamps or the existing matched observations.
- Retain the existing 2024 annual analysis based on 8,220 exact
  CAMS–CLL2 timestamp matches.
- Treat this cross-station investigation as a separate coverage
  diagnostic, not a replacement validation.

## Audit outputs

- `data/processed/no2_2024_cross_station_coverage_audit.csv`
- `data/processed/no2_2024_bloomsbury_gaps_covered_by_other_stations.csv`

## Conclusion

All 564 hours missing from Bloomsbury's ratified 2024 NO2 series have
a ratified observation at at least one of the two additional stations.
The evidence supports documenting the CLL2 gaps as station-specific
coverage limitations. The original Bloomsbury validation remains
unchanged.
