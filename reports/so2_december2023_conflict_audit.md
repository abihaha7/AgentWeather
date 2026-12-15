# December 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-12-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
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
| -1 | 738 | 0.2297 | 1.295 | 2.0179 | 1.1515 |
| 0 | 738 | 0.266 | 1.2876 | 2.0001 | 1.1549 |
| 1 | 738 | 0.2887 | 1.2865 | 1.9893 | 1.1573 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-12-14T11:00:00+00:00 | 8339 | 14-12-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-12-14T12:00:00+00:00 | 8340 | 14-12-2023 | 13:00 | (blank) |  | (blank) | (blank) |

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
| 2023-12-01 | -1 | 23 | -0.6699 | 3.7429 | 4.2032 | 3.7429 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-01 | 0 | 23 | -0.6318 | 3.7898 | 4.2516 | 3.7898 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-01 | 1 | 23 | -0.4567 | 3.786 | 4.216 | 3.786 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-02 | -1 | 24 | 0.1178 | 4.3556 | 4.4935 | 4.3556 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-02 | 0 | 24 | 0.4131 | 4.2648 | 4.3648 | 4.2648 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-02 | 1 | 24 | 0.5995 | 4.2392 | 4.311 | 4.2392 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-03 | -1 | 24 | 0.0868 | 1.9818 | 2.2754 | 1.9449 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-03 | 0 | 24 | 0.3108 | 2.0082 | 2.2599 | 2.0082 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-03 | 1 | 24 | 0.6027 | 2.0596 | 2.2478 | 2.0596 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-04 | -1 | 24 | 0.5384 | 0.8155 | 1.0014 | 0.692 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-04 | 0 | 24 | 0.4922 | 0.7826 | 1.0267 | 0.692 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-04 | 1 | 24 | 0.3997 | 0.7373 | 1.0295 | 0.6334 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-05 | -1 | 24 | -0.4793 | 1.451 | 1.7751 | 1.3446 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-05 | 0 | 24 | -0.5565 | 1.476 | 1.8271 | 1.3694 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-05 | 1 | 24 | -0.5747 | 1.5316 | 1.8758 | 1.4244 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-06 | -1 | 24 | 0.5589 | 3.7974 | 4.168 | 3.7524 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-06 | 0 | 24 | 0.6545 | 3.7222 | 4.0566 | 3.7222 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-06 | 1 | 24 | 0.6773 | 3.7222 | 4.0368 | 3.7222 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-07 | -1 | 24 | -0.1448 | 0.8344 | 1.0453 | 0.6677 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-07 | 0 | 24 | -0.3139 | 0.8289 | 1.0822 | 0.6402 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-07 | 1 | 24 | -0.4751 | 0.8343 | 1.1145 | 0.6328 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-08 | -1 | 24 | -0.2336 | 1.5522 | 1.8093 | 1.5522 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-08 | 0 | 24 | 0.0283 | 1.5962 | 1.8003 | 1.5962 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-08 | 1 | 24 | 0.2571 | 1.6218 | 1.8051 | 1.6218 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-09 | -1 | 24 | 0.2007 | 0.4798 | 0.5546 | 0.0976 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-09 | 0 | 24 | -0.0329 | 0.5096 | 0.6166 | 0.1059 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-09 | 1 | 24 | -0.1349 | 0.5255 | 0.6111 | 0.0839 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-10 | -1 | 24 | -0.301 | 0.6406 | 0.9021 | 0.374 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-10 | 0 | 24 | -0.2282 | 0.6372 | 0.8648 | 0.3383 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-10 | 1 | 24 | -0.0948 | 0.6087 | 0.8164 | 0.3273 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-11 | -1 | 24 | -0.3779 | 2.2954 | 2.9592 | 2.1734 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-11 | 0 | 24 | -0.1229 | 2.263 | 2.931 | 2.2064 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-11 | 1 | 24 | 0.0355 | 2.2621 | 2.9268 | 2.2284 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-12 | -1 | 24 | 0.6358 | 1.2145 | 1.3666 | 1.2145 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-12 | 0 | 24 | 0.4927 | 1.1898 | 1.3802 | 1.1898 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-12 | 1 | 24 | 0.3955 | 1.1027 | 1.3383 | 1.1019 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-13 | -1 | 24 | -0.1195 | 0.7025 | 0.8225 | 0.0448 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-13 | 0 | 24 | 0.0609 | 0.6597 | 0.8074 | 0.0806 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-13 | 1 | 24 | 0.1349 | 0.6292 | 0.8068 | 0.1574 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-14 | -1 | 20 | 0.3135 | 2.44 | 2.7201 | 2.44 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-14 | 0 | 20 | 0.5033 | 2.4564 | 2.692 | 2.4564 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-14 | 1 | 20 | 0.5147 | 2.4103 | 2.644 | 2.4103 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-15 | -1 | 24 | 0.2607 | 2.6231 | 2.9927 | 2.6231 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-15 | 0 | 24 | 0.3998 | 2.6753 | 2.9978 | 2.6753 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-15 | 1 | 24 | 0.4759 | 2.6936 | 2.991 | 2.6936 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-16 | -1 | 24 | -0.5038 | 0.4946 | 0.6641 | -0.1627 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-16 | 0 | 24 | 0.1294 | 0.4004 | 0.4622 | -0.2313 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-16 | 1 | 24 | 0.1303 | 0.4418 | 0.5345 | -0.1471 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-17 | -1 | 24 | -0.0377 | 0.9355 | 1.0067 | 0.8695 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-17 | 0 | 24 | 0.1652 | 0.9189 | 0.9996 | 0.9189 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-17 | 1 | 24 | -0.0457 | 0.9079 | 1.0015 | 0.9079 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-18 | -1 | 24 | 0.0713 | 0.6473 | 0.8192 | 0.6461 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-18 | 0 | 24 | 0.1649 | 0.6269 | 0.7888 | 0.6131 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-18 | 1 | 24 | 0.3162 | 0.5949 | 0.7424 | 0.5949 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-19 | -1 | 24 | 0.4733 | 0.4871 | 0.5946 | 0.3056 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-19 | 0 | 24 | 0.4134 | 0.4968 | 0.6195 | 0.3165 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-19 | 1 | 24 | 0.2671 | 0.5457 | 0.6652 | 0.3166 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-20 | -1 | 24 | 0.2771 | 0.5983 | 0.7799 | 0.5479 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-20 | 0 | 24 | 0.3754 | 0.5713 | 0.7446 | 0.5288 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-20 | 1 | 24 | 0.4508 | 0.5746 | 0.7387 | 0.5434 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-21 | -1 | 24 | 0.0452 | 0.3752 | 0.479 | 0.2971 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-21 | 0 | 24 | -0.3216 | 0.4029 | 0.5373 | 0.3602 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-21 | 1 | 24 | -0.3883 | 0.3942 | 0.5289 | 0.3419 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-22 | -1 | 24 | -0.4719 | 0.3902 | 0.5627 | 0.368 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-22 | 0 | 24 | -0.5916 | 0.3866 | 0.5604 | 0.3598 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-22 | 1 | 24 | -0.5687 | 0.4171 | 0.5639 | 0.3707 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-23 | -1 | 24 | 0.1533 | 0.6642 | 0.7553 | 0.6627 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-23 | 0 | 24 | 0.0989 | 0.6361 | 0.7366 | 0.6353 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-23 | 1 | 24 | 0.2282 | 0.6426 | 0.7314 | 0.6426 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-24 | -1 | 24 | 0.1899 | 0.1565 | 0.2037 | 0.0385 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-24 | 0 | 24 | 0.0821 | 0.1583 | 0.2054 | 0.0577 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-24 | 1 | 24 | 0.1924 | 0.1401 | 0.1876 | 0.043 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-25 | -1 | 24 | -0.4562 | 0.3743 | 0.4824 | 0.2812 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-25 | 0 | 24 | -0.453 | 0.3721 | 0.4744 | 0.2703 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-25 | 1 | 24 | -0.168 | 0.3544 | 0.4441 | 0.2557 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-26 | -1 | 24 | -0.3412 | 3.3871 | 4.698 | 3.3871 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-26 | 0 | 24 | -0.2351 | 3.3844 | 4.6791 | 3.3844 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-26 | 1 | 24 | -0.0252 | 3.4282 | 4.6778 | 3.4282 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-27 | -1 | 24 | -0.138 | 0.5765 | 0.7005 | 0.2766 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-27 | 0 | 24 | -0.35 | 0.5829 | 0.7504 | 0.2492 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-27 | 1 | 24 | -0.3124 | 0.5476 | 0.6993 | 0.2163 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-28 | -1 | 24 | -0.1709 | 0.5216 | 0.6139 | 0.4471 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-28 | 0 | 24 | -0.0812 | 0.4977 | 0.5929 | 0.4936 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-28 | 1 | 24 | 0.0318 | 0.49 | 0.5839 | 0.49 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-29 | -1 | 24 | -0.3093 | 0.6103 | 0.8012 | 0.5585 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-29 | 0 | 24 | -0.4754 | 0.6198 | 0.8178 | 0.5557 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-29 | 1 | 24 | -0.4135 | 0.6506 | 0.8358 | 0.5813 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-30 | -1 | 24 | -0.4271 | 0.8244 | 1.0333 | 0.3378 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-30 | 0 | 24 | -0.3735 | 0.8617 | 1.0365 | 0.2584 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-30 | 1 | 24 | -0.2631 | 0.8289 | 0.9799 | 0.2402 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-31 | -1 | 23 | -0.2465 | 0.4312 | 0.6037 | 0.0945 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-31 | 0 | 23 | -0.1779 | 0.4016 | 0.4965 | 0.183 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-31 | 1 | 23 | -0.1585 | 0.4126 | 0.5214 | 0.2078 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_december2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_december2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_december2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_december2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_december2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_december2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_december2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_december2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_december2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_december2023_conflict_register.csv)
