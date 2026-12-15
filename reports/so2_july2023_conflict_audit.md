# July 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-7-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 744 | 744 | 744 | 744 | 744 | 744 | 728 | 728 | 728 | 97.8495 | 16 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 714 | 0.3302 | 0.3849 | 0.5052 | 0.1132 |
| 0 | 714 | 0.3958 | 0.372 | 0.4809 | 0.1098 |
| 1 | 714 | 0.4235 | 0.372 | 0.4706 | 0.109 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-07-02T12:00:00+00:00 | 4380 | 02-07-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-07-02T13:00:00+00:00 | 4381 | 02-07-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-07-02T14:00:00+00:00 | 4382 | 02-07-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-07-02T15:00:00+00:00 | 4383 | 02-07-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-07-05T23:00:00+00:00 | 4463 | 05-07-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-07-06T00:00:00+00:00 | 4464 | 06-07-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-07-18T07:00:00+00:00 | 4759 | 18-07-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-07-18T08:00:00+00:00 | 4760 | 18-07-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-07-18T09:00:00+00:00 | 4761 | 18-07-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-07-18T10:00:00+00:00 | 4762 | 18-07-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-07-21T01:00:00+00:00 | 4825 | 21-07-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-07-24T09:00:00+00:00 | 4905 | 24-07-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-07-24T10:00:00+00:00 | 4906 | 24-07-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-07-24T11:00:00+00:00 | 4907 | 24-07-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-07-26T16:00:00+00:00 | 4960 | 26-07-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-07-26T17:00:00+00:00 | 4961 | 26-07-2023 | 18:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 66 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-07-01 | -1 | 23 | -0.0112 | 0.2964 | 0.3908 | -0.0074 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-01 | 0 | 23 | 0.2033 | 0.2594 | 0.3564 | -0.0122 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-01 | 1 | 23 | 0.4266 | 0.2588 | 0.3204 | -0.0045 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-02 | -1 | 18 | 0.0894 | 0.3443 | 0.4459 | 0.2898 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-02 | 0 | 18 | 0.0215 | 0.3447 | 0.4194 | 0.2309 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-02 | 1 | 18 | -0.1029 | 0.4188 | 0.4648 | 0.248 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-03 | -1 | 24 | 0.4728 | 0.3118 | 0.387 | -0.0998 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-03 | 0 | 24 | 0.5625 | 0.2979 | 0.3665 | -0.0694 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-03 | 1 | 24 | 0.5898 | 0.2828 | 0.3584 | -0.0694 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-04 | -1 | 24 | 0.4608 | 0.3392 | 0.4072 | 0.3265 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-04 | 0 | 24 | 0.7375 | 0.3134 | 0.3624 | 0.3127 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-04 | 1 | 24 | 0.6775 | 0.31 | 0.3391 | 0.2648 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-05 | -1 | 22 | 0.3028 | 0.3186 | 0.3865 | 0.1778 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-05 | 0 | 22 | 0.4163 | 0.2906 | 0.3591 | 0.1748 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-05 | 1 | 22 | 0.4573 | 0.2917 | 0.3597 | 0.2069 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-06 | -1 | 22 | 0.1681 | 0.2786 | 0.3577 | 0.2303 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-06 | 0 | 22 | 0.3015 | 0.2478 | 0.3172 | 0.2083 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-06 | 1 | 22 | 0.4087 | 0.2259 | 0.2949 | 0.1982 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-07 | -1 | 24 | 0.3056 | 0.8334 | 1.1016 | 0.3094 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-07 | 0 | 24 | 0.5135 | 0.6871 | 0.9209 | 0.246 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-07 | 1 | 24 | 0.5918 | 0.6831 | 0.8259 | 0.1835 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-08 | -1 | 24 | 0.7738 | 0.3813 | 0.443 | -0.0563 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-08 | 0 | 24 | 0.7299 | 0.381 | 0.4635 | 0.0182 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-08 | 1 | 24 | 0.702 | 0.3929 | 0.4859 | 0.0954 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-09 | -1 | 24 | -0.2833 | 0.4684 | 0.5727 | 0.4647 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-09 | 0 | 24 | -0.2795 | 0.4662 | 0.5705 | 0.462 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-09 | 1 | 24 | -0.1565 | 0.4515 | 0.5538 | 0.451 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-10 | -1 | 24 | -0.4717 | 0.513 | 0.6168 | -0.0205 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-10 | 0 | 24 | -0.1739 | 0.493 | 0.554 | -0.0535 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-10 | 1 | 24 | 0.1007 | 0.456 | 0.4976 | -0.0425 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-11 | -1 | 24 | 0.5009 | 0.1967 | 0.2784 | 0.1457 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-11 | 0 | 24 | 0.6243 | 0.1864 | 0.2489 | 0.165 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-11 | 1 | 24 | 0.7106 | 0.1689 | 0.2201 | 0.1467 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-12 | -1 | 24 | -0.1838 | 0.3039 | 0.4199 | 0.2842 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-12 | 0 | 24 | -0.0513 | 0.3248 | 0.4244 | 0.3117 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-12 | 1 | 24 | 0.2167 | 0.3162 | 0.3998 | 0.3081 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-13 | -1 | 24 | -0.0415 | 0.2491 | 0.356 | 0.1961 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-13 | 0 | 24 | -0.0264 | 0.2114 | 0.3339 | 0.1823 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-13 | 1 | 24 | -0.3359 | 0.2523 | 0.4072 | 0.2153 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-14 | -1 | 24 | -0.7231 | 0.6973 | 0.775 | -0.0443 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-14 | 0 | 24 | -0.683 | 0.6751 | 0.7587 | -0.0773 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-14 | 1 | 24 | -0.5261 | 0.6334 | 0.7109 | -0.0883 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-15 | -1 | 24 | -0.1382 | 0.309 | 0.3619 | -0.2622 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-15 | 0 | 24 | -0.688 | 0.3042 | 0.3547 | -0.221 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-15 | 1 | 24 | -0.4802 | 0.3219 | 0.3707 | -0.2576 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-16 | -1 | 24 | -0.7311 | 0.5184 | 0.5496 | -0.3484 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-16 | 0 | 24 | -0.916 | 0.541 | 0.5688 | -0.3457 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-16 | 1 | 24 | -0.921 | 0.5324 | 0.5591 | -0.309 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-17 | -1 | 24 | 0.0542 | 0.2507 | 0.3175 | 0.1842 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-17 | 0 | 24 | 0.0474 | 0.2262 | 0.3082 | 0.176 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-17 | 1 | 24 | -0.1205 | 0.2129 | 0.3245 | 0.176 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-18 | -1 | 18 | 0.0652 | 0.7033 | 0.7858 | 0.7033 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-18 | 0 | 18 | 0.0244 | 0.7216 | 0.8038 | 0.7216 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-18 | 1 | 18 | 0.0242 | 0.7192 | 0.7992 | 0.7192 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-19 | -1 | 24 | -0.1987 | 0.3696 | 0.478 | 0.3424 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-19 | 0 | 24 | -0.3631 | 0.3737 | 0.492 | 0.3452 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-19 | 1 | 24 | -0.4308 | 0.3737 | 0.4937 | 0.3415 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-20 | -1 | 24 | -0.2723 | 0.4437 | 0.5719 | 0.3454 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-20 | 0 | 24 | -0.0446 | 0.4363 | 0.5174 | 0.3234 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-20 | 1 | 24 | -0.0973 | 0.455 | 0.542 | 0.3344 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-21 | -1 | 21 | 0.3846 | 0.5043 | 0.5903 | 0.423 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-21 | 0 | 21 | 0.6228 | 0.4531 | 0.5399 | 0.4324 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-21 | 1 | 21 | 0.6339 | 0.4557 | 0.5342 | 0.4293 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-22 | -1 | 24 | -0.6599 | 0.4975 | 0.5751 | -0.2003 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-22 | 0 | 24 | -0.6474 | 0.5194 | 0.6187 | -0.2498 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-22 | 1 | 24 | -0.5183 | 0.4946 | 0.6028 | -0.2424 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-23 | -1 | 24 | 0.4103 | 0.2509 | 0.3725 | -0.2284 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-23 | 0 | 24 | 0.7996 | 0.2092 | 0.2605 | -0.1981 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-23 | 1 | 24 | 0.75 | 0.2393 | 0.292 | -0.2275 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-24 | -1 | 19 | -0.0029 | 0.2364 | 0.2738 | 0.0536 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-24 | 0 | 19 | 0.112 | 0.2359 | 0.2717 | 0.0223 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-24 | 1 | 19 | 0.0353 | 0.2379 | 0.2998 | 0.0559 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-25 | -1 | 24 | 0.2969 | 0.3656 | 0.4562 | -0.0212 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-25 | 0 | 24 | 0.2375 | 0.4023 | 0.4896 | 0.02 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-25 | 1 | 24 | 0.1996 | 0.4305 | 0.4999 | 0.02 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-26 | -1 | 20 | -0.425 | 0.5949 | 0.7067 | 0.3466 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-26 | 0 | 20 | -0.3059 | 0.5963 | 0.6771 | 0.2706 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-26 | 1 | 20 | -0.1144 | 0.5513 | 0.6239 | 0.2618 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-27 | -1 | 24 | -0.5275 | 0.3188 | 0.4113 | -0.0232 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-27 | 0 | 24 | -0.636 | 0.3149 | 0.3933 | 0.0236 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-27 | 1 | 24 | -0.7706 | 0.3357 | 0.4116 | 0.0273 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-28 | -1 | 24 | -0.0109 | 0.4657 | 0.5189 | 0.4657 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-28 | 0 | 24 | -0.0531 | 0.4574 | 0.5137 | 0.4574 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-28 | 1 | 24 | 0.0601 | 0.4538 | 0.5054 | 0.4538 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-29 | -1 | 24 | -0.0347 | 0.1963 | 0.221 | 0.082 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-29 | 0 | 24 | -0.1431 | 0.2066 | 0.2362 | 0.0903 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-29 | 1 | 24 | -0.0543 | 0.2185 | 0.248 | 0.0719 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-30 | -1 | 24 | -0.3962 | 0.2368 | 0.2782 | -0.172 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-30 | 0 | 24 | 0.075 | 0.2155 | 0.2579 | -0.1748 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-30 | 1 | 24 | 0.1677 | 0.1987 | 0.2393 | -0.1344 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-31 | -1 | 23 | 0.7849 | 0.1998 | 0.2377 | -0.1215 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-31 | 0 | 23 | 0.8514 | 0.2115 | 0.2521 | -0.1589 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-31 | 1 | 23 | 0.8726 | 0.2403 | 0.28 | -0.2163 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_july2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_july2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_july2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_july2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_july2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_july2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_july2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_july2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_july2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_july2023_conflict_register.csv)
