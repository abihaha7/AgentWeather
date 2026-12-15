# January 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-1-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 744 | 744 | 744 | 744 | 744 | 744 | 735 | 735 | 735 | 98.7903 | 9 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 729 | 0.0235 | 2.2553 | 4.7283 | 1.348 |
| 0 | 729 | 0.0343 | 2.2412 | 4.7067 | 1.3518 |
| 1 | 729 | 0.0375 | 2.247 | 4.7009 | 1.3568 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-04T12:00:00+00:00 | 84 | 04-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-25T07:00:00+00:00 | 583 | 25-01-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-01-25T08:00:00+00:00 | 584 | 25-01-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-01-25T09:00:00+00:00 | 585 | 25-01-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-01-25T10:00:00+00:00 | 586 | 25-01-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-01-25T11:00:00+00:00 | 587 | 25-01-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-01-25T12:00:00+00:00 | 588 | 25-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-25T13:00:00+00:00 | 589 | 25-01-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-01-25T14:00:00+00:00 | 590 | 25-01-2023 | 15:00 | (blank) |  | (blank) | (blank) |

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
| 2023-01-01 | -1 | 23 | 0.2766 | 0.4705 | 0.5792 | 0.1074 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-01 | 0 | 23 | 0.392 | 0.4398 | 0.5461 | 0.1103 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-01 | 1 | 23 | 0.4257 | 0.4286 | 0.5287 | 0.0484 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-02 | -1 | 24 | -0.8565 | 2.1815 | 3.0148 | 2.1644 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-02 | 0 | 24 | -0.7325 | 2.2303 | 2.9913 | 2.181 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-02 | 1 | 24 | -0.2092 | 2.1587 | 2.8556 | 2.1587 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-03 | -1 | 24 | -0.4687 | 1.3997 | 1.527 | -0.5231 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-03 | 0 | 24 | -0.18 | 1.3262 | 1.4051 | -0.5872 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-03 | 1 | 24 | -0.1506 | 1.275 | 1.4074 | -0.4982 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-04 | -1 | 21 | -0.1155 | 0.3704 | 0.5574 | -0.0271 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-04 | 0 | 21 | -0.0332 | 0.2614 | 0.3321 | 0.1065 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-04 | 1 | 21 | -0.0009 | 0.2573 | 0.3259 | 0.0853 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-05 | -1 | 24 | -0.0964 | 0.5547 | 0.874 | 0.3845 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-05 | 0 | 24 | 0.0831 | 0.5277 | 0.8127 | 0.3401 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-05 | 1 | 24 | 0.333 | 0.4897 | 0.7492 | 0.3586 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-06 | -1 | 24 | -0.4643 | 0.973 | 1.323 | 0.8345 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-06 | 0 | 24 | -0.3299 | 0.9221 | 1.2847 | 0.8568 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-06 | 1 | 24 | -0.1513 | 0.8988 | 1.2647 | 0.868 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-07 | -1 | 24 | 0.3469 | 0.3238 | 0.4128 | 0.0798 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-07 | 0 | 24 | 0.5453 | 0.2943 | 0.3691 | 0.0661 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-07 | 1 | 24 | 0.5249 | 0.3015 | 0.3602 | 0.0403 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-08 | -1 | 24 | 0.3944 | 0.4108 | 0.5046 | 0.1069 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-08 | 0 | 24 | 0.5102 | 0.3883 | 0.4645 | 0.1014 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-08 | 1 | 24 | 0.4903 | 0.3973 | 0.4682 | 0.0684 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-09 | -1 | 24 | -0.4268 | 0.879 | 1.1577 | 0.6166 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-09 | 0 | 24 | -0.3368 | 0.9009 | 1.1883 | 0.6692 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-09 | 1 | 24 | -0.2256 | 0.9058 | 1.1725 | 0.7024 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-10 | -1 | 24 | -0.7023 | 0.9463 | 1.0412 | 0.0937 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-10 | 0 | 24 | -0.6889 | 0.9576 | 1.0108 | 0.0331 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-10 | 1 | 24 | -0.7333 | 0.9954 | 1.0363 | -0.0145 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-11 | -1 | 24 | -0.1794 | 1.5579 | 2.6904 | -1.381 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-11 | 0 | 24 | -0.0316 | 1.5298 | 2.6524 | -1.3836 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-11 | 1 | 24 | 0.2206 | 1.4622 | 2.5783 | -1.3066 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-12 | -1 | 24 | -0.094 | 0.4145 | 0.492 | 0.0914 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-12 | 0 | 24 | -0.0424 | 0.389 | 0.4288 | 0.1327 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-12 | 1 | 24 | 0.2166 | 0.3467 | 0.3972 | 0.0742 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-13 | -1 | 24 | -0.0933 | 1.23 | 2.1896 | 0.0003 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-13 | 0 | 24 | -0.069 | 1.2162 | 2.1819 | 0.0196 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-13 | 1 | 24 | -0.0364 | 1.2109 | 2.1751 | 0.0817 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-14 | -1 | 24 | 0.5947 | 0.3469 | 0.4587 | -0.0097 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-14 | 0 | 24 | 0.4128 | 0.4197 | 0.5475 | -0.0534 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-14 | 1 | 24 | 0.297 | 0.4662 | 0.5878 | -0.068 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-15 | -1 | 24 | -0.0887 | 6.4758 | 16.8505 | -5.535 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-15 | 0 | 24 | -0.0944 | 6.5183 | 16.8559 | -5.5677 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-15 | 1 | 24 | -0.0953 | 6.5415 | 16.8555 | -5.6367 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-16 | -1 | 24 | -0.6039 | 1.9684 | 2.7689 | 1.6983 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-16 | 0 | 24 | -0.5782 | 2.0197 | 2.8227 | 1.7803 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-16 | 1 | 24 | -0.5228 | 2.067 | 2.8428 | 1.8494 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-17 | -1 | 24 | -0.4593 | 6.6876 | 7.6572 | 6.6876 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-17 | 0 | 24 | -0.3502 | 6.6522 | 7.5766 | 6.6522 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-17 | 1 | 24 | -0.2266 | 6.5761 | 7.4625 | 6.5761 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-18 | -1 | 24 | -0.0333 | 2.5736 | 2.8102 | 2.5736 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-18 | 0 | 24 | 0.2866 | 2.6063 | 2.7786 | 2.6063 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-18 | 1 | 24 | 0.4363 | 2.6752 | 2.8087 | 2.6752 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-19 | -1 | 24 | 0.0092 | 3.8084 | 4.4109 | 3.8084 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-19 | 0 | 24 | 0.2123 | 3.8166 | 4.3556 | 3.8166 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-19 | 1 | 24 | 0.4797 | 3.8058 | 4.2608 | 3.8058 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-20 | -1 | 24 | -0.0987 | 3.4529 | 10.4561 | -1.676 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-20 | 0 | 24 | -0.0517 | 3.248 | 10.4044 | -1.7735 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-20 | 1 | 24 | -0.0275 | 3.2721 | 10.3798 | -1.8131 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-21 | -1 | 24 | 0.1709 | 2.8542 | 3.516 | 2.6827 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-21 | 0 | 24 | 0.4043 | 2.8096 | 3.349 | 2.672 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-21 | 1 | 24 | 0.5037 | 2.7522 | 3.2668 | 2.6578 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-22 | -1 | 24 | 0.0855 | 6.8711 | 7.5657 | 6.8711 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-22 | 0 | 24 | 0.1034 | 6.8632 | 7.5468 | 6.8632 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-22 | 1 | 24 | 0.0351 | 6.813 | 7.5517 | 6.813 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-23 | -1 | 24 | 0.8007 | 4.8764 | 5.2259 | 4.8751 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-23 | 0 | 24 | 0.8133 | 5.0032 | 5.3145 | 4.975 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-23 | 1 | 24 | 0.5468 | 5.3408 | 5.6805 | 5.0685 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-24 | -1 | 24 | -0.5699 | 4.4734 | 4.9051 | 4.4734 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-24 | 0 | 24 | -0.523 | 4.4492 | 4.8765 | 4.4492 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-24 | 1 | 24 | -0.0193 | 4.4242 | 4.8078 | 4.4242 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-25 | -1 | 14 | -0.782 | 2.4246 | 3.6348 | 1.9999 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-25 | 0 | 14 | -0.5432 | 2.2498 | 3.398 | 1.9955 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-25 | 1 | 14 | -0.2685 | 2.4001 | 3.4122 | 2.2009 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-26 | -1 | 24 | -0.3449 | 1.1788 | 1.3767 | 1.087 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-26 | 0 | 24 | 0.005 | 1.1527 | 1.3331 | 1.1434 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-26 | 1 | 24 | 0.2317 | 1.2043 | 1.3352 | 1.2043 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-27 | -1 | 24 | 0.0653 | 1.8342 | 2.2556 | 1.8342 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-27 | 0 | 24 | 0.0709 | 1.8423 | 2.2613 | 1.8423 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-27 | 1 | 24 | 0.0166 | 1.8279 | 2.2582 | 1.8279 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-28 | -1 | 24 | -0.3759 | 3.7228 | 4.1285 | 3.7228 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-28 | 0 | 24 | -0.0513 | 3.7363 | 4.0804 | 3.7363 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-28 | 1 | 24 | 0.2631 | 3.729 | 4.0129 | 3.729 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-29 | -1 | 24 | -0.2489 | 1.353 | 1.6755 | 1.2297 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-29 | 0 | 24 | -0.0918 | 1.281 | 1.5629 | 1.1595 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-29 | 1 | 24 | 0.0561 | 1.2684 | 1.5385 | 1.1739 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-30 | -1 | 24 | -0.2661 | 1.6422 | 2.1082 | 1.6287 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-30 | 0 | 24 | -0.1703 | 1.6988 | 2.1203 | 1.6988 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-30 | 1 | 24 | -0.1882 | 1.7276 | 2.1532 | 1.7276 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-31 | -1 | 23 | 0.0089 | 1.3808 | 1.5685 | 1.3361 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-31 | 0 | 23 | -0.0878 | 1.3733 | 1.5766 | 1.3248 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-31 | 1 | 23 | -0.1528 | 1.3399 | 1.5755 | 1.3135 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_january2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_january2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_january2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_january2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_january2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_january2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_january2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_january2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_january2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_january2023_conflict_register.csv)
