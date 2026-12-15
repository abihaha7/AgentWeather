# February 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-2-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 672 | 672 | 672 | 672 | 672 | 672 | 638 | 638 | 638 | 94.9405 | 34 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 626 | 0.3605 | 2.1258 | 2.9679 | 1.8768 |
| 0 | 626 | 0.4074 | 2.1038 | 2.9188 | 1.8735 |
| 1 | 626 | 0.4264 | 2.1131 | 2.9016 | 1.8771 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-02-10T21:00:00+00:00 | 981 | 10-02-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-02-10T22:00:00+00:00 | 982 | 10-02-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T11:00:00+00:00 | 1091 | 15-02-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T12:00:00+00:00 | 1092 | 15-02-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T13:00:00+00:00 | 1093 | 15-02-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T14:00:00+00:00 | 1094 | 15-02-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T15:00:00+00:00 | 1095 | 15-02-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T16:00:00+00:00 | 1096 | 15-02-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T17:00:00+00:00 | 1097 | 15-02-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T18:00:00+00:00 | 1098 | 15-02-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T19:00:00+00:00 | 1099 | 15-02-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T20:00:00+00:00 | 1100 | 15-02-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T21:00:00+00:00 | 1101 | 15-02-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T22:00:00+00:00 | 1102 | 15-02-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-02-15T23:00:00+00:00 | 1103 | 15-02-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T00:00:00+00:00 | 1104 | 16-02-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T01:00:00+00:00 | 1105 | 16-02-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T02:00:00+00:00 | 1106 | 16-02-2023 | 03:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T03:00:00+00:00 | 1107 | 16-02-2023 | 04:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T04:00:00+00:00 | 1108 | 16-02-2023 | 05:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T05:00:00+00:00 | 1109 | 16-02-2023 | 06:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T06:00:00+00:00 | 1110 | 16-02-2023 | 07:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T07:00:00+00:00 | 1111 | 16-02-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T08:00:00+00:00 | 1112 | 16-02-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T09:00:00+00:00 | 1113 | 16-02-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T10:00:00+00:00 | 1114 | 16-02-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T11:00:00+00:00 | 1115 | 16-02-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-02-16T12:00:00+00:00 | 1116 | 16-02-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-02-22T15:00:00+00:00 | 1263 | 22-02-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-02-22T16:00:00+00:00 | 1264 | 22-02-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-02-26T10:00:00+00:00 | 1354 | 26-02-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-02-26T11:00:00+00:00 | 1355 | 26-02-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-02-27T04:00:00+00:00 | 1372 | 27-02-2023 | 05:00 | (blank) |  | (blank) | (blank) |
| 2023-02-27T05:00:00+00:00 | 1373 | 27-02-2023 | 06:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 58 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-02-01 | -1 | 23 | -0.1939 | 1.3569 | 1.5477 | 1.3567 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-01 | 0 | 23 | 0.0093 | 1.3445 | 1.5081 | 1.3445 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-01 | 1 | 23 | 0.2601 | 1.3181 | 1.4508 | 1.3181 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-02 | -1 | 24 | -0.4183 | 1.2764 | 1.4651 | 1.2764 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-02 | 0 | 24 | -0.3888 | 1.2764 | 1.4627 | 1.2764 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-02 | 1 | 24 | -0.1662 | 1.2727 | 1.4427 | 1.2727 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-03 | -1 | 24 | 0.1814 | 1.0484 | 1.3645 | 1.0254 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-03 | 0 | 24 | 0.2481 | 1.0294 | 1.3375 | 1.0064 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-03 | 1 | 24 | 0.3606 | 1.0414 | 1.3191 | 1.01 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-04 | -1 | 24 | -0.4244 | 1.8127 | 2.0614 | 1.8127 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-04 | 0 | 24 | -0.0725 | 1.8045 | 2.0173 | 1.8045 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-04 | 1 | 24 | 0.2142 | 1.7791 | 1.9634 | 1.7791 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-05 | -1 | 24 | -0.4999 | 2.1428 | 2.6687 | 2.1287 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-05 | 0 | 24 | -0.3475 | 2.1586 | 2.6654 | 2.1586 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-05 | 1 | 24 | -0.0865 | 2.1947 | 2.6462 | 2.1947 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-06 | -1 | 24 | 0.1823 | 5.3525 | 6.5005 | 5.3525 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-06 | 0 | 24 | 0.3539 | 5.3253 | 6.3614 | 5.3253 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-06 | 1 | 24 | 0.4078 | 5.3579 | 6.3502 | 5.3579 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-07 | -1 | 24 | -0.0655 | 4.7854 | 5.7865 | 4.6701 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-07 | 0 | 24 | 0.1423 | 4.5094 | 5.4794 | 4.5094 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-07 | 1 | 24 | 0.3484 | 4.3205 | 5.1078 | 4.3205 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-08 | -1 | 24 | 0.6812 | 3.6204 | 4.0406 | 3.6204 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-08 | 0 | 24 | 0.8231 | 3.83 | 4.0598 | 3.83 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-08 | 1 | 24 | 0.8492 | 3.9971 | 4.1872 | 3.9971 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-09 | -1 | 24 | -0.0071 | 3.2311 | 3.6331 | 3.2311 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-09 | 0 | 24 | 0.2501 | 3.1547 | 3.4826 | 3.1547 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-09 | 1 | 24 | 0.4263 | 3.06 | 3.3425 | 3.06 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-10 | -1 | 20 | 0.067 | 3.1858 | 3.9926 | 3.1858 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-10 | 0 | 20 | 0.2098 | 3.2349 | 3.99 | 3.2349 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-10 | 1 | 20 | 0.3563 | 3.343 | 4.0286 | 3.343 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-11 | -1 | 24 | 0.0351 | 1.9307 | 2.7132 | 1.8958 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-11 | 0 | 24 | 0.1585 | 1.9196 | 2.6655 | 1.8821 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-11 | 1 | 24 | 0.132 | 1.9589 | 2.7067 | 1.9258 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-12 | -1 | 24 | -0.0599 | 4.3657 | 4.8754 | 4.3657 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-12 | 0 | 24 | -0.0489 | 4.4067 | 4.9068 | 4.4067 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-12 | 1 | 24 | -0.0927 | 4.3884 | 4.8952 | 4.3884 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-13 | -1 | 24 | 0.4338 | 3.4232 | 3.8286 | 3.4232 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-13 | 0 | 24 | 0.5333 | 3.3794 | 3.7698 | 3.3794 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-13 | 1 | 24 | 0.4203 | 3.4049 | 3.8166 | 3.4049 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-14 | -1 | 24 | 0.6112 | 3.7058 | 4.205 | 3.6939 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-14 | 0 | 24 | 0.587 | 3.7048 | 4.2456 | 3.7048 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-14 | 1 | 24 | 0.3441 | 3.9183 | 4.5303 | 3.7085 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-15 | -1 | 10 | -0.4629 | 3.2352 | 3.6224 | 3.2352 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-15 | 0 | 10 | -0.1846 | 3.2021 | 3.525 | 3.2021 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-15 | 1 | 10 | 0.4113 | 3.0791 | 3.2503 | 3.0791 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-16 | -1 | 10 | -0.4327 | 1.082 | 1.1805 | 0.3897 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-16 | 0 | 10 | -0.1682 | 0.9005 | 0.9724 | 0.6404 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-16 | 1 | 10 | 0.2434 | 0.8954 | 1.0006 | 0.8954 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-17 | -1 | 24 | 0.1398 | 0.6365 | 0.8184 | 0.6301 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-17 | 0 | 24 | -0.0391 | 0.691 | 0.8552 | 0.6548 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-17 | 1 | 24 | -0.1819 | 0.7137 | 0.8633 | 0.6181 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-18 | -1 | 24 | 0.2425 | 0.6475 | 0.751 | -0.5569 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-18 | 0 | 24 | 0.2968 | 0.6416 | 0.759 | -0.6037 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-18 | 1 | 24 | 0.1822 | 0.6658 | 0.7825 | -0.6074 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-19 | -1 | 24 | 0.159 | 0.5767 | 0.6774 | 0.2631 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-19 | 0 | 24 | 0.1791 | 0.5201 | 0.6716 | 0.2603 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-19 | 1 | 24 | 0.1598 | 0.565 | 0.7147 | 0.297 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-20 | -1 | 24 | 0.4692 | 0.889 | 0.9845 | 0.8339 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-20 | 0 | 24 | 0.7672 | 0.8669 | 0.9466 | 0.8669 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-20 | 1 | 24 | 0.8419 | 0.8374 | 0.9034 | 0.8374 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-21 | -1 | 24 | 0.3367 | 1.6891 | 2.2354 | 1.6257 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-21 | 0 | 24 | 0.4547 | 1.5857 | 2.1571 | 1.5787 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-21 | 1 | 24 | 0.517 | 1.593 | 2.1239 | 1.5639 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-22 | -1 | 20 | 0.1509 | 1.9144 | 2.1116 | 1.9144 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-22 | 0 | 20 | -0.2496 | 2.0338 | 2.274 | 2.0338 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-22 | 1 | 20 | -0.3954 | 2.1776 | 2.3545 | 2.1776 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-23 | -1 | 24 | 0.704 | 1.5159 | 1.7098 | 1.5159 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-23 | 0 | 24 | 0.6898 | 1.5159 | 1.7126 | 1.5159 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-23 | 1 | 24 | 0.5032 | 1.5343 | 1.7656 | 1.5343 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-24 | -1 | 24 | 0.2004 | 1.8489 | 2.0773 | 1.8264 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-24 | 0 | 24 | 0.4048 | 1.843 | 2.0358 | 1.843 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-24 | 1 | 24 | 0.6016 | 1.8099 | 1.9458 | 1.8099 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-25 | -1 | 24 | -0.0612 | 0.9157 | 1.1126 | 0.9136 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-25 | 0 | 24 | 0.0422 | 0.9302 | 1.1208 | 0.9302 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-25 | 1 | 24 | 0.1182 | 0.9257 | 1.1105 | 0.8639 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-26 | -1 | 20 | 0.3856 | 0.9892 | 1.1851 | -0.4606 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-26 | 0 | 20 | 0.5324 | 0.9439 | 1.2176 | -0.8021 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-26 | 1 | 20 | 0.611 | 1.0441 | 1.3553 | -0.99 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-27 | -1 | 20 | -0.0907 | 1.0005 | 1.3114 | -0.6854 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-27 | 0 | 20 | 0.146 | 0.7902 | 1.1223 | -0.7019 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-27 | 1 | 20 | 0.4296 | 0.7067 | 0.8151 | -0.5637 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-28 | -1 | 23 | -0.5571 | 1.0719 | 1.2746 | -0.7312 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-28 | 0 | 23 | -0.3409 | 0.99 | 1.1787 | -0.6706 | supplementary common-record diagnostic; not official daily validation |
| 2023-02-28 | 1 | 23 | 0.0694 | 0.8352 | 1.0356 | -0.6255 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_february2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_february2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_february2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_february2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_february2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_february2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_february2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_february2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_february2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_february2023_conflict_register.csv)
