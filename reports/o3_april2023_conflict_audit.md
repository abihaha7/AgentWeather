# April 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-4-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 720 | 720 | 720 | 720 | 720 | 720 | 716 | 716 | 716 | 99.4444 | 4 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 712 | 0.7009 | 13.9007 | 18.5602 | -5.3791 |
| 0 | 712 | 0.7188 | 13.3659 | 18.1099 | -5.4244 |
| 1 | 712 | 0.6871 | 13.9879 | 18.9273 | -5.4529 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-04-26T11:00:00+00:00 | 2771 | 26-04-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-04-26T12:00:00+00:00 | 2772 | 26-04-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-04-26T13:00:00+00:00 | 2773 | 26-04-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-04-26T14:00:00+00:00 | 2774 | 26-04-2023 | 15:00 | (blank) |  | (blank) | (blank) |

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
| 2023-04-01 | -1 | 23 | 0.3513 | 11.9292 | 13.6768 | 11.1206 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-01 | 0 | 23 | 0.3147 | 11.1023 | 13.3051 | 10.5241 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-01 | 1 | 23 | 0.1604 | 10.8149 | 13.7742 | 10.4026 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-02 | -1 | 24 | 0.4195 | 12.9211 | 13.853 | 7.2763 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-02 | 0 | 24 | 0.5348 | 11.3578 | 12.4845 | 6.4905 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-02 | 1 | 24 | 0.6748 | 9.9526 | 11.3566 | 6.2188 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-03 | -1 | 24 | 0.7003 | 11.5458 | 13.4521 | 0.1641 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-03 | 0 | 24 | 0.8519 | 8.3236 | 9.6278 | 0.8688 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-03 | 1 | 24 | 0.8769 | 7.666 | 8.9098 | 1.3899 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-04 | -1 | 24 | 0.7492 | 13.1952 | 19.2366 | -9.4853 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-04 | 0 | 24 | 0.7242 | 11.9752 | 20.2273 | -10.138 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-04 | 1 | 24 | 0.6085 | 15.5873 | 23.3723 | -10.928 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-05 | -1 | 24 | 0.7373 | 32.2242 | 37.3701 | -32.2242 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-05 | 0 | 24 | 0.7382 | 32.3635 | 37.5146 | -32.3635 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-05 | 1 | 24 | 0.564 | 32.6851 | 38.5917 | -32.6851 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-06 | -1 | 24 | 0.0257 | 12.9143 | 15.0856 | 4.885 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-06 | 0 | 24 | 0.0742 | 12.0391 | 14.6304 | 5.386 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-06 | 1 | 24 | 0.0411 | 11.6827 | 14.7537 | 6.1982 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-07 | -1 | 24 | 0.8286 | 10.6879 | 15.5388 | -4.288 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-07 | 0 | 24 | 0.9397 | 8.76 | 11.3124 | -2.8203 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-07 | 1 | 24 | 0.8916 | 10.3366 | 12.7101 | -2.4295 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-08 | -1 | 24 | 0.8599 | 17.2031 | 22.4442 | -16.4703 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-08 | 0 | 24 | 0.8358 | 19.5647 | 24.3532 | -17.9983 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-08 | 1 | 24 | 0.756 | 22.317 | 26.8783 | -18.5582 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-09 | -1 | 24 | 0.8246 | 22.7281 | 29.1069 | -22.6458 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-09 | 0 | 24 | 0.9022 | 23.4254 | 28.1693 | -23.4254 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-09 | 1 | 24 | 0.9293 | 24.1488 | 28.3228 | -24.1488 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-10 | -1 | 24 | 0.801 | 7.1732 | 8.5129 | -2.2779 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-10 | 0 | 24 | 0.7595 | 7.7277 | 8.8376 | -2.3777 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-10 | 1 | 24 | 0.61 | 8.4052 | 9.9907 | -2.5994 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-11 | -1 | 24 | 0.8435 | 2.9937 | 3.6463 | -0.7679 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-11 | 0 | 24 | 0.8658 | 2.788 | 3.4045 | -0.7201 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-11 | 1 | 24 | 0.7128 | 3.9212 | 4.8365 | -0.9307 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-12 | -1 | 24 | 0.7203 | 6.7016 | 8.1639 | -1.1461 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-12 | 0 | 24 | 0.8615 | 4.6957 | 5.8408 | -0.8655 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-12 | 1 | 24 | 0.825 | 5.3109 | 6.5183 | -0.7602 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-13 | -1 | 24 | 0.7579 | 9.5554 | 12.2507 | 1.4376 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-13 | 0 | 24 | 0.8233 | 9.0428 | 11.2684 | 1.9947 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-13 | 1 | 24 | 0.8126 | 8.9404 | 11.2945 | 2.9205 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-14 | -1 | 24 | 0.6432 | 12.9733 | 16.5246 | -9.7867 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-14 | 0 | 24 | 0.6928 | 12.1414 | 15.5125 | -9.2358 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-14 | 1 | 24 | 0.6665 | 12.26 | 15.6969 | -8.7618 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-15 | -1 | 24 | 0.448 | 17.168 | 22.4964 | -2.3051 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-15 | 0 | 24 | 0.6672 | 14.7329 | 19.0688 | -2.0868 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-15 | 1 | 24 | 0.8058 | 13.0066 | 16.3279 | -1.732 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-16 | -1 | 24 | 0.9566 | 30.4283 | 33.1253 | -30.4283 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-16 | 0 | 24 | 0.9053 | 31.3638 | 34.9394 | -31.3638 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-16 | 1 | 24 | 0.7892 | 33.2041 | 36.839 | -31.5578 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-17 | -1 | 24 | 0.8521 | 17.1919 | 21.0196 | -8.752 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-17 | 0 | 24 | 0.9195 | 16.1821 | 18.7594 | -9.1304 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-17 | 1 | 24 | 0.9001 | 18.0987 | 19.9437 | -10.192 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-18 | -1 | 24 | -0.5098 | 10.9012 | 12.2551 | -1.8281 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-18 | 0 | 24 | -0.5785 | 10.8396 | 12.4234 | -1.7117 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-18 | 1 | 24 | -0.6993 | 11.1039 | 12.9445 | -1.7921 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-19 | -1 | 24 | 0.8363 | 10.951 | 12.5736 | 1.1723 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-19 | 0 | 24 | 0.9278 | 6.6087 | 8.4653 | 0.6817 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-19 | 1 | 24 | 0.9657 | 4.2082 | 5.9982 | 0.2243 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-20 | -1 | 24 | 0.7751 | 9.0029 | 10.5582 | 6.0774 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-20 | 0 | 24 | 0.8394 | 9.0075 | 10.1066 | 6.9463 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-20 | 1 | 24 | 0.7244 | 9.7744 | 12.2386 | 7.6614 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-21 | -1 | 24 | 0.5109 | 13.6653 | 19.1583 | -13.5768 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-21 | 0 | 24 | 0.6321 | 13.0333 | 17.6289 | -12.8284 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-21 | 1 | 24 | 0.7078 | 11.988 | 15.5399 | -10.816 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-22 | -1 | 24 | 0.9619 | 8.5157 | 12.4322 | -6.0514 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-22 | 0 | 24 | 0.9748 | 8.6003 | 11.6335 | -7.3798 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-22 | 1 | 24 | 0.941 | 10.8258 | 16.1009 | -9.4697 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-23 | -1 | 24 | 0.4424 | 11.2977 | 12.2702 | -3.2057 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-23 | 0 | 24 | 0.4678 | 11.8348 | 12.9492 | -1.9937 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-23 | 1 | 24 | 0.3858 | 13.2371 | 14.4308 | -1.0984 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-24 | -1 | 24 | 0.7239 | 14.7377 | 15.9625 | 14.5387 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-24 | 0 | 24 | 0.6946 | 13.651 | 15.3034 | 13.651 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-24 | 1 | 24 | 0.6319 | 12.7916 | 14.8194 | 12.7446 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-25 | -1 | 24 | 0.338 | 15.9374 | 19.6329 | 1.2187 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-25 | 0 | 24 | 0.3894 | 14.9874 | 19.0151 | 0.8425 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-25 | 1 | 24 | 0.4191 | 14.5453 | 18.6394 | 0.9422 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-26 | -1 | 18 | -0.1133 | 18.7371 | 23.7311 | -14.2387 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-26 | 0 | 18 | -0.3278 | 19.1862 | 23.1177 | -12.7641 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-26 | 1 | 18 | -0.6107 | 20.4557 | 23.8081 | -11.7718 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-27 | -1 | 24 | 0.7059 | 10.5573 | 12.4286 | -0.5614 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-27 | 0 | 24 | 0.7337 | 9.2587 | 11.8301 | -0.3224 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-27 | 1 | 24 | 0.6244 | 11.4487 | 14.0153 | -0.0923 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-28 | -1 | 24 | 0.4331 | 10.7474 | 12.9139 | 1.6831 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-28 | 0 | 24 | 0.5425 | 10.7648 | 12.2594 | 2.2714 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-28 | 1 | 24 | 0.5789 | 10.1865 | 12.2228 | 3.0891 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-29 | -1 | 24 | 0.9736 | 9.8137 | 12.0453 | -9.0386 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-29 | 0 | 24 | 0.9424 | 12.0625 | 14.0009 | -9.4481 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-29 | 1 | 24 | 0.849 | 16.032 | 18.5564 | -10.64 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-30 | -1 | 23 | 0.834 | 24.1789 | 29.5942 | -24.1789 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-30 | 0 | 23 | 0.8486 | 25.4197 | 30.8815 | -25.4197 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-30 | 1 | 23 | 0.819 | 26.7164 | 32.1818 | -26.1992 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_april2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_april2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_april2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_april2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_april2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_april2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_april2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_april2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_april2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_april2023_conflict_register.csv)
