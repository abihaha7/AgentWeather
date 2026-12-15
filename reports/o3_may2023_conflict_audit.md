# May 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-5-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 744 | 744 | 744 | 744 | 744 | 744 | 743 | 743 | 743 | 99.8656 | 1 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 739 | 0.6927 | 10.9118 | 14.4365 | -0.1359 |
| 0 | 739 | 0.7204 | 10.5079 | 13.862 | -0.1374 |
| 1 | 739 | 0.7037 | 11.02 | 14.2117 | -0.1453 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-05-31T15:00:00+00:00 | 3615 | 31-05-2023 | 16:00 | (blank) |  | (blank) | (blank) |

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
| 2023-05-01 | -1 | 23 | 0.5287 | 11.5656 | 15.6601 | -9.0648 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-01 | 0 | 23 | 0.6211 | 9.6385 | 14.2354 | -8.0171 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-01 | 1 | 23 | 0.6461 | 9.5027 | 13.4431 | -7.0337 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-02 | -1 | 24 | 0.9223 | 7.7143 | 9.8059 | -5.4505 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-02 | 0 | 24 | 0.9382 | 8.6939 | 10.1868 | -6.6458 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-02 | 1 | 24 | 0.9085 | 10.0444 | 11.7949 | -7.8848 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-03 | -1 | 24 | 0.8606 | 6.6484 | 8.6789 | 0.4171 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-03 | 0 | 24 | 0.9317 | 5.1056 | 6.2778 | 0.81 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-03 | 1 | 24 | 0.9248 | 5.3304 | 6.659 | 1.4697 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-04 | -1 | 24 | 0.6347 | 8.8905 | 12.2838 | -0.9184 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-04 | 0 | 24 | 0.6678 | 9.4592 | 11.9758 | -1.3945 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-04 | 1 | 24 | 0.6218 | 10.7312 | 13.083 | -2.2122 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-05 | -1 | 24 | 0.6278 | 11.3026 | 12.849 | -10.0818 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-05 | 0 | 24 | 0.6537 | 10.2733 | 12.2598 | -9.5101 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-05 | 1 | 24 | 0.5742 | 9.5228 | 12.1523 | -8.6619 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-06 | -1 | 24 | 0.5947 | 11.474 | 14.8948 | -9.9339 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-06 | 0 | 24 | 0.6391 | 12.2265 | 14.433 | -9.5909 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-06 | 1 | 24 | 0.4684 | 13.0114 | 15.5478 | -9.7766 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-07 | -1 | 24 | 0.7722 | 14.4474 | 17.5767 | -11.8517 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-07 | 0 | 24 | 0.7139 | 14.1183 | 17.1464 | -10.7624 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-07 | 1 | 24 | 0.616 | 14.851 | 17.4606 | -9.2379 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-08 | -1 | 24 | 0.9345 | 8.1999 | 9.4033 | -7.5493 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-08 | 0 | 24 | 0.9193 | 8.3448 | 10.1215 | -7.9859 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-08 | 1 | 24 | 0.8672 | 9.0178 | 11.6745 | -8.6317 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-09 | -1 | 24 | 0.8883 | 7.5595 | 8.9414 | -6.9527 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-09 | 0 | 24 | 0.8214 | 8.482 | 9.8288 | -6.9921 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-09 | 1 | 24 | 0.7219 | 8.9476 | 10.932 | -6.9118 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-10 | -1 | 24 | 0.8317 | 7.5487 | 9.4739 | 3.4407 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-10 | 0 | 24 | 0.8625 | 7.2924 | 8.6522 | 3.3617 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-10 | 1 | 24 | 0.8286 | 7.8458 | 9.4492 | 3.2592 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-11 | -1 | 24 | 0.3321 | 13.0959 | 16.0268 | 5.6559 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-11 | 0 | 24 | 0.3677 | 12.9299 | 16.1597 | 6.4687 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-11 | 1 | 24 | 0.3136 | 14.0342 | 17.2539 | 7.3557 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-12 | -1 | 24 | 0.8968 | 13.9146 | 15.695 | 13.9146 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-12 | 0 | 24 | 0.8791 | 12.2142 | 14.2393 | 11.8981 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-12 | 1 | 24 | 0.857 | 10.7147 | 12.8259 | 9.6447 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-13 | -1 | 24 | -0.4182 | 16.8302 | 22.6298 | 13.8844 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-13 | 0 | 24 | -0.3153 | 16.5394 | 22.1449 | 13.9738 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-13 | 1 | 24 | -0.1829 | 16.948 | 21.5756 | 14.3646 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-14 | -1 | 24 | 0.6649 | 16.0141 | 18.9076 | -6.0735 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-14 | 0 | 24 | 0.7601 | 13.4461 | 16.901 | -5.271 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-14 | 1 | 24 | 0.7711 | 12.4397 | 16.1386 | -4.4367 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-15 | -1 | 24 | 0.7105 | 15.0033 | 17.5325 | 11.9668 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-15 | 0 | 24 | 0.8818 | 13.5535 | 16.0354 | 12.6362 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-15 | 1 | 24 | 0.9471 | 13.3289 | 15.4307 | 12.9771 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-16 | -1 | 24 | 0.9258 | 14.0457 | 16.1741 | 9.0749 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-16 | 0 | 24 | 0.9287 | 14.1819 | 16.0901 | 8.6716 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-16 | 1 | 24 | 0.865 | 14.031 | 17.1949 | 8.7631 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-17 | -1 | 24 | 0.7113 | 11.502 | 14.3857 | -3.8378 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-17 | 0 | 24 | 0.5923 | 13.1901 | 16.069 | -4.1288 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-17 | 1 | 24 | 0.3712 | 15.5183 | 18.737 | -4.9521 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-18 | -1 | 24 | 0.7327 | 18.019 | 24.8534 | -13.7037 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-18 | 0 | 24 | 0.7233 | 19.9322 | 25.335 | -14.2401 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-18 | 1 | 24 | 0.6697 | 22.0761 | 26.3394 | -14.8721 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-19 | -1 | 24 | 0.617 | 13.3583 | 18.2678 | -7.5219 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-19 | 0 | 24 | 0.7013 | 12.7431 | 16.8056 | -7.7152 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-19 | 1 | 24 | 0.7525 | 13.0531 | 15.5969 | -7.305 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-20 | -1 | 24 | 0.8287 | 7.7207 | 10.8939 | 4.2088 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-20 | 0 | 24 | 0.9221 | 5.8972 | 8.1668 | 4.5206 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-20 | 1 | 24 | 0.9398 | 5.7869 | 7.3731 | 4.3321 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-21 | -1 | 24 | 0.8904 | 7.3908 | 8.5512 | 6.0036 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-21 | 0 | 24 | 0.8738 | 7.0387 | 8.5124 | 5.5837 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-21 | 1 | 24 | 0.7799 | 7.2824 | 9.4211 | 5.6058 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-22 | -1 | 24 | 0.31 | 12.5565 | 16.472 | 12.1074 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-22 | 0 | 24 | 0.52 | 12.4004 | 15.3354 | 12.1406 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-22 | 1 | 24 | 0.6076 | 12.2234 | 14.6615 | 11.8607 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-23 | -1 | 24 | 0.5715 | 11.1872 | 13.8868 | 5.7931 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-23 | 0 | 24 | 0.6738 | 11.464 | 13.2585 | 6.6246 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-23 | 1 | 24 | 0.707 | 11.9375 | 13.4963 | 7.4922 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-24 | -1 | 24 | 0.7366 | 15.6862 | 19.3333 | -7.2042 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-24 | 0 | 24 | 0.8156 | 13.2455 | 17.9819 | -7.99 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-24 | 1 | 24 | 0.8678 | 13.4238 | 17.0083 | -8.3254 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-25 | -1 | 24 | 0.6987 | 16.1251 | 18.8863 | 1.4272 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-25 | 0 | 24 | 0.8377 | 16.1399 | 17.8012 | 1.635 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-25 | 1 | 24 | 0.8134 | 16.4279 | 17.9833 | 1.466 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-26 | -1 | 24 | 0.8811 | 7.5612 | 8.9202 | 4.8347 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-26 | 0 | 24 | 0.9444 | 6.6277 | 7.9291 | 4.922 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-26 | 1 | 24 | 0.9292 | 6.3593 | 8.1977 | 4.983 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-27 | -1 | 24 | 0.9409 | 5.5465 | 7.1485 | -1.0213 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-27 | 0 | 24 | 0.9294 | 5.1354 | 7.3111 | -0.6575 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-27 | 1 | 24 | 0.8333 | 8.1933 | 9.7564 | -0.1918 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-28 | -1 | 24 | 0.9138 | 7.3131 | 9.7439 | -1.8857 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-28 | 0 | 24 | 0.9599 | 5.0645 | 7.2037 | -2.788 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-28 | 1 | 24 | 0.9413 | 6.9137 | 8.7761 | -3.6805 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-29 | -1 | 24 | 0.6741 | 5.6745 | 6.679 | 0.9954 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-29 | 0 | 24 | 0.737 | 5.2722 | 6.1484 | 1.38 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-29 | 1 | 24 | 0.7351 | 5.5423 | 6.2081 | 1.5519 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-30 | -1 | 24 | 0.102 | 8.3258 | 10.5432 | 2.7179 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-30 | 0 | 24 | -0.2156 | 9.2945 | 12.0231 | 2.5537 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-30 | 1 | 24 | -0.4933 | 10.0926 | 13.2141 | 2.5148 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-31 | -1 | 20 | 0.3122 | 5.1044 | 6.7495 | 2.4557 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-31 | 0 | 20 | 0.4198 | 4.8151 | 6.0049 | 2.3318 | supplementary common-record diagnostic; not official daily validation |
| 2023-05-31 | 1 | 20 | 0.2739 | 5.5073 | 6.6033 | 2.0482 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_may2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_may2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_may2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_may2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_may2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_may2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_may2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_may2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_may2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_may2023_conflict_register.csv)
