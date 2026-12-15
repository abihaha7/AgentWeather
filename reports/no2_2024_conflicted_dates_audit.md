# NO2 2024 Conflicted-Date and Timestamp Audit

## Method
- CAMS timestamps were retained unchanged.
- AURN hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- AURN observations were restricted to ratified (R), numeric, nonnegative records.
- Exact UTC timestamps define the official match.
- Adjacent-hour checks are diagnostic only; they do not alter the official alignment.
- No imputation or bias correction was applied.

## Annual audit totals
- CAMS timestamps: 8784
- Ratified AURN timestamps: 8220
- Exact matches: 8220
- CAMS timestamps without exact AURN match: 564
- AURN timestamps without exact CAMS match: 0
- CAMS timestamps with missing concentration values: 0
- Exact-match coverage of CAMS: 93.58%

## Monthly audit

    month  CAMS_hours  ratified_AURN_hours  exact_matches  CAMS_without_exact_AURN  AURN_without_exact_CAMS  CAMS_missing_values  exact_match_coverage_pct
  January         744                  742            742                        2                        0                    0                 99.731183
 February         696                  663            663                       33                        0                    0                 95.258621
    March         744                  741            741                        3                        0                    0                 99.596774
    April         720                  719            719                        1                        0                    0                 99.861111
      May         744                  742            742                        2                        0                    0                 99.731183
     June         720                  719            719                        1                        0                    0                 99.861111
     July         744                  743            743                        1                        0                    0                 99.865591
   August         744                  713            713                       31                        0                    0                 95.833333
September         720                  718            718                        2                        0                    0                 99.722222
  October         744                  741            741                        3                        0                    0                 99.596774
 November         720                  275            275                      445                        0                    0                 38.194444
 December         744                  704            704                       40                        0                    0                 94.623656

## Dates with incomplete exact coverage

      date     month  CAMS_hours  ratified_AURN_hours  exact_matches  CAMS_without_exact_AURN  AURN_without_exact_CAMS  CAMS_missing_values
2024-01-10   January          24                   22             22                        2                        0                    0
2024-02-07  February          24                   22             22                        2                        0                    0
2024-02-14  February          24                   20             20                        4                        0                    0
2024-02-28  February          24                   10             10                       14                        0                    0
2024-02-29  February          24                   11             11                       13                        0                    0
2024-03-06     March          24                   21             21                        3                        0                    0
2024-04-17     April          24                   23             23                        1                        0                    0
2024-05-15       May          24                   22             22                        2                        0                    0
2024-06-11      June          24                   23             23                        1                        0                    0
2024-07-11      July          24                   23             23                        1                        0                    0
2024-08-08    August          24                   22             22                        2                        0                    0
2024-08-13    August          24                   22             22                        2                        0                    0
2024-08-28    August          24                   11             11                       13                        0                    0
2024-08-29    August          24                   10             10                       14                        0                    0
2024-09-04 September          24                   22             22                        2                        0                    0
2024-10-02   October          24                   22             22                        2                        0                    0
2024-10-30   October          24                   23             23                        1                        0                    0
2024-11-12  November          24                   11             11                       13                        0                    0
2024-11-13  November          24                    0              0                       24                        0                    0
2024-11-14  November          24                    0              0                       24                        0                    0
2024-11-15  November          24                    0              0                       24                        0                    0
2024-11-16  November          24                    0              0                       24                        0                    0
2024-11-17  November          24                    0              0                       24                        0                    0
2024-11-18  November          24                    0              0                       24                        0                    0
2024-11-19  November          24                    0              0                       24                        0                    0
2024-11-20  November          24                    0              0                       24                        0                    0
2024-11-21  November          24                    0              0                       24                        0                    0
2024-11-22  November          24                    0              0                       24                        0                    0
2024-11-23  November          24                    0              0                       24                        0                    0
2024-11-24  November          24                    0              0                       24                        0                    0
2024-11-25  November          24                    0              0                       24                        0                    0
2024-11-26  November          24                    0              0                       24                        0                    0
2024-11-27  November          24                    0              0                       24                        0                    0
2024-11-28  November          24                    0              0                       24                        0                    0
2024-11-29  November          24                    0              0                       24                        0                    0
2024-11-30  November          24                    0              0                       24                        0                    0
2024-12-01  December          24                    0              0                       24                        0                    0
2024-12-02  December          24                    9              9                       15                        0                    0
2024-12-23  December          24                   23             23                        1                        0                    0

## Conflict interpretation
- A CAMS-only timestamp means the CAMS hour exists but there is no ratified AURN observation at that exact UTC hour.
- An AURN-only timestamp means a ratified AURN hour exists without a CAMS timestamp.
- An adjacent-hour candidate indicates a nearby timestamp exists; it does not prove a timestamp error.
- A missing CAMS concentration is recorded separately from a missing timestamp.
- This audit does not infer why an AURN observation is absent (for example, invalid status, missing value, or no source record).

## Detailed outputs
- Conflict timestamps: `data/processed/no2_2024_conflicted_timestamps.csv`
- Daily coverage: `data/processed/no2_2024_conflicted_dates_daily.csv`
- Monthly coverage: `data/processed/no2_2024_conflicted_dates_monthly.csv`