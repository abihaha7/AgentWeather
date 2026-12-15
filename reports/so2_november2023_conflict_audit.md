# November 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-11-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 720 | 720 | 720 | 720 | 720 | 720 | 718 | 718 | 718 | 99.7222 | 2 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 712 | 0.2081 | 1.4312 | 1.9535 | 1.2739 |
| 0 | 712 | 0.2693 | 1.4315 | 1.9234 | 1.276 |
| 1 | 712 | 0.3048 | 1.4321 | 1.9064 | 1.2787 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-11-16T09:00:00+00:00 | 7665 | 16-11-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-11-25T16:00:00+00:00 | 7888 | 25-11-2023 | 17:00 | (blank) |  | (blank) | (blank) |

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
| 2023-11-01 | -1 | 23 | 0.5606 | 0.4669 | 0.6066 | -0.3943 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-01 | 0 | 23 | 0.5557 | 0.5518 | 0.7231 | -0.5152 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-01 | 1 | 23 | 0.6781 | 0.5847 | 0.7021 | -0.4959 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-02 | -1 | 24 | 0.449 | 0.6978 | 0.9037 | -0.2227 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-02 | 0 | 24 | 0.3755 | 0.7337 | 0.8966 | -0.1032 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-02 | 1 | 24 | 0.1065 | 0.8432 | 1.0425 | -0.1291 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-03 | -1 | 24 | -0.0779 | 1.3801 | 1.6626 | 1.3801 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-03 | 0 | 24 | -0.1006 | 1.3774 | 1.6621 | 1.3774 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-03 | 1 | 24 | 0.0506 | 1.3885 | 1.6553 | 1.3885 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-04 | -1 | 24 | 0.2307 | 0.9102 | 1.0275 | 0.1689 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-04 | 0 | 24 | 0.2147 | 0.9026 | 0.9951 | 0.0773 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-04 | 1 | 24 | 0.2373 | 0.8356 | 0.9807 | -0.0448 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-05 | -1 | 24 | 0.3617 | 0.7671 | 0.9386 | 0.142 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-05 | 0 | 24 | 0.4954 | 0.7062 | 0.8854 | 0.2309 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-05 | 1 | 24 | 0.5314 | 0.6537 | 0.8297 | 0.3012 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-06 | -1 | 24 | -0.2103 | 0.8812 | 1.0988 | 0.7575 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-06 | 0 | 24 | -0.2613 | 0.8927 | 1.1236 | 0.7658 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-06 | 1 | 24 | -0.1567 | 0.8768 | 1.1139 | 0.8028 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-07 | -1 | 24 | -0.5465 | 1.4433 | 1.6435 | 1.4433 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-07 | 0 | 24 | -0.6107 | 1.4405 | 1.6445 | 1.4405 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-07 | 1 | 24 | -0.4533 | 1.4701 | 1.6614 | 1.4701 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-08 | -1 | 24 | 0.517 | 1.0913 | 1.472 | 0.9912 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-08 | 0 | 24 | 0.5515 | 1.0552 | 1.4252 | 0.9386 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-08 | 1 | 24 | 0.3839 | 1.0658 | 1.4865 | 0.9312 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-09 | -1 | 24 | -0.3413 | 1.0136 | 1.2794 | 0.9928 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-09 | 0 | 24 | -0.5135 | 1.0446 | 1.31 | 1.0178 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-09 | 1 | 24 | -0.4668 | 1.0099 | 1.2736 | 0.9735 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-10 | -1 | 24 | -0.1675 | 1.2387 | 1.6107 | 1.0317 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-10 | 0 | 24 | -0.0465 | 1.2438 | 1.5765 | 1.0428 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-10 | 1 | 24 | 0.09 | 1.283 | 1.5684 | 1.0908 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-11 | -1 | 24 | 0.6133 | 2.4272 | 2.9063 | 2.4272 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-11 | 0 | 24 | 0.6747 | 2.3248 | 2.7589 | 2.3248 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-11 | 1 | 24 | 0.6768 | 2.2038 | 2.6203 | 2.1921 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-12 | -1 | 24 | -0.073 | 1.6993 | 2.037 | 1.571 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-12 | 0 | 24 | 0.1059 | 1.7421 | 2.0252 | 1.6817 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-12 | 1 | 24 | 0.341 | 1.8218 | 2.0397 | 1.8218 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-13 | -1 | 24 | -0.4939 | 0.498 | 0.6438 | 0.1461 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-13 | 0 | 24 | -0.6233 | 0.5008 | 0.6724 | 0.1489 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-13 | 1 | 24 | -0.5911 | 0.4841 | 0.6456 | 0.1342 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-14 | -1 | 24 | -0.0224 | 0.7655 | 0.9878 | 0.7655 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-14 | 0 | 24 | -0.1066 | 0.7804 | 1.0134 | 0.7794 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-14 | 1 | 24 | -0.0185 | 0.7657 | 0.9924 | 0.7646 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-15 | -1 | 24 | -0.1569 | 1.4041 | 1.5737 | 1.4041 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-15 | 0 | 24 | -0.2557 | 1.393 | 1.5672 | 1.393 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-15 | 1 | 24 | -0.0983 | 1.4041 | 1.5643 | 1.4041 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-16 | -1 | 21 | -0.2694 | 2.6576 | 3.0549 | 2.575 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-16 | 0 | 21 | -0.0242 | 2.6867 | 2.9866 | 2.6318 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-16 | 1 | 21 | 0.1932 | 2.6928 | 2.9335 | 2.6928 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-17 | -1 | 24 | -0.0736 | 2.2691 | 2.5224 | 2.2691 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-17 | 0 | 24 | 0.142 | 2.2664 | 2.4872 | 2.2664 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-17 | 1 | 24 | 0.1198 | 2.3068 | 2.5316 | 2.3068 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-18 | -1 | 24 | -0.0914 | 0.3533 | 0.6286 | 0.1464 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-18 | 0 | 24 | -0.3688 | 0.3766 | 0.6972 | 0.1299 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-18 | 1 | 24 | -0.4339 | 0.3897 | 0.6759 | 0.1005 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-19 | -1 | 24 | -0.4423 | 0.2292 | 0.2662 | 0.032 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-19 | 0 | 24 | -0.586 | 0.2323 | 0.279 | 0.0651 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-19 | 1 | 24 | -0.4237 | 0.2281 | 0.2668 | 0.0725 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-20 | -1 | 24 | 0.357 | 1.4979 | 1.9591 | 1.4979 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-20 | 0 | 24 | 0.4484 | 1.498 | 1.9411 | 1.498 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-20 | 1 | 24 | 0.3984 | 1.4428 | 1.9001 | 1.4428 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-21 | -1 | 24 | -0.6937 | 0.8151 | 1.164 | 0.6879 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-21 | 0 | 24 | -0.6584 | 0.7963 | 1.1663 | 0.6934 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-21 | 1 | 24 | -0.6435 | 0.8159 | 1.1836 | 0.7523 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-22 | -1 | 24 | 0.1206 | 2.4001 | 2.8341 | 2.4001 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-22 | 0 | 24 | 0.2446 | 2.3615 | 2.7708 | 2.3615 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-22 | 1 | 24 | 0.3677 | 2.3578 | 2.7403 | 2.3578 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-23 | -1 | 24 | -0.1203 | 0.7038 | 0.8617 | 0.7038 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-23 | 0 | 24 | -0.1152 | 0.7039 | 0.8611 | 0.7039 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-23 | 1 | 24 | -0.0553 | 0.7002 | 0.8498 | 0.7002 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-24 | -1 | 24 | -0.0882 | 1.2947 | 1.6186 | 1.2947 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-24 | 0 | 24 | -0.0709 | 1.3195 | 1.6332 | 1.3195 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-24 | 1 | 24 | -0.0906 | 1.3305 | 1.646 | 1.3305 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-25 | -1 | 21 | 0.4615 | 2.5174 | 2.7102 | 2.5174 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-25 | 0 | 21 | 0.6393 | 2.4733 | 2.6344 | 2.4733 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-25 | 1 | 21 | 0.6482 | 2.4555 | 2.6179 | 2.4555 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-26 | -1 | 24 | -0.4747 | 3.4104 | 4.0458 | 3.4104 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-26 | 0 | 24 | -0.2756 | 3.4159 | 4.0176 | 3.4159 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-26 | 1 | 24 | 0.0921 | 3.4453 | 3.9879 | 3.4453 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-27 | -1 | 24 | 0.2633 | 0.7699 | 0.9421 | 0.7529 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-27 | 0 | 24 | 0.443 | 0.7976 | 0.9367 | 0.7942 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-27 | 1 | 24 | 0.5413 | 0.7759 | 0.8915 | 0.7759 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-28 | -1 | 24 | 0.7623 | 2.2442 | 2.4321 | 2.2442 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-28 | 0 | 24 | 0.7597 | 2.2056 | 2.3966 | 2.2056 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-28 | 1 | 24 | 0.6142 | 2.1726 | 2.3943 | 2.1726 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-29 | -1 | 24 | 0.4474 | 3.1674 | 3.6702 | 3.1674 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-29 | 0 | 24 | 0.7062 | 3.1151 | 3.4626 | 3.1151 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-29 | 1 | 24 | 0.849 | 3.1151 | 3.3697 | 3.1151 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-30 | -1 | 23 | -0.2101 | 2.2012 | 2.4869 | 2.2012 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-30 | 0 | 23 | -0.437 | 2.2931 | 2.5978 | 2.2931 | supplementary common-record diagnostic; not official daily validation |
| 2023-11-30 | 1 | 23 | -0.217 | 2.3304 | 2.6045 | 2.3304 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_november2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_november2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_november2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_november2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_november2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_november2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_november2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_november2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_november2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_november2023_conflict_register.csv)
