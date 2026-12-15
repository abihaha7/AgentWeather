# May 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-5-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 744 | 744 | 744 | 744 | 744 | 744 | 741 | 741 | 741 | 99.5968 | 3 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 735 | 0.2617 | 0.7199 | 0.9034 | 0.6125 |
| 0 | 735 | 0.3275 | 0.7084 | 0.8811 | 0.6144 |
| 1 | 735 | 0.3719 | 0.7013 | 0.8662 | 0.6169 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-05-03T14:00:00+00:00 | 2942 | 03-05-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-05-31T15:00:00+00:00 | 3615 | 31-05-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-05-31T16:00:00+00:00 | 3616 | 31-05-2023 | 17:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 42 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-05-01 | -1 | 23 | -0.395 | 0.6557 | 0.894 | 0.5994 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-01 | 0 | 23 | -0.283 | 0.668 | 0.8931 | 0.6174 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-01 | 1 | 23 | -0.2864 | 0.6792 | 0.894 | 0.6365 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-02 | -1 | 24 | -0.1005 | 0.6948 | 0.7816 | 0.6948 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-02 | 0 | 24 | -0.2717 | 0.6921 | 0.7897 | 0.6921 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-02 | 1 | 24 | -0.2852 | 0.7322 | 0.8398 | 0.7322 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-03 | -1 | 21 | 0.0623 | 1.0255 | 1.1445 | 0.8316 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-03 | 0 | 21 | 0.1758 | 0.9974 | 1.104 | 0.8847 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-03 | 1 | 21 | 0.3487 | 0.9817 | 1.0706 | 0.944 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-04 | -1 | 24 | 0.391 | 1.0521 | 1.2837 | 0.3141 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-04 | 0 | 24 | 0.6368 | 0.8892 | 1.0803 | 0.3059 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-04 | 1 | 24 | 0.8139 | 0.7413 | 0.9029 | 0.2986 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-05 | -1 | 24 | -0.4036 | 0.5259 | 0.6322 | 0.4871 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-05 | 0 | 24 | -0.3136 | 0.5328 | 0.6248 | 0.509 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-05 | 1 | 24 | -0.0971 | 0.5254 | 0.6109 | 0.5126 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-06 | -1 | 24 | 0.5456 | 0.8224 | 0.8886 | 0.8224 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-06 | 0 | 24 | 0.4647 | 0.8361 | 0.9076 | 0.8361 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-06 | 1 | 24 | 0.2662 | 0.8214 | 0.9105 | 0.8214 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-07 | -1 | 24 | -0.1392 | 0.6952 | 0.851 | 0.6934 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-07 | 0 | 24 | -0.0223 | 0.6687 | 0.8204 | 0.6687 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-07 | 1 | 24 | 0.2232 | 0.6687 | 0.7919 | 0.6687 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-08 | -1 | 24 | 0.1966 | 0.6578 | 0.7647 | 0.6578 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-08 | 0 | 24 | -0.0608 | 0.6595 | 0.7781 | 0.6495 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-08 | 1 | 24 | -0.0293 | 0.6689 | 0.7943 | 0.6678 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-09 | -1 | 24 | -0.2595 | 0.613 | 0.6969 | 0.5945 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-09 | 0 | 24 | 0.1366 | 0.5975 | 0.6664 | 0.5945 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-09 | 1 | 24 | 0.4363 | 0.5689 | 0.6199 | 0.5689 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-10 | -1 | 24 | -0.2071 | 0.6719 | 0.7777 | 0.6571 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-10 | 0 | 24 | 0.0809 | 0.6683 | 0.7559 | 0.6681 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-10 | 1 | 24 | 0.1694 | 0.6827 | 0.759 | 0.6827 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-11 | -1 | 24 | -0.1189 | 1.2495 | 1.3454 | 1.2495 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-11 | 0 | 24 | -0.0036 | 1.2577 | 1.3433 | 1.2577 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-11 | 1 | 24 | 0.0238 | 1.2138 | 1.3188 | 1.2138 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-12 | -1 | 24 | -0.3497 | 0.3524 | 0.4326 | 0.0281 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-12 | 0 | 24 | 0.0089 | 0.2936 | 0.3775 | 0.0308 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-12 | 1 | 24 | 0.0269 | 0.2662 | 0.3562 | 0.0748 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-13 | -1 | 24 | 0.0186 | 0.8204 | 0.9358 | 0.8204 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-13 | 0 | 24 | 0.1473 | 0.8204 | 0.929 | 0.8204 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-13 | 1 | 24 | 0.2265 | 0.8277 | 0.9313 | 0.8277 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-14 | -1 | 24 | -0.1522 | 0.7608 | 0.9121 | 0.7272 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-14 | 0 | 24 | -0.0383 | 0.7346 | 0.8769 | 0.6997 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-14 | 1 | 24 | 0.1023 | 0.6988 | 0.8334 | 0.6777 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-15 | -1 | 24 | -0.5196 | 0.5404 | 0.7653 | 0.5006 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-15 | 0 | 24 | -0.2234 | 0.5376 | 0.7283 | 0.4978 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-15 | 1 | 24 | -0.026 | 0.5391 | 0.7037 | 0.5015 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-16 | -1 | 24 | 0.1948 | 0.8521 | 0.9976 | 0.8521 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-16 | 0 | 24 | 0.2713 | 0.8878 | 1.0132 | 0.8878 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-16 | 1 | 24 | 0.3883 | 0.8988 | 1.0046 | 0.8988 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-17 | -1 | 24 | 0.6087 | 1.2403 | 1.2852 | 1.2403 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-17 | 0 | 24 | 0.7417 | 1.2321 | 1.2633 | 1.2321 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-17 | 1 | 24 | 0.6763 | 1.2247 | 1.2631 | 1.2247 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-18 | -1 | 24 | -0.0544 | 1.5042 | 1.6499 | 1.5042 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-18 | 0 | 24 | 0.1366 | 1.4987 | 1.6268 | 1.4987 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-18 | 1 | 24 | 0.2447 | 1.506 | 1.6231 | 1.506 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-19 | -1 | 24 | 0.5967 | 1.3229 | 1.4321 | 1.3229 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-19 | 0 | 24 | 0.6391 | 1.3229 | 1.4255 | 1.3229 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-19 | 1 | 24 | 0.6634 | 1.3156 | 1.4152 | 1.3156 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-20 | -1 | 24 | 0.0653 | 0.6907 | 0.8125 | 0.6907 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-20 | 0 | 24 | 0.2762 | 0.6799 | 0.7801 | 0.6769 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-20 | 1 | 24 | 0.4597 | 0.6842 | 0.7613 | 0.6842 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-21 | -1 | 24 | 0.5184 | 0.7829 | 0.8182 | 0.7829 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-21 | 0 | 24 | 0.657 | 0.8022 | 0.8238 | 0.8022 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-21 | 1 | 24 | 0.5742 | 0.7838 | 0.8141 | 0.7838 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-22 | -1 | 24 | 0.5165 | 0.5284 | 0.6111 | -0.0727 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-22 | 0 | 24 | 0.644 | 0.496 | 0.5784 | -0.0672 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-22 | 1 | 24 | 0.6192 | 0.4991 | 0.6091 | -0.0415 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-23 | -1 | 24 | 0.0098 | 0.9353 | 1.156 | 0.9174 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-23 | 0 | 24 | 0.1028 | 0.9323 | 1.1468 | 0.9202 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-23 | 1 | 24 | 0.2008 | 0.9138 | 1.1258 | 0.9091 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-24 | -1 | 24 | 0.1475 | 0.8853 | 1.089 | 0.8853 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-24 | 0 | 24 | 0.3103 | 0.877 | 1.0491 | 0.877 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-24 | 1 | 24 | 0.5748 | 0.8254 | 0.954 | 0.8254 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-25 | -1 | 24 | 0.4987 | 0.4951 | 0.6203 | 0.0164 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-25 | 0 | 24 | 0.7113 | 0.3925 | 0.4799 | -0.003 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-25 | 1 | 24 | 0.6798 | 0.408 | 0.5105 | 0.0523 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-26 | -1 | 24 | 0.1994 | 0.4724 | 0.5711 | 0.466 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-26 | 0 | 24 | 0.1687 | 0.4871 | 0.5803 | 0.4825 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-26 | 1 | 24 | 0.1308 | 0.4912 | 0.586 | 0.4862 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-27 | -1 | 24 | 0.5717 | 0.3539 | 0.4004 | 0.1344 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-27 | 0 | 24 | 0.4936 | 0.3685 | 0.4251 | 0.1067 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-27 | 1 | 24 | 0.2641 | 0.4183 | 0.497 | 0.092 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-28 | -1 | 24 | 0.6198 | 0.3439 | 0.4262 | 0.2483 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-28 | 0 | 24 | 0.5855 | 0.3825 | 0.4656 | 0.2953 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-28 | 1 | 24 | 0.5759 | 0.397 | 0.4786 | 0.3101 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-29 | -1 | 24 | 0.1031 | 0.2558 | 0.3373 | 0.2306 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-29 | 0 | 24 | 0.02 | 0.2317 | 0.3252 | 0.2168 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-29 | 1 | 24 | 0.1062 | 0.2164 | 0.306 | 0.202 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-30 | -1 | 24 | -0.2611 | 0.2075 | 0.2478 | 0.0268 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-30 | 0 | 24 | -0.1687 | 0.207 | 0.2376 | 0.0102 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-30 | 1 | 24 | -0.1912 | 0.224 | 0.2486 | 0.025 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-31 | -1 | 19 | 0.0713 | 0.2438 | 0.293 | -0.0479 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-31 | 0 | 19 | 0.1095 | 0.2464 | 0.2937 | -0.0514 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-31 | 1 | 19 | 0.0344 | 0.2619 | 0.3075 | -0.0841 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_may2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_may2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_may2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_may2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_may2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_may2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_may2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_may2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_may2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_may2023_conflict_register.csv)
