# June 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-6-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 720 | 720 | 720 | 720 | 720 | 720 | 708 | 708 | 708 | 98.3333 | 12 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 694 | 0.4456 | 0.5936 | 0.7576 | 0.3526 |
| 0 | 694 | 0.4432 | 0.5992 | 0.7594 | 0.3541 |
| 1 | 694 | 0.4291 | 0.6056 | 0.7673 | 0.3553 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-06-02T18:00:00+00:00 | 3666 | 02-06-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-06-02T19:00:00+00:00 | 3667 | 02-06-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-06-03T10:00:00+00:00 | 3682 | 03-06-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-06-03T11:00:00+00:00 | 3683 | 03-06-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-06-03T12:00:00+00:00 | 3684 | 03-06-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-06-16T13:00:00+00:00 | 3997 | 16-06-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-06-16T14:00:00+00:00 | 3998 | 16-06-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-06-25T05:00:00+00:00 | 4205 | 25-06-2023 | 06:00 | (blank) |  | (blank) | (blank) |
| 2023-06-28T09:00:00+00:00 | 4281 | 28-06-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-06-30T10:00:00+00:00 | 4330 | 30-06-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-06-30T11:00:00+00:00 | 4331 | 30-06-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-06-30T12:00:00+00:00 | 4332 | 30-06-2023 | 13:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 61 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-06-01 | -1 | 23 | 0.0116 | 0.3483 | 0.3958 | 0.2464 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-01 | 0 | 23 | 0.0226 | 0.3406 | 0.383 | 0.2377 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-01 | 1 | 23 | 0.0387 | 0.3235 | 0.3702 | 0.2223 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-02 | -1 | 20 | 0.2053 | 0.3174 | 0.3745 | 0.0106 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-02 | 0 | 20 | 0.5093 | 0.2407 | 0.3014 | -0.0592 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-02 | 1 | 20 | 0.4164 | 0.2599 | 0.3297 | -0.0315 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-03 | -1 | 19 | -0.0034 | 0.3015 | 0.3856 | 0.2413 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-03 | 0 | 19 | -0.4048 | 0.333 | 0.4346 | 0.2938 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-03 | 1 | 19 | -0.2038 | 0.2984 | 0.4004 | 0.2647 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-04 | -1 | 24 | -0.5607 | 0.3484 | 0.4227 | -0.0409 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-04 | 0 | 24 | -0.5879 | 0.3676 | 0.4435 | -0.0326 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-04 | 1 | 24 | -0.591 | 0.3835 | 0.4631 | -0.0104 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-05 | -1 | 24 | -0.7045 | 0.3839 | 0.462 | 0.0886 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-05 | 0 | 24 | -0.7893 | 0.3631 | 0.4285 | 0.0637 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-05 | 1 | 24 | -0.6804 | 0.3667 | 0.4444 | 0.0748 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-06 | -1 | 24 | 0.1635 | 0.5985 | 0.6401 | 0.5985 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-06 | 0 | 24 | 0.1726 | 0.6179 | 0.6543 | 0.6179 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-06 | 1 | 24 | 0.2836 | 0.6068 | 0.6373 | 0.6068 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-07 | -1 | 24 | -0.3945 | 0.5194 | 0.5885 | 0.4034 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-07 | 0 | 24 | -0.6449 | 0.5328 | 0.6043 | 0.3978 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-07 | 1 | 24 | -0.7914 | 0.5501 | 0.6285 | 0.4052 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-08 | -1 | 24 | -0.1201 | 0.4476 | 0.5201 | 0.2893 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-08 | 0 | 24 | -0.3196 | 0.4532 | 0.5352 | 0.2782 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-08 | 1 | 24 | -0.4247 | 0.4568 | 0.5365 | 0.2708 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-09 | -1 | 24 | 0.9385 | 0.2479 | 0.2938 | 0.1389 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-09 | 0 | 24 | 0.8894 | 0.2851 | 0.3329 | 0.1167 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-09 | 1 | 24 | 0.7631 | 0.3594 | 0.4321 | 0.0982 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-10 | -1 | 24 | 0.382 | 0.7078 | 0.7654 | 0.0842 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-10 | 0 | 24 | 0.4278 | 0.6192 | 0.7362 | 0.0621 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-10 | 1 | 24 | 0.4256 | 0.565 | 0.7249 | 0.051 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-11 | -1 | 24 | 0.2227 | 1.0893 | 1.2644 | 1.0606 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-11 | 0 | 24 | 0.4605 | 1.1098 | 1.2181 | 1.0773 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-11 | 1 | 24 | 0.6225 | 1.088 | 1.1588 | 1.0551 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-12 | -1 | 24 | 0.2516 | 1.0467 | 1.2232 | 1.029 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-12 | 0 | 24 | 0.2578 | 1.0516 | 1.2241 | 1.0317 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-12 | 1 | 24 | 0.1878 | 1.0521 | 1.2475 | 1.0465 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-13 | -1 | 24 | 0.6509 | 0.4315 | 0.5428 | 0.219 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-13 | 0 | 24 | 0.7123 | 0.465 | 0.5535 | 0.2495 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-13 | 1 | 24 | 0.702 | 0.4726 | 0.5614 | 0.2531 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-14 | -1 | 24 | 0.7651 | 0.5832 | 0.729 | 0.1486 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-14 | 0 | 24 | 0.6557 | 0.6565 | 0.7983 | 0.1596 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-14 | 1 | 24 | 0.544 | 0.7051 | 0.8616 | 0.1744 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-15 | -1 | 24 | 0.4539 | 0.6241 | 0.7283 | 0.5168 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-15 | 0 | 24 | 0.4722 | 0.6148 | 0.6757 | 0.4808 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-15 | 1 | 24 | 0.4285 | 0.6133 | 0.6764 | 0.4734 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-16 | -1 | 20 | 0.1327 | 0.9342 | 1.0763 | 0.6503 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-16 | 0 | 20 | -0.029 | 1.0017 | 1.132 | 0.6038 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-16 | 1 | 20 | -0.2807 | 1.0808 | 1.186 | 0.5584 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-17 | -1 | 24 | 0.7669 | 0.806 | 0.8869 | -0.308 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-17 | 0 | 24 | 0.6334 | 0.8786 | 0.954 | -0.3356 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-17 | 1 | 24 | 0.5107 | 0.9074 | 1.0019 | -0.3689 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-18 | -1 | 24 | 0.0968 | 0.8012 | 0.9608 | 0.5 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-18 | 0 | 24 | 0.0108 | 0.8019 | 0.9702 | 0.6024 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-18 | 1 | 24 | -0.0971 | 0.7949 | 0.9781 | 0.6652 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-19 | -1 | 24 | 0.3554 | 0.4246 | 0.5881 | 0.2749 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-19 | 0 | 24 | 0.448 | 0.4227 | 0.5477 | 0.2361 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-19 | 1 | 24 | 0.2922 | 0.468 | 0.5933 | 0.2398 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-20 | -1 | 24 | 0.3763 | 0.5879 | 0.8318 | 0.507 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-20 | 0 | 24 | 0.3637 | 0.5975 | 0.867 | 0.5541 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-20 | 1 | 24 | 0.5234 | 0.5651 | 0.8009 | 0.543 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-21 | -1 | 24 | -0.3494 | 0.4433 | 0.5649 | 0.1989 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-21 | 0 | 24 | -0.2947 | 0.4152 | 0.5356 | 0.1795 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-21 | 1 | 24 | -0.2355 | 0.4166 | 0.5239 | 0.1943 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-22 | -1 | 24 | -0.5309 | 0.8038 | 0.8895 | 0.7262 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-22 | 0 | 24 | -0.6206 | 0.8093 | 0.9113 | 0.7373 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-22 | 1 | 24 | -0.5851 | 0.8001 | 0.9113 | 0.741 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-23 | -1 | 24 | 0.2204 | 0.983 | 1.2069 | 0.9696 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-23 | 0 | 24 | 0.1943 | 0.9764 | 1.2102 | 0.9696 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-23 | 1 | 24 | 0.1692 | 0.9806 | 1.2223 | 0.9806 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-24 | -1 | 24 | 0.3837 | 0.3834 | 0.4399 | 0.2217 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-24 | 0 | 24 | 0.2434 | 0.4144 | 0.4674 | 0.2024 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-24 | 1 | 24 | -0.0598 | 0.4668 | 0.5381 | 0.2024 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-25 | -1 | 21 | -0.5088 | 0.9652 | 1.1002 | -0.4966 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-25 | 0 | 21 | -0.3742 | 0.9814 | 1.0797 | -0.4861 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-25 | 1 | 21 | -0.3714 | 0.9859 | 1.0785 | -0.4787 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-26 | -1 | 24 | -0.2223 | 0.3564 | 0.4268 | 0.1883 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-26 | 0 | 24 | -0.1623 | 0.3451 | 0.4273 | 0.2188 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-26 | 1 | 24 | -0.3318 | 0.3487 | 0.4734 | 0.2557 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-27 | -1 | 24 | 0.4485 | 0.5606 | 0.6432 | 0.5601 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-27 | 0 | 24 | 0.5755 | 0.5352 | 0.607 | 0.5352 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-27 | 1 | 24 | 0.6019 | 0.5168 | 0.5861 | 0.5168 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-28 | -1 | 21 | 0.054 | 0.3609 | 0.4078 | 0.2031 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-28 | 0 | 21 | 0.0842 | 0.3494 | 0.4044 | 0.2632 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-28 | 1 | 21 | 0.2982 | 0.329 | 0.3843 | 0.298 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-29 | -1 | 24 | -0.0198 | 0.6801 | 0.8771 | 0.6796 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-29 | 0 | 24 | 0.2385 | 0.6934 | 0.8589 | 0.6934 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-29 | 1 | 24 | 0.2163 | 0.7008 | 0.8668 | 0.7008 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-30 | -1 | 18 | -0.8043 | 0.7054 | 0.9154 | 0.5603 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-30 | 0 | 18 | -0.6693 | 0.6824 | 0.8874 | 0.564 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-30 | 1 | 18 | -0.6408 | 0.6839 | 0.8713 | 0.5357 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_june2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_june2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_june2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_june2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_june2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_june2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_june2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_june2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_june2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_june2023_conflict_register.csv)
