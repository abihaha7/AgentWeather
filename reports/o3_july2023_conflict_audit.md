# July 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-7-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 744 | 744 | 744 | 744 | 744 | 744 | 742 | 742 | 742 | 99.7312 | 2 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 738 | 0.7372 | 9.0048 | 11.3722 | -1.1388 |
| 0 | 738 | 0.7716 | 8.2644 | 10.6169 | -1.1348 |
| 1 | 738 | 0.7555 | 8.5329 | 10.9748 | -1.1375 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-07-18T07:00:00+00:00 | 4759 | 18-07-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-07-18T08:00:00+00:00 | 4760 | 18-07-2023 | 09:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 37 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-07-01 | -1 | 23 | 0.8467 | 9.6732 | 12.0905 | 7.4787 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-01 | 0 | 23 | 0.925 | 7.6122 | 9.0974 | 6.2668 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-01 | 1 | 23 | 0.9721 | 5.5124 | 6.6045 | 5.2661 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-02 | -1 | 24 | 0.8949 | 5.7788 | 7.3595 | -1.4408 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-02 | 0 | 24 | 0.9367 | 5.0997 | 6.386 | -1.341 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-02 | 1 | 24 | 0.9224 | 5.6057 | 6.8715 | -1.5462 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-03 | -1 | 24 | 0.7208 | 6.5648 | 7.2233 | -5.6806 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-03 | 0 | 24 | 0.8123 | 6.0189 | 6.8669 | -5.7929 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-03 | 1 | 24 | 0.7283 | 6.1749 | 7.5591 | -6.1033 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-04 | -1 | 24 | 0.4901 | 11.9912 | 13.4355 | -2.5478 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-04 | 0 | 24 | 0.3073 | 13.414 | 14.7202 | -1.7349 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-04 | 1 | 24 | 0.1564 | 14.1896 | 15.4859 | -0.7288 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-05 | -1 | 24 | 0.8123 | 9.3899 | 10.3279 | 5.8855 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-05 | 0 | 24 | 0.869 | 7.358 | 9.0172 | 5.3699 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-05 | 1 | 24 | 0.8578 | 6.827 | 8.9084 | 4.8959 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-06 | -1 | 24 | 0.888 | 10.4465 | 12.1172 | -8.5126 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-06 | 0 | 24 | 0.9639 | 8.6189 | 10.0911 | -8.363 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-06 | 1 | 24 | 0.9635 | 8.8972 | 10.0244 | -8.2881 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-07 | -1 | 24 | 0.8614 | 14.5107 | 16.4851 | 4.5243 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-07 | 0 | 24 | 0.9174 | 11.2859 | 12.7702 | 3.6491 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-07 | 1 | 24 | 0.9148 | 11.166 | 12.8409 | 3.275 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-08 | -1 | 24 | 0.3373 | 18.1417 | 22.7978 | 11.4922 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-08 | 0 | 24 | 0.4031 | 17.0967 | 22.4122 | 12.515 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-08 | 1 | 24 | 0.3884 | 17.4492 | 22.88 | 13.0001 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-09 | -1 | 24 | 0.8813 | 11.4423 | 14.5304 | -11.3738 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-09 | 0 | 24 | 0.9233 | 11.933 | 14.5818 | -11.933 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-09 | 1 | 24 | 0.9088 | 12.2351 | 15.1484 | -12.2351 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-10 | -1 | 24 | 0.8821 | 10.223 | 12.1692 | -10.223 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-10 | 0 | 24 | 0.9117 | 10.5806 | 12.3031 | -10.5806 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-10 | 1 | 24 | 0.9005 | 10.9022 | 12.7502 | -10.8772 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-11 | -1 | 24 | 0.8509 | 9.602 | 10.4809 | -9.602 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-11 | 0 | 24 | 0.781 | 9.2642 | 10.3541 | -9.0678 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-11 | 1 | 24 | 0.6465 | 9.2197 | 10.7783 | -8.6575 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-12 | -1 | 24 | 0.7493 | 4.7204 | 5.5996 | -1.3131 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-12 | 0 | 24 | 0.8784 | 3.4273 | 4.0359 | -1.2154 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-12 | 1 | 24 | 0.9234 | 2.7428 | 3.4066 | -1.4288 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-13 | -1 | 24 | 0.8676 | 4.6911 | 6.4488 | -2.022 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-13 | 0 | 24 | 0.9198 | 3.3771 | 5.3633 | -1.9243 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-13 | 1 | 24 | 0.8747 | 4.7313 | 6.1529 | -1.636 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-14 | -1 | 24 | -0.2216 | 18.3384 | 21.7008 | 5.1653 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-14 | 0 | 24 | -0.0562 | 18.2049 | 20.6386 | 4.9429 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-14 | 1 | 24 | -0.0025 | 18.0795 | 20.3491 | 4.6241 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-15 | -1 | 24 | 0.9225 | 3.1586 | 4.1051 | -2.3781 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-15 | 0 | 24 | 0.8291 | 4.3824 | 5.8523 | -3.0247 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-15 | 1 | 24 | 0.6875 | 5.9092 | 7.7045 | -3.5458 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-16 | -1 | 24 | 0.7938 | 9.1569 | 10.4033 | -9.1569 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-16 | 0 | 24 | 0.8998 | 8.0613 | 9.2825 | -8.0613 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-16 | 1 | 24 | 0.924 | 7.103 | 8.597 | -6.9581 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-17 | -1 | 24 | 0.904 | 6.2383 | 7.8349 | -5.1437 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-17 | 0 | 24 | 0.9739 | 5.147 | 6.1686 | -4.8568 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-17 | 1 | 24 | 0.9499 | 5.2165 | 6.403 | -4.5907 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-18 | -1 | 20 | 0.933 | 10.5033 | 11.9638 | -9.3897 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-18 | 0 | 20 | 0.9803 | 9.7858 | 10.685 | -9.7364 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-18 | 1 | 20 | 0.9875 | 9.9218 | 10.5759 | -9.9218 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-19 | -1 | 24 | 0.5081 | 12.3582 | 13.389 | 0.4037 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-19 | 0 | 24 | 0.6638 | 9.919 | 11.3286 | 0.7987 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-19 | 1 | 24 | 0.791 | 8.4431 | 9.436 | 1.5831 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-20 | -1 | 24 | 0.8853 | 10.6223 | 11.568 | -0.7879 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-20 | 0 | 24 | 0.959 | 8.5002 | 9.1299 | -0.3846 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-20 | 1 | 24 | 0.9427 | 8.4051 | 9.6011 | -0.1712 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-21 | -1 | 24 | 0.8315 | 7.6942 | 8.7572 | -2.1562 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-21 | 0 | 24 | 0.8474 | 7.0857 | 8.3392 | -1.8381 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-21 | 1 | 24 | 0.7776 | 7.8419 | 9.3304 | -1.9517 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-22 | -1 | 24 | 0.5726 | 9.3686 | 10.5242 | -0.6175 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-22 | 0 | 24 | 0.3774 | 10.5893 | 11.6607 | -0.8919 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-22 | 1 | 24 | 0.1618 | 11.4266 | 12.6753 | -1.0194 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-23 | -1 | 24 | 0.8946 | 5.0673 | 6.3123 | 0.2215 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-23 | 0 | 24 | 0.9217 | 4.7859 | 5.6174 | -0.4251 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-23 | 1 | 24 | 0.8918 | 5.1022 | 6.0927 | -0.9489 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-24 | -1 | 24 | 0.5019 | 13.142 | 13.866 | 5.5105 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-24 | 0 | 24 | 0.5998 | 11.1274 | 13.1798 | 6.5728 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-24 | 1 | 24 | 0.5756 | 10.5811 | 13.8694 | 7.5374 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-25 | -1 | 24 | 0.8347 | 8.6789 | 10.3812 | 2.755 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-25 | 0 | 24 | 0.8903 | 6.7794 | 8.8005 | 2.5243 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-25 | 1 | 24 | 0.8923 | 7.3541 | 8.7205 | 2.3718 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-26 | -1 | 24 | 0.9223 | 6.9252 | 8.6433 | -1.2145 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-26 | 0 | 24 | 0.9316 | 6.4837 | 8.2333 | -1.3164 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-26 | 1 | 24 | 0.8416 | 10.0821 | 11.7772 | -1.5409 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-27 | -1 | 24 | 0.6748 | 5.2015 | 5.8391 | 1.9387 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-27 | 0 | 24 | 0.7528 | 4.4306 | 5.5925 | 2.6829 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-27 | 1 | 24 | 0.7487 | 4.4323 | 6.0039 | 3.4202 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-28 | -1 | 24 | 0.8031 | 5.0622 | 6.4347 | -0.8233 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-28 | 0 | 24 | 0.9201 | 3.6978 | 4.5897 | -1.6507 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-28 | 1 | 24 | 0.9586 | 3.6886 | 4.1947 | -2.316 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-29 | -1 | 24 | 0.9282 | 7.0305 | 7.8846 | -5.8527 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-29 | 0 | 24 | 0.927 | 7.4729 | 8.2975 | -6.2352 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-29 | 1 | 24 | 0.8547 | 8.6018 | 9.6138 | -6.6316 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-30 | -1 | 24 | 0.3826 | 6.668 | 8.0708 | 2.2478 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-30 | 0 | 24 | 0.2652 | 7.4679 | 8.7286 | 2.229 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-30 | 1 | 24 | -0.0144 | 8.2567 | 10.1124 | 2.1182 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-31 | -1 | 23 | 0.8981 | 6.9497 | 8.4402 | 6.6181 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-31 | 0 | 23 | 0.8902 | 7.3769 | 8.7123 | 6.8502 | supplementary common-record diagnostic; not official daily validation |
| 2023-07-31 | 1 | 23 | 0.7887 | 8.5264 | 9.6241 | 6.8806 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_july2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_july2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_july2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_july2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_july2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_july2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_july2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_july2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_july2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_july2023_conflict_register.csv)
