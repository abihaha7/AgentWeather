# October 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-10-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 744 | 744 | 744 | 744 | 744 | 744 | 727 | 727 | 727 | 97.7151 | 17 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 721 | 0.7564 | 11.6213 | 15.0924 | -5.6866 |
| 0 | 721 | 0.7933 | 10.7806 | 14.0706 | -5.624 |
| 1 | 721 | 0.7815 | 11.1754 | 14.3813 | -5.5799 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-10-11T12:00:00+00:00 | 6804 | 11-10-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-10-11T13:00:00+00:00 | 6805 | 11-10-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-10-30T11:00:00+00:00 | 7259 | 30-10-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T10:00:00+00:00 | 7282 | 31-10-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T11:00:00+00:00 | 7283 | 31-10-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T12:00:00+00:00 | 7284 | 31-10-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T13:00:00+00:00 | 7285 | 31-10-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T14:00:00+00:00 | 7286 | 31-10-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T15:00:00+00:00 | 7287 | 31-10-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T16:00:00+00:00 | 7288 | 31-10-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T17:00:00+00:00 | 7289 | 31-10-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T18:00:00+00:00 | 7290 | 31-10-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T19:00:00+00:00 | 7291 | 31-10-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T20:00:00+00:00 | 7292 | 31-10-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T21:00:00+00:00 | 7293 | 31-10-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T22:00:00+00:00 | 7294 | 31-10-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-10-31T23:00:00+00:00 | 7295 | 31-10-2023 | 24:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 46 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-10-01 | -1 | 23 | 0.6937 | 11.3482 | 14.2723 | -9.2293 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-01 | 0 | 23 | 0.8192 | 9.7858 | 12.7189 | -8.6696 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-01 | 1 | 23 | 0.7622 | 10.3174 | 13.1204 | -8.4498 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-02 | -1 | 24 | -0.0478 | 16.9906 | 19.4626 | -7.398 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-02 | 0 | 24 | 0.2354 | 14.4676 | 16.845 | -7.107 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-02 | 1 | 24 | 0.4716 | 11.9294 | 14.3796 | -6.9185 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-03 | -1 | 24 | 0.6009 | 7.427 | 9.4394 | 6.3084 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-03 | 0 | 24 | 0.6277 | 7.2227 | 9.0956 | 6.1005 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-03 | 1 | 24 | 0.5329 | 8.037 | 9.8633 | 6.3721 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-04 | -1 | 24 | 0.8529 | 7.7841 | 9.1235 | -6.3082 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-04 | 0 | 24 | 0.883 | 7.3547 | 9.0194 | -6.7843 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-04 | 1 | 24 | 0.7731 | 8.9455 | 10.9373 | -7.383 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-05 | -1 | 24 | 0.7269 | 9.7403 | 11.8012 | -8.3743 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-05 | 0 | 24 | 0.851 | 9.3314 | 10.6252 | -8.6404 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-05 | 1 | 24 | 0.8455 | 9.7774 | 10.8913 | -8.8844 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-06 | -1 | 24 | 0.4664 | 8.3406 | 12.1815 | -6.3499 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-06 | 0 | 24 | 0.5931 | 7.3002 | 11.2439 | -6.2418 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-06 | 1 | 24 | 0.586 | 7.7666 | 11.2284 | -6.1199 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-07 | -1 | 24 | 0.913 | 13.994 | 15.9402 | -13.994 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-07 | 0 | 24 | 0.9566 | 13.441 | 14.9237 | -13.441 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-07 | 1 | 24 | 0.9287 | 12.8689 | 14.1771 | -12.6344 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-08 | -1 | 24 | 0.7022 | 19.7126 | 22.2966 | -14.9722 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-08 | 0 | 24 | 0.8457 | 16.5702 | 19.3201 | -15.0324 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-08 | 1 | 24 | 0.8882 | 16.2157 | 18.258 | -14.9437 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-09 | -1 | 24 | 0.2833 | 18.8386 | 20.6639 | -11.9366 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-09 | 0 | 24 | 0.4913 | 16.2047 | 18.7454 | -11.5894 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-09 | 1 | 24 | 0.5027 | 14.9824 | 18.617 | -11.5368 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-10 | -1 | 24 | 0.8759 | 17.6844 | 20.0881 | -14.6439 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-10 | 0 | 24 | 0.9209 | 17.8882 | 20.4349 | -15.8995 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-10 | 1 | 24 | 0.8957 | 19.2283 | 22.0396 | -17.2244 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-11 | -1 | 20 | 0.7105 | 9.8952 | 12.2682 | -9.3227 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-11 | 0 | 20 | 0.6877 | 10.0362 | 12.0268 | -7.2696 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-11 | 1 | 20 | 0.4496 | 10.2615 | 12.2893 | -6.0896 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-12 | -1 | 24 | 0.6237 | 10.1461 | 11.7641 | 1.774 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-12 | 0 | 24 | 0.4634 | 12.3373 | 14.5362 | 0.9799 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-12 | 1 | 24 | 0.2482 | 14.6617 | 17.4192 | 0.6473 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-13 | -1 | 24 | 0.6038 | 8.4302 | 12.5185 | 4.8364 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-13 | 0 | 24 | 0.5231 | 9.5164 | 13.5078 | 5.0817 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-13 | 1 | 24 | 0.4188 | 11.1442 | 14.597 | 5.2896 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-14 | -1 | 24 | 0.7696 | 9.4464 | 10.5361 | 6.2419 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-14 | 0 | 24 | 0.9149 | 8.4087 | 9.0956 | 6.9051 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-14 | 1 | 24 | 0.8894 | 8.8429 | 9.8449 | 7.4567 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-15 | -1 | 24 | 0.8278 | 11.6601 | 14.1719 | 1.8221 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-15 | 0 | 24 | 0.9114 | 8.9484 | 11.7755 | 2.6474 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-15 | 1 | 24 | 0.9039 | 8.7273 | 11.4689 | 3.7422 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-16 | -1 | 24 | 0.7495 | 9.6963 | 11.9389 | -2.2965 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-16 | 0 | 24 | 0.8705 | 7.7993 | 9.1692 | -3.0511 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-16 | 1 | 24 | 0.9064 | 7.0155 | 8.7246 | -4.3012 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-17 | -1 | 24 | 0.8693 | 4.925 | 6.1262 | -2.0779 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-17 | 0 | 24 | 0.7803 | 5.8545 | 7.708 | -2.3898 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-17 | 1 | 24 | 0.4918 | 8.3988 | 11.4059 | -2.3454 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-18 | -1 | 24 | 0.4861 | 5.2966 | 6.4491 | 2.0105 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-18 | 0 | 24 | 0.7557 | 4.7972 | 5.8401 | 0.8193 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-18 | 1 | 24 | 0.7859 | 5.5736 | 7.4073 | -0.4474 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-19 | -1 | 24 | 0.9375 | 5.9362 | 7.428 | -4.0777 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-19 | 0 | 24 | 0.9553 | 4.3121 | 5.621 | -2.4562 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-19 | 1 | 24 | 0.9329 | 4.9575 | 5.8622 | -0.9816 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-20 | -1 | 24 | -0.0867 | 16.508 | 20.4989 | -13.8818 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-20 | 0 | 24 | 0.2636 | 15.924 | 19.0084 | -14.5637 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-20 | 1 | 24 | 0.5713 | 15.7782 | 17.7536 | -15.0377 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-21 | -1 | 24 | 0.816 | 7.4749 | 9.3142 | -3.8589 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-21 | 0 | 24 | 0.8218 | 6.8424 | 9.1912 | -3.071 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-21 | 1 | 24 | 0.7712 | 7.3405 | 10.1264 | -2.3448 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-22 | -1 | 24 | 0.7078 | 14.4052 | 17.6946 | -10.0403 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-22 | 0 | 24 | 0.8389 | 12.0308 | 14.795 | -10.1089 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-22 | 1 | 24 | 0.8277 | 12.1237 | 15.395 | -10.6467 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-23 | -1 | 24 | 0.5614 | 11.3186 | 14.7991 | -6.0223 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-23 | 0 | 24 | 0.6604 | 10.3709 | 13.536 | -6.3528 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-23 | 1 | 24 | 0.7908 | 9.7703 | 11.8435 | -6.7436 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-24 | -1 | 24 | 0.8241 | 25.928 | 28.8396 | -25.928 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-24 | 0 | 24 | 0.905 | 25.77 | 27.4018 | -25.77 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-24 | 1 | 24 | 0.8339 | 24.0487 | 27.2656 | -24.0487 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-25 | -1 | 24 | 0.6746 | 9.9073 | 11.6935 | -1.4357 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-25 | 0 | 24 | 0.8413 | 6.6584 | 8.3739 | -0.7393 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-25 | 1 | 24 | 0.8305 | 7.3661 | 8.6261 | -0.6561 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-26 | -1 | 24 | 0.7436 | 17.3244 | 22.3271 | -16.9668 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-26 | 0 | 24 | 0.7849 | 17.9004 | 22.0489 | -17.8004 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-26 | 1 | 24 | 0.7669 | 18.4073 | 22.6019 | -18.2744 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-27 | -1 | 24 | 0.7607 | 9.5129 | 11.5477 | -3.6692 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-27 | 0 | 24 | 0.7777 | 8.7722 | 11.3594 | -4.1328 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-27 | 1 | 24 | 0.6668 | 12.1681 | 13.8923 | -5.3662 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-28 | -1 | 24 | 0.6667 | 9.9913 | 11.927 | 8.6136 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-28 | 0 | 24 | 0.7108 | 9.6956 | 11.0788 | 7.6095 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-28 | 1 | 24 | 0.6792 | 9.7787 | 11.218 | 6.3678 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-29 | -1 | 24 | 0.1701 | 4.2903 | 5.5212 | 1.0908 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-29 | 0 | 24 | 0.0933 | 4.0832 | 5.7596 | 0.9681 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-29 | 1 | 24 | 0.2172 | 4.2333 | 5.3045 | 1.5169 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-30 | -1 | 21 | 0.78 | 13.4231 | 17.9478 | -8.3466 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-30 | 0 | 21 | 0.7902 | 12.7831 | 16.8345 | -6.1584 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-30 | 1 | 21 | 0.7504 | 13.5044 | 17.0538 | -4.1421 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-31 | -1 | 9 | -0.5931 | 14.7946 | 18.1835 | -14.3554 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-31 | 0 | 9 | -0.3139 | 13.7013 | 16.9498 | -13.7013 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-31 | 1 | 9 | -0.2844 | 14.3628 | 18.0247 | -14.3628 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_october2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_october2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_october2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_october2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_october2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_october2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_october2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_october2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_october2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_october2023_conflict_register.csv)
