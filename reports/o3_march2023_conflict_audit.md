# March 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-3-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 744 | 744 | 744 | 744 | 744 | 744 | 744 | 744 | 744 | 100.0 | 0 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 742 | 0.7649 | 10.0994 | 13.5982 | 0.3971 |
| 0 | 742 | 0.7688 | 10.0136 | 13.4931 | 0.4187 |
| 1 | 742 | 0.7302 | 10.9696 | 14.5271 | 0.4444 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

No raw AURN rows were found at the unmatched CAMS timestamps.

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 31 |
| PASS | 17 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-03-01 | -1 | 23 | 0.3063 | 11.1298 | 13.0868 | -2.973 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-01 | 0 | 23 | 0.089 | 12.1856 | 14.7505 | -3.0374 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-01 | 1 | 23 | -0.198 | 13.4086 | 16.6396 | -3.0084 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-02 | -1 | 24 | 0.7105 | 8.2983 | 9.789 | 3.6084 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-02 | 0 | 24 | 0.8311 | 6.8708 | 8.0806 | 3.9909 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-02 | 1 | 24 | 0.7545 | 7.4562 | 9.2033 | 3.7248 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-03 | -1 | 24 | 0.4186 | 9.799 | 12.782 | 6.1402 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-03 | 0 | 24 | 0.2596 | 11.6699 | 14.1022 | 5.5165 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-03 | 1 | 24 | -0.0174 | 13.6715 | 16.5921 | 5.0342 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-04 | -1 | 24 | 0.4594 | 13.4084 | 15.9621 | 4.4257 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-04 | 0 | 24 | 0.4609 | 13.8036 | 16.5122 | 5.7873 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-04 | 1 | 24 | 0.4817 | 13.882 | 16.8289 | 7.4698 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-05 | -1 | 24 | 0.6981 | 14.308 | 16.741 | -3.9624 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-05 | 0 | 24 | 0.7295 | 13.7209 | 16.5407 | -4.1703 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-05 | 1 | 24 | 0.6449 | 15.2191 | 17.4592 | -4.1842 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-06 | -1 | 24 | 0.8287 | 12.4965 | 13.8129 | -8.588 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-06 | 0 | 24 | 0.8431 | 12.5363 | 14.0014 | -9.3759 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-06 | 1 | 24 | 0.8004 | 13.6119 | 14.9946 | -10.2324 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-07 | -1 | 24 | 0.5299 | 15.4488 | 16.6423 | -3.2753 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-07 | 0 | 24 | 0.5445 | 14.9191 | 16.2871 | -1.5561 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-07 | 1 | 24 | 0.5251 | 14.8641 | 16.7841 | 0.4895 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-08 | -1 | 24 | 0.7791 | 16.2845 | 18.3366 | 15.4071 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-08 | 0 | 24 | 0.8759 | 15.0155 | 16.8341 | 14.8105 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-08 | 1 | 24 | 0.92 | 14.1378 | 15.8237 | 13.7988 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-09 | -1 | 24 | 0.2461 | 17.9025 | 21.1435 | 0.6968 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-09 | 0 | 24 | 0.4658 | 15.1795 | 18.0749 | -0.2158 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-09 | 1 | 24 | 0.4732 | 14.6961 | 18.0404 | -1.0307 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-10 | -1 | 24 | 0.7537 | 17.5221 | 19.8191 | 8.8438 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-10 | 0 | 24 | 0.7811 | 15.9761 | 19.7486 | 10.0245 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-10 | 1 | 24 | 0.688 | 18.0441 | 21.932 | 11.0418 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-11 | -1 | 24 | 0.9667 | 8.2157 | 10.3879 | -7.0061 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-11 | 0 | 24 | 0.9475 | 8.6082 | 11.994 | -7.3824 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-11 | 1 | 24 | 0.8733 | 10.6255 | 16.2471 | -7.8065 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-12 | -1 | 24 | 0.9619 | 4.4057 | 5.5476 | 4.2354 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-12 | 0 | 24 | 0.9727 | 3.8218 | 4.5619 | 3.5556 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-12 | 1 | 24 | 0.8958 | 4.9629 | 6.2354 | 2.9985 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-13 | -1 | 24 | 0.9635 | 4.5794 | 5.1277 | 3.0079 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-13 | 0 | 24 | 0.9268 | 5.0665 | 6.0335 | 1.5465 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-13 | 1 | 24 | 0.8684 | 6.3345 | 7.7028 | 0.2271 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-14 | -1 | 24 | 0.252 | 19.3558 | 22.9908 | 19.2102 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-14 | 0 | 24 | 0.4581 | 21.0312 | 23.4006 | 21.0312 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-14 | 1 | 24 | 0.637 | 23.038 | 24.4627 | 23.038 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-15 | -1 | 24 | 0.9403 | 5.0328 | 7.2567 | -1.025 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-15 | 0 | 24 | 0.8714 | 8.018 | 9.957 | -2.106 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-15 | 1 | 24 | 0.6938 | 11.1189 | 14.8544 | -3.4448 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-16 | -1 | 24 | 0.8365 | 5.9723 | 8.1617 | -3.91 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-16 | 0 | 24 | 0.8559 | 5.8059 | 7.7787 | -3.5878 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-16 | 1 | 24 | 0.7233 | 7.1055 | 9.038 | -3.416 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-17 | -1 | 24 | 0.675 | 9.2666 | 11.0863 | -4.4263 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-17 | 0 | 24 | 0.783 | 6.9056 | 9.4712 | -4.4596 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-17 | 1 | 24 | 0.7322 | 8.0827 | 10.1686 | -4.2489 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-18 | -1 | 24 | 0.0769 | 13.025 | 16.7636 | -11.4661 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-18 | 0 | 24 | 0.345 | 12.0384 | 15.2547 | -10.9797 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-18 | 1 | 24 | 0.4022 | 12.1829 | 14.9553 | -10.9769 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-19 | -1 | 24 | 0.2946 | 16.2664 | 17.5492 | 3.6835 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-19 | 0 | 24 | 0.1771 | 17.1046 | 18.0502 | 3.1638 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-19 | 1 | 24 | 0.1226 | 16.9646 | 18.3276 | 3.1915 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-20 | -1 | 24 | 0.6597 | 4.651 | 5.7888 | -2.4792 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-20 | 0 | 24 | 0.6781 | 4.5256 | 5.805 | -2.7515 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-20 | 1 | 24 | 0.4428 | 5.8351 | 7.2894 | -3.2892 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-21 | -1 | 24 | 0.9005 | 3.6293 | 4.2146 | 2.2798 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-21 | 0 | 24 | 0.9255 | 3.1256 | 3.5746 | 1.6229 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-21 | 1 | 24 | 0.826 | 3.7074 | 4.3963 | 1.038 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-22 | -1 | 24 | 0.807 | 2.8563 | 3.6076 | -1.64 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-22 | 0 | 24 | 0.6785 | 3.6686 | 4.5983 | -1.8894 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-22 | 1 | 24 | 0.3556 | 5.3914 | 6.474 | -2.2248 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-23 | -1 | 24 | 0.8843 | 3.2161 | 4.0398 | -1.6078 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-23 | 0 | 24 | 0.7193 | 4.5491 | 5.7837 | -1.5371 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-23 | 1 | 24 | 0.3938 | 6.4317 | 8.1553 | -1.3542 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-24 | -1 | 24 | 0.619 | 4.1281 | 5.778 | 3.1989 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-24 | 0 | 24 | 0.4418 | 5.1362 | 6.524 | 3.4546 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-24 | 1 | 24 | 0.0495 | 6.3328 | 7.8428 | 3.7179 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-25 | -1 | 24 | 0.5825 | 7.3472 | 10.5339 | 0.1526 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-25 | 0 | 24 | 0.4801 | 8.977 | 11.3966 | 0.5643 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-25 | 1 | 24 | 0.454 | 9.8072 | 11.7825 | 1.3764 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-26 | -1 | 24 | -0.3467 | 17.868 | 21.4123 | -1.3984 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-26 | 0 | 24 | -0.26 | 17.0943 | 20.8386 | -0.912 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-26 | 1 | 24 | -0.1647 | 17.7658 | 20.2392 | -1.0617 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-27 | -1 | 24 | 0.5209 | 17.8659 | 23.6346 | -9.7167 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-27 | 0 | 24 | 0.5229 | 16.5732 | 23.8504 | -10.2676 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-27 | 1 | 24 | 0.3865 | 18.0375 | 25.6335 | -10.9689 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-28 | -1 | 24 | 0.4297 | 9.574 | 12.3836 | -0.6329 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-28 | 0 | 24 | 0.4245 | 8.8041 | 12.4736 | -0.0737 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-28 | 1 | 24 | 0.2875 | 9.0743 | 13.7422 | 0.8493 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-29 | -1 | 24 | 0.5458 | 8.7388 | 10.1999 | 3.2967 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-29 | 0 | 24 | 0.6905 | 7.5987 | 8.8265 | 2.2364 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-29 | 1 | 24 | 0.6972 | 7.3601 | 9.2794 | 1.0667 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-30 | -1 | 24 | 0.3855 | 4.8531 | 5.9269 | -0.2907 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-30 | 0 | 24 | 0.2226 | 5.5328 | 6.633 | -0.195 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-30 | 1 | 24 | -0.0118 | 6.4054 | 7.6667 | -0.3281 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-31 | -1 | 23 | 0.9217 | 5.4874 | 7.5986 | -1.7081 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-31 | 0 | 23 | 0.9606 | 4.4155 | 6.285 | 0.0099 | supplementary common-record diagnostic; not official daily validation |
| 2023-03-31 | 1 | 23 | 0.9685 | 4.3277 | 6.4782 | 2.2197 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_march2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_march2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_march2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_march2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_march2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_march2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_march2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_march2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_march2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_march2023_conflict_register.csv)
