# September 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-9-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 720 | 720 | 720 | 720 | 720 | 720 | 719 | 719 | 719 | 99.8611 | 1 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 715 | 0.8263 | 14.3977 | 19.072 | -9.1196 |
| 0 | 715 | 0.8636 | 13.3085 | 17.4335 | -9.1549 |
| 1 | 715 | 0.8372 | 14.0391 | 18.6249 | -9.1812 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-09-24T00:00:00+00:00 | 6384 | 24-09-2023 | 01:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 36 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-09-01 | -1 | 23 | 0.5132 | 17.9238 | 20.428 | -6.5488 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-01 | 0 | 23 | 0.6835 | 14.8453 | 17.5389 | -6.859 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-01 | 1 | 23 | 0.7943 | 12.2284 | 15.2586 | -6.8359 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-02 | -1 | 24 | 0.7868 | 15.0655 | 18.0909 | -12.4174 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-02 | 0 | 24 | 0.8784 | 13.6868 | 16.6067 | -13.2447 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-02 | 1 | 24 | 0.9341 | 13.9682 | 15.8808 | -13.9682 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-03 | -1 | 24 | 0.8847 | 15.7448 | 18.1978 | -13.3138 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-03 | 0 | 24 | 0.9612 | 13.9978 | 15.205 | -13.1995 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-03 | 1 | 24 | 0.9462 | 12.8536 | 15.5008 | -12.6728 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-04 | -1 | 24 | 0.822 | 15.1495 | 18.5628 | -5.3986 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-04 | 0 | 24 | 0.8924 | 12.4849 | 15.1787 | -6.226 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-04 | 1 | 24 | 0.9006 | 12.8014 | 15.0602 | -7.2405 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-05 | -1 | 24 | 0.6643 | 17.9743 | 24.8396 | -9.0488 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-05 | 0 | 24 | 0.8297 | 13.6506 | 18.4047 | -7.9283 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-05 | 1 | 24 | 0.8849 | 12.647 | 15.5572 | -7.349 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-06 | -1 | 24 | 0.9284 | 19.4421 | 23.0074 | -15.4906 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-06 | 0 | 24 | 0.9055 | 20.3561 | 24.8689 | -16.0311 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-06 | 1 | 24 | 0.8024 | 24.7529 | 30.5008 | -16.2667 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-07 | -1 | 24 | 0.9615 | 19.8211 | 22.9414 | -18.5115 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-07 | 0 | 24 | 0.9695 | 19.0199 | 21.1927 | -16.9087 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-07 | 1 | 24 | 0.883 | 25.5935 | 29.1022 | -14.9684 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-08 | -1 | 24 | 0.7383 | 32.8759 | 38.1094 | -14.2602 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-08 | 0 | 24 | 0.8605 | 24.6134 | 30.7146 | -15.9628 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-08 | 1 | 24 | 0.91 | 22.7984 | 28.3095 | -17.7091 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-09 | -1 | 24 | 0.9372 | 38.5077 | 40.8446 | -36.571 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-09 | 0 | 24 | 0.9655 | 34.6481 | 37.5422 | -34.6481 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-09 | 1 | 24 | 0.9008 | 33.5843 | 41.0539 | -33.0598 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-10 | -1 | 24 | 0.9688 | 15.2375 | 18.0569 | -15.1923 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-10 | 0 | 24 | 0.9137 | 19.8079 | 23.929 | -17.9447 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-10 | 1 | 24 | 0.8147 | 25.0472 | 30.5325 | -20.4782 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-11 | -1 | 24 | 0.7054 | 19.3234 | 21.1115 | -19.3234 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-11 | 0 | 24 | 0.795 | 18.2621 | 19.4917 | -18.0844 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-11 | 1 | 24 | 0.818 | 17.2493 | 18.4655 | -17.0921 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-12 | -1 | 24 | 0.5191 | 13.1756 | 17.1231 | -5.4865 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-12 | 0 | 24 | 0.66 | 11.8352 | 14.732 | -5.4574 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-12 | 1 | 24 | 0.6886 | 11.5842 | 14.311 | -5.6736 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-13 | -1 | 24 | 0.0302 | 13.1013 | 15.8551 | 1.8342 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-13 | 0 | 24 | 0.158 | 12.842 | 14.9456 | 1.6014 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-13 | 1 | 24 | 0.2432 | 12.2886 | 14.3002 | 1.9146 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-14 | -1 | 24 | 0.8947 | 17.682 | 21.5398 | -16.8114 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-14 | 0 | 24 | 0.9729 | 16.6867 | 19.3278 | -16.6867 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-14 | 1 | 24 | 0.9564 | 17.8989 | 20.0414 | -16.9223 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-15 | -1 | 24 | 0.6912 | 20.5304 | 24.7463 | -9.3924 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-15 | 0 | 24 | 0.8228 | 14.9274 | 19.8749 | -9.1284 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-15 | 1 | 24 | 0.8573 | 14.8939 | 18.1031 | -8.4881 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-16 | -1 | 24 | 0.9593 | 11.9182 | 14.9731 | -11.911 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-16 | 0 | 24 | 0.9671 | 13.9745 | 15.7958 | -13.4951 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-16 | 1 | 24 | 0.9309 | 17.3604 | 19.2624 | -15.4576 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-17 | -1 | 24 | 0.7185 | 11.5517 | 13.6917 | -5.0035 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-17 | 0 | 24 | 0.7005 | 11.7664 | 14.0584 | -2.8456 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-17 | 1 | 24 | 0.6306 | 12.1116 | 15.0859 | -1.565 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-18 | -1 | 24 | 0.8151 | 4.9496 | 6.1767 | 0.8169 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-18 | 0 | 24 | 0.8348 | 4.3787 | 5.7998 | -0.1249 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-18 | 1 | 24 | 0.8187 | 5.0498 | 6.0351 | -0.1664 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-19 | -1 | 24 | 0.8421 | 3.8458 | 4.3972 | 2.5858 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-19 | 0 | 24 | 0.8234 | 3.9302 | 4.4661 | 2.4631 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-19 | 1 | 24 | 0.7556 | 4.2504 | 4.8481 | 2.3467 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-20 | -1 | 24 | 0.7035 | 6.7849 | 8.2604 | -3.2903 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-20 | 0 | 24 | 0.6457 | 7.4583 | 8.88 | -2.8392 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-20 | 1 | 24 | 0.4745 | 8.5099 | 10.0675 | -2.5593 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-21 | -1 | 24 | 0.7499 | 11.6001 | 13.85 | -8.3493 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-21 | 0 | 24 | 0.6758 | 12.2874 | 14.7641 | -7.919 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-21 | 1 | 24 | 0.4112 | 15.3138 | 18.1582 | -7.5725 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-22 | -1 | 24 | 0.7451 | 9.7203 | 13.4089 | -3.4237 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-22 | 0 | 24 | 0.8313 | 7.6525 | 11.4254 | -3.3739 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-22 | 1 | 24 | 0.8615 | 8.278 | 10.5856 | -3.1105 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-23 | -1 | 23 | 0.8643 | 6.7146 | 8.6736 | 0.9201 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-23 | 0 | 23 | 0.9252 | 4.8648 | 6.544 | 0.1544 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-23 | 1 | 23 | 0.9154 | 4.9211 | 6.9018 | -0.6439 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-24 | -1 | 22 | 0.8157 | 3.5884 | 5.4359 | 1.474 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-24 | 0 | 22 | 0.7691 | 3.8266 | 5.7694 | 1.5957 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-24 | 1 | 22 | 0.6465 | 4.9508 | 6.5138 | 1.4702 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-25 | -1 | 24 | 0.6416 | 10.0343 | 13.9024 | -6.5868 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-25 | 0 | 24 | 0.6032 | 12.0077 | 14.4314 | -6.4974 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-25 | 1 | 24 | 0.4583 | 14.1253 | 16.3081 | -6.2702 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-26 | -1 | 24 | 0.7586 | 17.2988 | 19.5932 | -15.532 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-26 | 0 | 24 | 0.8182 | 16.1221 | 18.577 | -15.4135 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-26 | 1 | 24 | 0.7701 | 16.7915 | 19.3862 | -15.4884 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-27 | -1 | 24 | 0.7544 | 13.7988 | 18.0372 | -10.7073 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-27 | 0 | 24 | 0.8736 | 12.2726 | 16.0963 | -11.3705 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-27 | 1 | 24 | 0.9472 | 12.0037 | 14.7548 | -11.8694 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-28 | -1 | 24 | 0.5496 | 8.6971 | 9.7467 | -5.9758 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-28 | 0 | 24 | 0.6408 | 7.7941 | 8.5537 | -5.2316 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-28 | 1 | 24 | 0.6987 | 6.7128 | 7.5234 | -4.4915 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-29 | -1 | 24 | 0.8273 | 6.4821 | 7.8204 | -0.2073 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-29 | 0 | 24 | 0.8917 | 5.5781 | 6.3526 | 0.7635 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-29 | 1 | 24 | 0.8274 | 5.7321 | 7.9895 | 1.5507 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-30 | -1 | 23 | 0.9403 | 12.2271 | 13.7347 | -11.1413 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-30 | 0 | 23 | 0.986 | 12.5686 | 13.5537 | -12.5686 | supplementary common-record diagnostic; not official daily validation |
| 2023-09-30 | 1 | 23 | 0.9808 | 13.6438 | 14.7239 | -13.6438 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_september2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_september2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_september2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_september2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_september2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_september2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_september2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_september2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_september2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_september2023_conflict_register.csv)
