# September 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-9-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 720 | 720 | 720 | 720 | 720 | 720 | 714 | 714 | 714 | 99.1667 | 6 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 706 | 0.1259 | 1.3137 | 4.721 | 0.5791 |
| 0 | 706 | 0.1407 | 1.3061 | 4.7056 | 0.5791 |
| 1 | 706 | 0.16 | 1.3004 | 4.6857 | 0.5802 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-09-05T11:00:00+00:00 | 5939 | 05-09-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-09-21T14:00:00+00:00 | 6326 | 21-09-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-09-21T15:00:00+00:00 | 6327 | 21-09-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-09-29T15:00:00+00:00 | 6519 | 29-09-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-09-29T16:00:00+00:00 | 6520 | 29-09-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-09-29T17:00:00+00:00 | 6521 | 29-09-2023 | 18:00 | (blank) |  | (blank) | (blank) |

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
| 2023-09-01 | -1 | 23 | -0.1747 | 1.7213 | 1.9543 | 1.7213 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-01 | 0 | 23 | -0.1712 | 1.729 | 1.962 | 1.729 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-01 | 1 | 23 | -0.1904 | 1.7213 | 1.9564 | 1.7213 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-02 | -1 | 24 | -0.2871 | 0.5597 | 0.7454 | 0.5597 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-02 | 0 | 24 | -0.229 | 0.5762 | 0.7546 | 0.5708 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-02 | 1 | 24 | -0.199 | 0.5776 | 0.7538 | 0.5745 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-03 | -1 | 24 | 0.4925 | 0.9278 | 1.037 | 0.9278 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-03 | 0 | 24 | 0.349 | 0.9055 | 1.0321 | 0.9055 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-03 | 1 | 24 | 0.1911 | 0.8944 | 1.036 | 0.8944 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-04 | -1 | 24 | 0.5662 | 1.0164 | 1.2988 | 0.9196 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-04 | 0 | 24 | 0.7608 | 0.9458 | 1.1184 | 0.8889 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-04 | 1 | 24 | 0.7558 | 0.9848 | 1.1449 | 0.9075 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-05 | -1 | 21 | 0.1558 | 1.3634 | 1.6026 | 1.3634 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-05 | 0 | 21 | 0.2059 | 1.3379 | 1.5746 | 1.3379 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-05 | 1 | 21 | 0.1712 | 1.2869 | 1.5262 | 1.2869 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-06 | -1 | 24 | -0.3816 | 10.939 | 24.6449 | -8.3463 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-06 | 0 | 24 | -0.2338 | 10.9608 | 24.5697 | -8.3631 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-06 | 1 | 24 | -0.0202 | 10.9366 | 24.4595 | -8.3928 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-07 | -1 | 24 | -0.5176 | 1.5302 | 1.9923 | 1.5025 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-07 | 0 | 24 | -0.6453 | 1.59 | 2.071 | 1.575 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-07 | 1 | 24 | -0.5464 | 1.6135 | 2.0567 | 1.5936 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-08 | -1 | 24 | -0.0784 | 2.6632 | 2.8412 | 2.6632 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-08 | 0 | 24 | 0.1714 | 2.666 | 2.814 | 2.666 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-08 | 1 | 24 | 0.0983 | 2.6846 | 2.8383 | 2.6846 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-09 | -1 | 24 | 0.3136 | 2.335 | 2.6043 | 2.335 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-09 | 0 | 24 | 0.2306 | 2.3182 | 2.6048 | 2.3182 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-09 | 1 | 24 | 0.173 | 2.3071 | 2.6065 | 2.3071 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-10 | -1 | 24 | 0.7773 | 1.6212 | 1.7148 | 1.6212 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-10 | 0 | 24 | 0.8118 | 1.6658 | 1.7448 | 1.6658 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-10 | 1 | 24 | 0.8821 | 1.703 | 1.7577 | 1.703 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-11 | -1 | 24 | -0.3288 | 0.628 | 0.7552 | 0.6064 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-11 | 0 | 24 | -0.1877 | 0.608 | 0.7241 | 0.5897 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-11 | 1 | 24 | -0.0265 | 0.5904 | 0.7026 | 0.5785 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-12 | -1 | 24 | 0.1359 | 0.6332 | 0.753 | 0.6332 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-12 | 0 | 24 | 0.1527 | 0.6484 | 0.762 | 0.6444 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-12 | 1 | 24 | 0.1239 | 0.6691 | 0.774 | 0.6555 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-13 | -1 | 24 | -0.0655 | 0.7441 | 1.0211 | 0.7208 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-13 | 0 | 24 | -0.0123 | 0.7288 | 1.0091 | 0.7152 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-13 | 1 | 24 | -0.0356 | 0.7301 | 1.0259 | 0.7301 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-14 | -1 | 24 | 0.1099 | 1.2936 | 1.4302 | 1.2936 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-14 | 0 | 24 | -0.0401 | 1.2852 | 1.436 | 1.2852 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-14 | 1 | 24 | -0.3483 | 1.2926 | 1.4684 | 1.289 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-15 | -1 | 24 | 0.0886 | 1.5385 | 1.7511 | 1.4309 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-15 | 0 | 24 | 0.2864 | 1.4514 | 1.6754 | 1.4086 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-15 | 1 | 24 | 0.3557 | 1.3639 | 1.6124 | 1.3639 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-16 | -1 | 24 | 0.1868 | 0.9276 | 1.0599 | 0.8803 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-16 | 0 | 24 | 0.1011 | 0.9455 | 1.11 | 0.9082 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-16 | 1 | 24 | 0.018 | 0.9678 | 1.1694 | 0.9417 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-17 | -1 | 24 | 0.6937 | 0.6668 | 0.7043 | 0.6655 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-17 | 0 | 24 | 0.6453 | 0.6389 | 0.6869 | 0.632 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-17 | 1 | 24 | 0.7397 | 0.5985 | 0.6475 | 0.5985 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-18 | -1 | 24 | -0.011 | 0.3289 | 0.4037 | -0.0449 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-18 | 0 | 24 | 0.1265 | 0.3166 | 0.3956 | -0.003 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-18 | 1 | 24 | 0.1749 | 0.3161 | 0.3972 | 0.023 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-19 | -1 | 24 | 0.4426 | 0.1579 | 0.1884 | -0.0256 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-19 | 0 | 24 | 0.5301 | 0.141 | 0.1686 | -0.0395 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-19 | 1 | 24 | 0.3599 | 0.1548 | 0.2094 | -0.0246 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-20 | -1 | 24 | 0.4041 | 0.4504 | 0.5432 | -0.3487 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-20 | 0 | 24 | 0.2793 | 0.4717 | 0.5637 | -0.3682 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-20 | 1 | 24 | 0.1995 | 0.462 | 0.5639 | -0.3794 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-21 | -1 | 20 | -0.3866 | 1.2354 | 1.4766 | 1.173 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-21 | 0 | 20 | -0.258 | 1.2214 | 1.4739 | 1.2031 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-21 | 1 | 20 | -0.0282 | 1.202 | 1.4351 | 1.202 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-22 | -1 | 24 | 0.4412 | 1.0345 | 1.1154 | 1.0289 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-22 | 0 | 24 | 0.4265 | 1.0553 | 1.1311 | 1.0428 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-22 | 1 | 24 | 0.3062 | 1.0572 | 1.1485 | 1.0466 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-23 | -1 | 24 | -0.6028 | 0.7949 | 0.9365 | 0.7949 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-23 | 0 | 24 | -0.3524 | 0.7893 | 0.9121 | 0.7893 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-23 | 1 | 24 | -0.0409 | 0.8079 | 0.9035 | 0.8079 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-24 | -1 | 24 | 0.4638 | 0.2725 | 0.3137 | 0.2541 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-24 | 0 | 24 | 0.4565 | 0.2568 | 0.297 | 0.2262 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-24 | 1 | 24 | 0.4944 | 0.2314 | 0.2755 | 0.1964 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-25 | -1 | 24 | -0.3809 | 0.5018 | 0.6251 | 0.3824 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-25 | 0 | 24 | -0.2305 | 0.4934 | 0.6087 | 0.3908 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-25 | 1 | 24 | -0.0192 | 0.4767 | 0.5861 | 0.3983 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-26 | -1 | 24 | -0.1431 | 0.5577 | 0.6673 | 0.5432 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-26 | 0 | 24 | -0.2189 | 0.5731 | 0.691 | 0.5599 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-26 | 1 | 24 | -0.2666 | 0.5914 | 0.7229 | 0.586 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-27 | -1 | 24 | -0.3754 | 0.7353 | 0.8776 | 0.548 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-27 | 0 | 24 | -0.3353 | 0.6672 | 0.8418 | 0.5173 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-27 | 1 | 24 | -0.2732 | 0.5891 | 0.7958 | 0.4912 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-28 | -1 | 24 | -0.2232 | 0.3704 | 0.4355 | 0.2486 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-28 | 0 | 24 | 0.0535 | 0.3321 | 0.4 | 0.2598 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-28 | 1 | 24 | 0.1447 | 0.3155 | 0.3896 | 0.2524 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-29 | -1 | 19 | -0.46 | 0.5386 | 0.6852 | 0.3812 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-29 | 0 | 19 | -0.3982 | 0.5727 | 0.706 | 0.4153 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-29 | 1 | 19 | -0.4442 | 0.6156 | 0.7617 | 0.4917 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-30 | -1 | 23 | -0.4237 | 1.1675 | 1.3232 | 1.1675 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-30 | 0 | 23 | -0.2837 | 1.1383 | 1.2878 | 1.1383 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-30 | 1 | 23 | -0.1487 | 1.1208 | 1.261 | 1.1208 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_september2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_september2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_september2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_september2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_september2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_september2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_september2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_september2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_september2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_september2023_conflict_register.csv)
