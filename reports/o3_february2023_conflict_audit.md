# February 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-2-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 672 | 672 | 672 | 672 | 672 | 672 | 671 | 671 | 671 | 99.8512 | 1 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 667 | 0.7815 | 11.5743 | 15.3941 | -0.3036 |
| 0 | 667 | 0.7976 | 11.2081 | 14.9084 | -0.3297 |
| 1 | 667 | 0.7827 | 11.6705 | 15.3573 | -0.3355 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-02-21T08:00:00+00:00 | 1232 | 21-02-2023 | 09:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 34 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-02-01 | -1 | 23 | 0.6182 | 8.7694 | 10.1426 | 8.3308 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-01 | 0 | 23 | 0.5394 | 8.4209 | 10.4373 | 8.2882 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-01 | 1 | 23 | 0.2727 | 9.353 | 11.5083 | 8.3229 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-02 | -1 | 24 | 0.6711 | 4.2735 | 5.3481 | 1.1374 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-02 | 0 | 24 | 0.7088 | 3.9297 | 5.0546 | 0.4431 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-02 | 1 | 24 | 0.5181 | 5.7545 | 6.6168 | 0.1465 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-03 | -1 | 24 | 0.8916 | 5.6023 | 7.427 | 1.3609 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-03 | 0 | 24 | 0.9285 | 5.3033 | 6.9108 | 3.5021 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-03 | 1 | 24 | 0.9245 | 7.065 | 8.2268 | 5.4978 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-04 | -1 | 24 | 0.5686 | 12.3091 | 14.8428 | -9.97 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-04 | 0 | 24 | 0.6663 | 11.8739 | 14.0613 | -10.552 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-04 | 1 | 24 | 0.7207 | 11.8794 | 13.6935 | -10.9429 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-05 | -1 | 24 | 0.8868 | 10.3328 | 11.863 | 2.4684 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-05 | 0 | 24 | 0.944 | 9.1317 | 10.2395 | 2.8717 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-05 | 1 | 24 | 0.9128 | 8.7844 | 10.8745 | 3.3152 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-06 | -1 | 24 | 0.6916 | 12.0508 | 14.4435 | -11.8073 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-06 | 0 | 24 | 0.8059 | 11.5683 | 13.3343 | -11.5683 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-06 | 1 | 24 | 0.7482 | 11.2862 | 13.6171 | -11.28 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-07 | -1 | 24 | 0.8302 | 6.2842 | 7.8014 | -5.6855 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-07 | 0 | 24 | 0.9 | 5.4131 | 7.0693 | -5.4131 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-07 | 1 | 24 | 0.7877 | 5.458 | 7.908 | -5.2801 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-08 | -1 | 24 | 0.745 | 6.8583 | 9.1889 | -6.1781 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-08 | 0 | 24 | 0.8301 | 6.6646 | 8.6969 | -6.6646 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-08 | 1 | 24 | 0.8085 | 7.6841 | 9.3144 | -7.266 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-09 | -1 | 24 | 0.6048 | 15.2376 | 18.6547 | -1.0349 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-09 | 0 | 24 | 0.7421 | 12.5088 | 16.5046 | -0.5276 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-09 | 1 | 24 | 0.689 | 12.9034 | 17.2322 | 0.0628 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-10 | -1 | 24 | 0.908 | 6.1516 | 8.7381 | -1.1827 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-10 | 0 | 24 | 0.9351 | 5.7691 | 7.6603 | -2.2845 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-10 | 1 | 24 | 0.8961 | 7.6945 | 9.7823 | -3.468 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-11 | -1 | 24 | -0.6075 | 21.6849 | 27.0463 | -14.629 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-11 | 0 | 24 | -0.4498 | 21.292 | 26.8044 | -15.5042 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-11 | 1 | 24 | -0.2797 | 20.3856 | 25.9737 | -15.737 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-12 | -1 | 24 | 0.4549 | 30.4436 | 34.6054 | -27.617 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-12 | 0 | 24 | 0.3034 | 31.1198 | 35.1346 | -27.4756 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-12 | 1 | 24 | 0.0798 | 32.607 | 36.4012 | -27.9801 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-13 | -1 | 24 | 0.5662 | 15.9536 | 20.659 | -15.1415 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-13 | 0 | 24 | 0.6913 | 14.5915 | 18.0916 | -13.5574 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-13 | 1 | 24 | 0.6792 | 14.9574 | 17.1144 | -12.0357 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-14 | -1 | 24 | 0.5487 | 10.435 | 12.9549 | -2.0328 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-14 | 0 | 24 | 0.7416 | 8.4476 | 10.6219 | -2.5234 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-14 | 1 | 24 | 0.7587 | 8.0231 | 10.5172 | -3.3632 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-15 | -1 | 24 | 0.8029 | 11.4814 | 16.0259 | -8.7172 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-15 | 0 | 24 | 0.8438 | 11.7475 | 15.6513 | -10.0476 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-15 | 1 | 24 | 0.8396 | 12.6072 | 16.375 | -10.8792 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-16 | -1 | 24 | 0.1698 | 8.2918 | 11.9631 | -3.8347 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-16 | 0 | 24 | -0.0404 | 9.1432 | 13.2084 | -3.9511 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-16 | 1 | 24 | -0.3439 | 10.4309 | 14.8609 | -4.159 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-17 | -1 | 24 | 0.6092 | 5.7302 | 6.503 | 3.3938 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-17 | 0 | 24 | 0.6924 | 5.1543 | 6.1266 | 3.5165 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-17 | 1 | 24 | 0.6756 | 5.2541 | 6.1834 | 3.45 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-18 | -1 | 24 | 0.675 | 6.2866 | 8.3119 | 4.7034 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-18 | 0 | 24 | 0.6589 | 7.466 | 8.9867 | 5.0755 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-18 | 1 | 24 | 0.5795 | 9.0019 | 10.0577 | 5.6105 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-19 | -1 | 24 | -0.0579 | 11.698 | 12.7455 | 6.4773 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-19 | 0 | 24 | 0.1129 | 10.4129 | 11.7897 | 6.2819 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-19 | 1 | 24 | 0.1881 | 8.9627 | 11.1502 | 5.6804 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-20 | -1 | 24 | 0.8476 | 6.5341 | 8.3396 | 6.3246 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-20 | 0 | 24 | 0.858 | 6.6974 | 8.4952 | 6.6469 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-20 | 1 | 24 | 0.8049 | 7.8153 | 9.6858 | 7.4313 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-21 | -1 | 21 | 0.8067 | 11.8323 | 13.9178 | -0.6912 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-21 | 0 | 21 | 0.7827 | 12.0048 | 14.1004 | -0.1899 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-21 | 1 | 21 | 0.7402 | 12.1543 | 14.5759 | 0.2892 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-22 | -1 | 24 | -0.4778 | 13.3752 | 16.5351 | -10.3849 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-22 | 0 | 24 | -0.3216 | 13.1825 | 16.0155 | -10.3183 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-22 | 1 | 24 | -0.1493 | 12.5893 | 15.7276 | -10.5318 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-23 | -1 | 24 | 0.6806 | 14.1909 | 16.7292 | 13.6473 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-23 | 0 | 24 | 0.5158 | 14.6466 | 18.3492 | 13.8365 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-23 | 1 | 24 | 0.3409 | 16.0595 | 20.3698 | 14.3659 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-24 | -1 | 24 | 0.7884 | 12.5869 | 16.6696 | 12.4466 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-24 | 0 | 24 | 0.8659 | 12.18 | 14.856 | 11.8687 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-24 | 1 | 24 | 0.9115 | 11.223 | 13.3079 | 11.0843 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-25 | -1 | 24 | 0.8456 | 16.2905 | 17.0163 | 16.2905 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-25 | 0 | 24 | 0.9078 | 16.2095 | 16.6434 | 16.2095 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-25 | 1 | 24 | 0.8319 | 16.4839 | 17.2933 | 16.4839 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-26 | -1 | 24 | 0.8769 | 17.6941 | 19.0479 | 17.6941 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-26 | 0 | 24 | 0.9203 | 17.981 | 18.9441 | 17.981 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-26 | 1 | 24 | 0.8123 | 17.981 | 19.9549 | 17.981 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-27 | -1 | 24 | 0.7213 | 8.2013 | 10.0097 | 4.6533 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-27 | 0 | 24 | 0.76 | 8.0538 | 9.6219 | 4.7614 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-27 | 1 | 24 | 0.6229 | 9.9493 | 11.2559 | 4.7198 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-28 | -1 | 23 | 0.4606 | 13.4945 | 15.9631 | 12.3147 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-28 | 0 | 23 | 0.5459 | 12.9712 | 14.589 | 10.909 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-28 | 1 | 23 | 0.5663 | 12.4217 | 13.8606 | 9.956 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_february2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_february2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_february2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_february2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_february2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_february2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_february2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_february2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_february2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_february2023_conflict_register.csv)
