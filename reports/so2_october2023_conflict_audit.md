# October 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-10-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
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
| -1 | 738 | 0.1576 | 1.2934 | 1.6476 | 1.1862 |
| 0 | 738 | 0.2168 | 1.2864 | 1.6274 | 1.1898 |
| 1 | 738 | 0.2375 | 1.2821 | 1.621 | 1.1925 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-10-18T09:00:00+00:00 | 6969 | 18-10-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-10-18T10:00:00+00:00 | 6970 | 18-10-2023 | 11:00 | (blank) |  | (blank) | (blank) |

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
| 2023-10-01 | -1 | 23 | -0.1493 | 0.7142 | 0.7905 | 0.7142 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-01 | 0 | 23 | -0.3233 | 0.7337 | 0.8177 | 0.7337 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-01 | 1 | 23 | -0.4813 | 0.757 | 0.8482 | 0.757 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-02 | -1 | 24 | 0.7403 | 1.3965 | 1.4925 | 1.3965 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-02 | 0 | 24 | 0.8263 | 1.3518 | 1.4297 | 1.3518 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-02 | 1 | 24 | 0.7806 | 1.2885 | 1.3788 | 1.2885 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-03 | -1 | 24 | -0.2631 | 0.4408 | 0.5806 | 0.136 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-03 | 0 | 24 | -0.3317 | 0.4997 | 0.6237 | 0.1807 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-03 | 1 | 24 | -0.3383 | 0.5254 | 0.642 | 0.2404 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-04 | -1 | 24 | 0.0065 | 0.6701 | 0.7848 | 0.6701 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-04 | 0 | 24 | 0.2081 | 0.6478 | 0.7473 | 0.6478 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-04 | 1 | 24 | 0.2274 | 0.6515 | 0.7498 | 0.6515 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-05 | -1 | 24 | 0.0569 | 0.8561 | 0.9256 | 0.8561 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-05 | 0 | 24 | 0.3052 | 0.8673 | 0.9191 | 0.8673 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-05 | 1 | 24 | 0.3584 | 0.8412 | 0.8933 | 0.8412 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-06 | -1 | 24 | -0.5552 | 0.411 | 0.5559 | 0.4003 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-06 | 0 | 24 | -0.4539 | 0.3989 | 0.545 | 0.3975 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-06 | 1 | 24 | -0.1069 | 0.4185 | 0.5337 | 0.4161 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-07 | -1 | 24 | 0.2823 | 0.6326 | 0.7163 | 0.6326 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-07 | 0 | 24 | 0.3472 | 0.6438 | 0.7218 | 0.6438 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-07 | 1 | 24 | 0.3011 | 0.6401 | 0.7214 | 0.6401 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-08 | -1 | 24 | 0.1778 | 1.1624 | 1.359 | 0.9368 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-08 | 0 | 24 | 0.1844 | 1.126 | 1.3183 | 0.8977 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-08 | 1 | 24 | 0.2436 | 1.1091 | 1.2884 | 0.894 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-09 | -1 | 24 | 0.5595 | 1.5823 | 1.7652 | 1.5683 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-09 | 0 | 24 | 0.6699 | 1.5962 | 1.7457 | 1.5962 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-09 | 1 | 24 | 0.5567 | 1.6074 | 1.8041 | 1.6074 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-10 | -1 | 24 | -0.0046 | 1.0668 | 1.2227 | 0.9947 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-10 | 0 | 24 | 0.3044 | 1.0117 | 1.149 | 0.9835 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-10 | 1 | 24 | 0.5807 | 0.9799 | 1.0764 | 0.9723 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-11 | -1 | 24 | 0.2651 | 0.8095 | 0.8942 | 0.8095 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-11 | 0 | 24 | 0.2831 | 0.8234 | 0.905 | 0.8234 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-11 | 1 | 24 | 0.2884 | 0.8384 | 0.9185 | 0.8384 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-12 | -1 | 24 | 0.7315 | 1.6256 | 1.7654 | 1.6256 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-12 | 0 | 24 | 0.6758 | 1.6256 | 1.7709 | 1.6256 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-12 | 1 | 24 | 0.608 | 1.6219 | 1.775 | 1.6219 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-13 | -1 | 24 | 0.1699 | 0.44 | 0.5397 | -0.1348 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-13 | 0 | 24 | 0.1667 | 0.4265 | 0.5362 | -0.1432 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-13 | 1 | 24 | 0.2224 | 0.439 | 0.5575 | -0.2253 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-14 | -1 | 24 | -0.314 | 0.7191 | 0.8875 | 0.2994 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-14 | 0 | 24 | -0.3724 | 0.6902 | 0.8952 | 0.291 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-14 | 1 | 24 | -0.3638 | 0.6902 | 0.8949 | 0.3544 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-15 | -1 | 24 | 0.3033 | 2.2513 | 2.6717 | 2.2513 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-15 | 0 | 24 | 0.5227 | 2.1925 | 2.5572 | 2.1925 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-15 | 1 | 24 | 0.6922 | 2.1365 | 2.4423 | 2.1365 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-16 | -1 | 24 | 0.4303 | 2.8932 | 3.1414 | 2.8932 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-16 | 0 | 24 | 0.6519 | 2.9604 | 3.1533 | 2.9604 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-16 | 1 | 24 | 0.755 | 3.0462 | 3.2201 | 3.0462 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-17 | -1 | 24 | 0.5492 | 2.0689 | 2.1275 | 2.0689 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-17 | 0 | 24 | 0.3831 | 2.013 | 2.1011 | 2.013 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-17 | 1 | 24 | 0.1401 | 1.9906 | 2.1067 | 1.9906 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-18 | -1 | 20 | -0.5187 | 1.4682 | 1.7085 | 0.4669 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-18 | 0 | 20 | -0.6089 | 1.4715 | 1.7579 | 0.5912 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-18 | 1 | 20 | -0.4523 | 1.3672 | 1.6738 | 0.6741 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-19 | -1 | 24 | 0.3043 | 0.5625 | 0.6708 | 0.4668 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-19 | 0 | 24 | 0.6633 | 0.486 | 0.6048 | 0.4836 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-19 | 1 | 24 | 0.58 | 0.5015 | 0.6214 | 0.4836 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-20 | -1 | 24 | -0.3798 | 1.019 | 1.1871 | 1.0138 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-20 | 0 | 24 | -0.3626 | 1.0612 | 1.2023 | 1.0502 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-20 | 1 | 24 | -0.0862 | 0.9963 | 1.1668 | 0.9757 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-21 | -1 | 24 | -0.6887 | 0.677 | 0.8352 | 0.1627 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-21 | 0 | 24 | -0.5336 | 0.6312 | 0.8302 | 0.1767 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-21 | 1 | 24 | -0.5716 | 0.6095 | 0.8259 | 0.2029 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-22 | -1 | 24 | -0.1311 | 1.9404 | 2.2207 | 1.9365 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-22 | 0 | 24 | -0.1776 | 1.9309 | 2.2222 | 1.9309 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-22 | 1 | 24 | -0.0876 | 1.9942 | 2.2607 | 1.9942 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-23 | -1 | 24 | 0.2916 | 1.4843 | 1.6814 | 1.4843 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-23 | 0 | 24 | 0.4708 | 1.4452 | 1.5945 | 1.4452 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-23 | 1 | 24 | 0.5022 | 1.4377 | 1.5777 | 1.4377 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-24 | -1 | 24 | 0.5294 | 1.9626 | 2.288 | 1.9626 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-24 | 0 | 24 | 0.7185 | 1.9235 | 2.1687 | 1.9235 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-24 | 1 | 24 | 0.7494 | 1.8975 | 2.1327 | 1.8975 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-25 | -1 | 24 | 0.0026 | 2.426 | 2.9049 | 2.426 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-25 | 0 | 24 | 0.3758 | 2.4372 | 2.8108 | 2.4372 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-25 | 1 | 24 | 0.6317 | 2.4149 | 2.7195 | 2.4149 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-26 | -1 | 24 | 0.3652 | 1.9495 | 2.1608 | 1.9495 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-26 | 0 | 24 | 0.4588 | 2.0054 | 2.2065 | 2.0054 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-26 | 1 | 24 | 0.2002 | 2.0128 | 2.2389 | 2.0128 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-27 | -1 | 24 | 0.4529 | 1.7382 | 1.9651 | 1.7382 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-27 | 0 | 24 | 0.4006 | 1.7327 | 1.968 | 1.7327 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-27 | 1 | 24 | 0.1846 | 1.7736 | 2.0338 | 1.7736 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-28 | -1 | 24 | -0.4681 | 0.8312 | 0.9782 | 0.8247 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-28 | 0 | 24 | -0.6729 | 0.8229 | 0.9947 | 0.808 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-28 | 1 | 24 | -0.6352 | 0.8142 | 0.982 | 0.7523 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-29 | -1 | 24 | -0.56 | 0.5881 | 0.6931 | 0.3748 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-29 | 0 | 24 | -0.5254 | 0.6159 | 0.7247 | 0.4082 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-29 | 1 | 24 | -0.5632 | 0.6011 | 0.7239 | 0.4417 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-30 | -1 | 24 | -0.0033 | 1.5773 | 1.8955 | 1.5773 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-30 | 0 | 24 | -0.0835 | 1.5745 | 1.899 | 1.5745 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-30 | 1 | 24 | 0.0084 | 1.5819 | 1.8976 | 1.5819 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-31 | -1 | 23 | 0.2989 | 2.1706 | 2.2954 | 2.1706 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-31 | 0 | 23 | 0.2971 | 2.1764 | 2.3015 | 2.1764 | supplementary common-record diagnostic; not official daily validation |
| 2023-10-31 | 1 | 23 | 0.3097 | 2.1909 | 2.3137 | 2.1909 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_october2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_october2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_october2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_october2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_october2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_october2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_october2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_october2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_october2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_october2023_conflict_register.csv)
