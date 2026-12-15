# April 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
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
| -1 | 708 | 0.2542 | 1.4486 | 1.9223 | 1.3855 |
| 0 | 708 | 0.2728 | 1.4545 | 1.9173 | 1.3884 |
| 1 | 708 | 0.2484 | 1.4579 | 1.9278 | 1.3904 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-04-17T01:00:00+00:00 | 2545 | 17-04-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-04-18T01:00:00+00:00 | 2569 | 18-04-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-04-19T14:00:00+00:00 | 2606 | 19-04-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-04-19T15:00:00+00:00 | 2607 | 19-04-2023 | 16:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 46 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-04-01 | -1 | 23 | 0.1215 | 0.4651 | 0.5817 | 0.1015 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-01 | 0 | 23 | 0.1386 | 0.4733 | 0.6232 | 0.1838 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-01 | 1 | 23 | 0.0623 | 0.4659 | 0.635 | 0.2297 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-02 | -1 | 24 | -0.5687 | 0.8026 | 1.0072 | 0.7563 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-02 | 0 | 24 | -0.5907 | 0.7948 | 1.0001 | 0.748 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-02 | 1 | 24 | -0.4651 | 0.8057 | 0.9988 | 0.781 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-03 | -1 | 24 | 0.2968 | 1.6764 | 1.8904 | 1.6764 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-03 | 0 | 24 | 0.5218 | 1.6682 | 1.8545 | 1.6682 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-03 | 1 | 24 | 0.4588 | 1.6719 | 1.8654 | 1.6719 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-04 | -1 | 24 | 0.6295 | 2.2274 | 2.5565 | 2.2132 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-04 | 0 | 24 | 0.459 | 2.3673 | 2.677 | 2.1994 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-04 | 1 | 24 | 0.2317 | 2.5386 | 2.837 | 2.1921 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-05 | -1 | 24 | -0.16 | 2.6014 | 3.1112 | 2.6014 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-05 | 0 | 24 | -0.05 | 2.6316 | 3.1218 | 2.6316 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-05 | 1 | 24 | 0.047 | 2.6463 | 3.1192 | 2.6463 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-06 | -1 | 24 | 0.0113 | 1.0843 | 1.2177 | 1.0843 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-06 | 0 | 24 | -0.0554 | 1.0706 | 1.2095 | 1.0706 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-06 | 1 | 24 | -0.0164 | 1.0303 | 1.1672 | 1.0303 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-07 | -1 | 24 | 0.01 | 1.9944 | 2.7297 | 1.9944 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-07 | 0 | 24 | 0.3547 | 1.9752 | 2.651 | 1.9752 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-07 | 1 | 24 | 0.5039 | 1.9825 | 2.6291 | 1.9825 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-08 | -1 | 24 | 0.5867 | 2.8937 | 3.4194 | 2.8937 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-08 | 0 | 24 | 0.633 | 2.8992 | 3.4134 | 2.8992 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-08 | 1 | 24 | 0.4901 | 2.9212 | 3.4601 | 2.9212 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-09 | -1 | 24 | 0.2473 | 1.6999 | 1.8109 | 1.6999 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-09 | 0 | 24 | 0.0456 | 1.6889 | 1.8301 | 1.6889 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-09 | 1 | 24 | -0.0879 | 1.6815 | 1.8404 | 1.6815 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-10 | -1 | 24 | -0.5514 | 0.5184 | 0.6582 | 0.2405 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-10 | 0 | 24 | -0.8201 | 0.535 | 0.7051 | 0.2433 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-10 | 1 | 24 | -0.8173 | 0.5235 | 0.6997 | 0.2396 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-11 | -1 | 24 | -0.6732 | 0.7352 | 0.9087 | 0.3245 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-11 | 0 | 24 | -0.5949 | 0.7751 | 0.9133 | 0.2915 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-11 | 1 | 24 | -0.4636 | 0.7828 | 0.8992 | 0.3098 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-12 | -1 | 24 | -0.1998 | 0.6443 | 0.809 | 0.4601 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-12 | 0 | 24 | -0.1222 | 0.6558 | 0.787 | 0.5095 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-12 | 1 | 24 | -0.1152 | 0.6306 | 0.7543 | 0.4546 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-13 | -1 | 24 | 0.0256 | 0.7759 | 1.0053 | 0.7309 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-13 | 0 | 24 | -0.01 | 0.7611 | 1.0086 | 0.7281 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-13 | 1 | 24 | -0.0336 | 0.7869 | 1.0407 | 0.7684 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-14 | -1 | 24 | -0.1647 | 1.6827 | 1.826 | 1.6827 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-14 | 0 | 24 | 0.0171 | 1.7047 | 1.8375 | 1.7047 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-14 | 1 | 24 | -0.1143 | 1.6587 | 1.8209 | 1.6571 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-15 | -1 | 24 | -0.6405 | 1.3607 | 2.2225 | 1.2477 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-15 | 0 | 24 | -0.7036 | 1.3512 | 2.2295 | 1.2422 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-15 | 1 | 24 | -0.6899 | 1.3747 | 2.249 | 1.2935 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-16 | -1 | 24 | 0.204 | 3.8414 | 4.1048 | 3.8414 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-16 | 0 | 24 | 0.2243 | 3.8441 | 4.1055 | 3.8441 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-16 | 1 | 24 | 0.2568 | 3.8368 | 4.0956 | 3.8368 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-17 | -1 | 21 | 0.5665 | 2.0593 | 2.729 | 2.0593 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-17 | 0 | 21 | 0.8136 | 2.1221 | 2.6345 | 2.1221 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-17 | 1 | 21 | 0.9042 | 2.1534 | 2.5991 | 2.1534 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-18 | -1 | 21 | 0.3568 | 0.8734 | 0.9485 | 0.8734 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-18 | 0 | 21 | 0.6747 | 0.8452 | 0.893 | 0.8452 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-18 | 1 | 21 | 0.7364 | 0.8169 | 0.8616 | 0.8169 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-19 | -1 | 20 | 0.5921 | 0.7209 | 0.8086 | 0.7209 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-19 | 0 | 20 | 0.735 | 0.7308 | 0.7901 | 0.7308 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-19 | 1 | 20 | 0.7115 | 0.7615 | 0.8281 | 0.7615 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-20 | -1 | 24 | -0.3032 | 0.7312 | 0.8499 | 0.5157 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-20 | 0 | 24 | -0.1956 | 0.7055 | 0.8026 | 0.48 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-20 | 1 | 24 | -0.1712 | 0.7 | 0.7974 | 0.48 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-21 | -1 | 24 | 0.6606 | 1.5864 | 1.8854 | 1.5824 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-21 | 0 | 24 | 0.7014 | 1.5824 | 1.8735 | 1.5824 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-21 | 1 | 24 | 0.4507 | 1.5861 | 1.9479 | 1.5861 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-22 | -1 | 24 | 0.732 | 1.9316 | 2.3247 | 1.9316 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-22 | 0 | 24 | 0.7763 | 1.9645 | 2.3279 | 1.9645 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-22 | 1 | 24 | 0.814 | 1.9463 | 2.2992 | 1.9463 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-23 | -1 | 24 | 0.2566 | 0.7105 | 0.8217 | 0.7105 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-23 | 0 | 24 | 0.0225 | 0.7256 | 0.8599 | 0.7215 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-23 | 1 | 24 | -0.0146 | 0.7045 | 0.8509 | 0.6959 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-24 | -1 | 24 | 0.4565 | 0.8759 | 0.9188 | 0.8759 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-24 | 0 | 24 | 0.5425 | 0.8814 | 0.9188 | 0.8814 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-24 | 1 | 24 | 0.6577 | 0.907 | 0.9338 | 0.907 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-25 | -1 | 24 | 0.0483 | 1.5973 | 1.8009 | 1.5973 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-25 | 0 | 24 | -0.0284 | 1.5918 | 1.807 | 1.5918 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-25 | 1 | 24 | -0.1208 | 1.6305 | 1.842 | 1.6101 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-26 | -1 | 24 | 0.4578 | 1.8258 | 1.9464 | 1.8258 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-26 | 0 | 24 | 0.5683 | 1.7984 | 1.8969 | 1.7984 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-26 | 1 | 24 | 0.3261 | 1.74 | 1.8922 | 1.74 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-27 | -1 | 24 | 0.5696 | 1.8634 | 1.9513 | 1.8634 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-27 | 0 | 24 | 0.7038 | 1.8908 | 1.9579 | 1.8908 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-27 | 1 | 24 | 0.6742 | 1.909 | 1.981 | 1.909 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-28 | -1 | 24 | -0.6782 | 0.6981 | 1.054 | 0.4958 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-28 | 0 | 24 | -0.6158 | 0.6525 | 1.027 | 0.4876 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-28 | 1 | 24 | -0.3295 | 0.5888 | 0.9607 | 0.4803 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-29 | -1 | 24 | 0.2481 | 1.559 | 1.6877 | 1.559 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-29 | 0 | 24 | 0.3765 | 1.5563 | 1.6703 | 1.5563 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-29 | 1 | 24 | 0.5756 | 1.5782 | 1.6684 | 1.5782 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-30 | -1 | 23 | 0.5706 | 1.2562 | 1.4739 | 1.2562 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-30 | 0 | 23 | 0.4928 | 1.2276 | 1.4683 | 1.2276 | supplementary common-record diagnostic; not official daily validation |
| 2023-04-30 | 1 | 23 | 0.2268 | 1.2153 | 1.5179 | 1.2153 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_april2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_april2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_april2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_april2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_april2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_april2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_april2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_april2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_april2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_april2023_conflict_register.csv)
