# August 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-8-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 744 | 744 | 744 | 744 | 744 | 744 | 717 | 717 | 717 | 96.371 | 27 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 713 | 0.6958 | 10.8821 | 14.8574 | -5.4632 |
| 0 | 713 | 0.7469 | 10.0017 | 13.7515 | -5.4249 |
| 1 | 713 | 0.7396 | 10.5834 | 13.9077 | -5.4052 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-08-02T09:00:00+00:00 | 5121 | 02-08-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T10:00:00+00:00 | 5122 | 02-08-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T11:00:00+00:00 | 5123 | 02-08-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T12:00:00+00:00 | 5124 | 02-08-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T13:00:00+00:00 | 5125 | 02-08-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T14:00:00+00:00 | 5126 | 02-08-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T15:00:00+00:00 | 5127 | 02-08-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T16:00:00+00:00 | 5128 | 02-08-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T17:00:00+00:00 | 5129 | 02-08-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T18:00:00+00:00 | 5130 | 02-08-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T19:00:00+00:00 | 5131 | 02-08-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T20:00:00+00:00 | 5132 | 02-08-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T21:00:00+00:00 | 5133 | 02-08-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T22:00:00+00:00 | 5134 | 02-08-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T23:00:00+00:00 | 5135 | 02-08-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T00:00:00+00:00 | 5136 | 03-08-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T01:00:00+00:00 | 5137 | 03-08-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T02:00:00+00:00 | 5138 | 03-08-2023 | 03:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T03:00:00+00:00 | 5139 | 03-08-2023 | 04:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T04:00:00+00:00 | 5140 | 03-08-2023 | 05:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T05:00:00+00:00 | 5141 | 03-08-2023 | 06:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T06:00:00+00:00 | 5142 | 03-08-2023 | 07:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T07:00:00+00:00 | 5143 | 03-08-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T08:00:00+00:00 | 5144 | 03-08-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T09:00:00+00:00 | 5145 | 03-08-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T10:00:00+00:00 | 5146 | 03-08-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T11:00:00+00:00 | 5147 | 03-08-2023 | 12:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 41 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-08-01 | -1 | 23 | 0.7731 | 7.1265 | 8.5975 | 2.9147 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-01 | 0 | 23 | 0.85 | 6.3784 | 7.1904 | 2.8677 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-01 | 1 | 23 | 0.8362 | 6.5813 | 7.2727 | 2.3934 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-02 | -1 | 8 | 0.8881 | 7.0766 | 8.4758 | 2.1586 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-02 | 0 | 8 | 0.9608 | 6.8216 | 8.0718 | 4.1106 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-02 | 1 | 8 | 0.5472 | 9.4942 | 11.5169 | 4.1273 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-03 | -1 | 11 | 0.3603 | 14.7847 | 17.0644 | 10.2591 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-03 | 0 | 11 | 0.4997 | 15.0614 | 16.7679 | 10.7716 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-03 | 1 | 11 | 0.5749 | 15.534 | 17.2633 | 12.0446 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-04 | -1 | 24 | 0.6876 | 8.4624 | 10.2387 | -3.8291 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-04 | 0 | 24 | 0.8053 | 6.9839 | 8.8215 | -3.7355 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-04 | 1 | 24 | 0.8717 | 6.6953 | 7.859 | -3.608 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-05 | -1 | 24 | 0.1226 | 13.1245 | 15.6847 | -2.3817 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-05 | 0 | 24 | 0.1022 | 13.1561 | 15.9032 | -2.7101 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-05 | 1 | 24 | 0.0062 | 13.8082 | 16.6361 | -3.2284 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-06 | -1 | 24 | 0.6957 | 10.7006 | 11.8644 | 8.0281 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-06 | 0 | 24 | 0.8303 | 10.1432 | 10.8689 | 8.4834 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-06 | 1 | 24 | 0.8679 | 10.1722 | 11.1143 | 9.326 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-07 | -1 | 24 | 0.8993 | 7.6174 | 9.9608 | -6.7527 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-07 | 0 | 24 | 0.9433 | 8.0059 | 9.351 | -7.4325 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-07 | 1 | 24 | 0.9392 | 9.0094 | 9.9872 | -8.3417 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-08 | -1 | 24 | 0.7035 | 12.0057 | 13.8193 | -11.8537 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-08 | 0 | 24 | 0.6803 | 10.5286 | 12.9101 | -10.5232 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-08 | 1 | 24 | 0.5941 | 10.3311 | 12.6496 | -9.3951 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-09 | -1 | 24 | 0.7843 | 12.2816 | 17.0941 | -3.708 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-09 | 0 | 24 | 0.828 | 10.0809 | 15.912 | -5.2755 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-09 | 1 | 24 | 0.8633 | 9.9488 | 15.0749 | -6.4868 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-10 | -1 | 24 | 0.8564 | 21.9336 | 24.8353 | -21.9336 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-10 | 0 | 24 | 0.9165 | 22.4429 | 24.1441 | -22.4429 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-10 | 1 | 24 | 0.9183 | 23.1331 | 24.7477 | -23.1331 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-11 | -1 | 24 | 0.8119 | 14.5768 | 15.6047 | -14.5768 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-11 | 0 | 24 | 0.8597 | 13.6226 | 14.472 | -13.6226 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-11 | 1 | 24 | 0.7764 | 12.8853 | 14.2185 | -12.8853 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-12 | -1 | 24 | 0.9668 | 9.0413 | 9.776 | -9.0413 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-12 | 0 | 24 | 0.9712 | 9.1453 | 9.8462 | -9.1453 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-12 | 1 | 24 | 0.8953 | 9.1526 | 10.7003 | -9.1425 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-13 | -1 | 24 | 0.7594 | 7.5666 | 9.3674 | -5.6557 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-13 | 0 | 24 | 0.8551 | 6.5847 | 8.3415 | -6.0195 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-13 | 1 | 24 | 0.9334 | 5.9391 | 7.1182 | -5.9391 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-14 | -1 | 24 | 0.6161 | 7.5418 | 9.2099 | -1.182 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-14 | 0 | 24 | 0.7819 | 5.6009 | 6.8773 | -0.5937 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-14 | 1 | 24 | 0.8023 | 5.6188 | 6.5631 | -0.3138 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-15 | -1 | 24 | 0.6971 | 9.082 | 12.5257 | -4.2259 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-15 | 0 | 24 | 0.8482 | 6.3395 | 9.3883 | -3.7395 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-15 | 1 | 24 | 0.9208 | 5.2034 | 7.3513 | -3.4679 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-16 | -1 | 24 | 0.8711 | 11.6635 | 15.2329 | -6.5476 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-16 | 0 | 24 | 0.9001 | 10.8654 | 14.5947 | -7.9821 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-16 | 1 | 24 | 0.8929 | 13.4924 | 15.5237 | -9.0353 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-17 | -1 | 24 | 0.8103 | 7.2942 | 9.9761 | -2.2105 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-17 | 0 | 24 | 0.9047 | 5.3906 | 7.1974 | -1.8301 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-17 | 1 | 24 | 0.9275 | 4.9373 | 6.4079 | -1.9133 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-18 | -1 | 24 | 0.8592 | 6.0002 | 7.725 | 0.6116 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-18 | 0 | 24 | 0.8664 | 6.479 | 8.4558 | 2.1582 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-18 | 1 | 24 | 0.7973 | 8.4021 | 10.8448 | 3.9682 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-19 | -1 | 24 | 0.7163 | 7.5367 | 10.543 | 4.9909 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-19 | 0 | 24 | 0.6971 | 6.866 | 9.4716 | 4.0929 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-19 | 1 | 24 | 0.6463 | 6.9458 | 8.7838 | 3.2087 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-20 | -1 | 24 | 0.9017 | 6.0436 | 7.5798 | -2.3457 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-20 | 0 | 24 | 0.9699 | 4.3519 | 5.3507 | -2.2438 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-20 | 1 | 24 | 0.9523 | 5.0008 | 5.8075 | -2.011 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-21 | -1 | 24 | 0.8959 | 10.9048 | 13.2158 | -9.3963 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-21 | 0 | 24 | 0.9542 | 9.8948 | 12.1082 | -9.8163 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-21 | 1 | 24 | 0.9513 | 10.481 | 12.8066 | -10.4399 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-22 | -1 | 24 | 0.7076 | 11.96 | 14.1674 | -4.9268 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-22 | 0 | 24 | 0.8149 | 8.8056 | 11.8872 | -5.0785 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-22 | 1 | 24 | 0.8556 | 8.7242 | 10.8651 | -5.0674 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-23 | -1 | 24 | 0.5808 | 27.1338 | 33.3595 | -25.4112 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-23 | 0 | 24 | 0.7024 | 26.0099 | 31.7708 | -26.0099 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-23 | 1 | 24 | 0.7726 | 26.7168 | 31.1223 | -26.7168 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-24 | -1 | 24 | 0.4734 | 19.1096 | 27.8255 | -15.1557 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-24 | 0 | 24 | 0.5159 | 20.5273 | 26.309 | -14.0975 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-24 | 1 | 24 | 0.4436 | 23.005 | 27.021 | -13.2355 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-25 | -1 | 24 | 0.8629 | 9.6212 | 11.8148 | -9.3327 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-25 | 0 | 24 | 0.911 | 9.6956 | 11.5109 | -9.6903 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-25 | 1 | 24 | 0.8493 | 10.3165 | 12.3782 | -9.7651 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-26 | -1 | 24 | 0.7273 | 10.0447 | 11.9134 | -3.2585 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-26 | 0 | 24 | 0.7401 | 9.5381 | 11.6155 | -1.635 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-26 | 1 | 24 | 0.6794 | 11.7127 | 13.1859 | -0.0717 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-27 | -1 | 24 | 0.9348 | 4.9797 | 6.085 | -0.155 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-27 | 0 | 24 | 0.9744 | 3.1811 | 3.8425 | -1.2007 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-27 | 1 | 24 | 0.9451 | 3.9431 | 5.0842 | -2.0683 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-28 | -1 | 24 | 0.9505 | 4.2463 | 5.187 | 0.139 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-28 | 0 | 24 | 0.9433 | 4.3874 | 5.5404 | 0.2907 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-28 | 1 | 24 | 0.839 | 8.1476 | 9.2143 | 0.2685 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-29 | -1 | 24 | 0.7282 | 14.6742 | 17.0616 | -8.8889 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-29 | 0 | 24 | 0.8911 | 10.9857 | 13.6833 | -9.1155 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-29 | 1 | 24 | 0.9661 | 10.5366 | 12.3429 | -9.7752 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-30 | -1 | 24 | 0.7088 | 8.8363 | 11.206 | 0.7039 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-30 | 0 | 24 | 0.7843 | 8.305 | 9.7317 | 1.0054 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-30 | 1 | 24 | 0.7524 | 9.129 | 10.4797 | 1.4516 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-31 | -1 | 23 | 0.6151 | 13.9211 | 20.0651 | -12.7535 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-31 | 0 | 23 | 0.7157 | 14.5313 | 18.5111 | -12.8446 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-31 | 1 | 23 | 0.7544 | 15.0646 | 17.6203 | -12.4708 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_august2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_august2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_august2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_august2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_august2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_august2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_august2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_august2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_august2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_august2023_conflict_register.csv)
