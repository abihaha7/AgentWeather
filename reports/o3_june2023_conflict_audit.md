# June 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-6-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 720 | 720 | 720 | 720 | 720 | 720 | 720 | 720 | 720 | 100.0 | 0 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 718 | 0.8362 | 12.6245 | 16.6489 | -5.9135 |
| 0 | 718 | 0.8703 | 11.2817 | 15.0561 | -5.8632 |
| 1 | 718 | 0.8602 | 11.607 | 15.5357 | -5.807 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

No raw AURN rows were found at the unmatched CAMS timestamps.

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 30 |
| PASS | 17 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-06-01 | -1 | 23 | 0.4924 | 8.1745 | 9.539 | 2.6085 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-01 | 0 | 23 | 0.6227 | 6.9687 | 8.3223 | 2.5471 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-01 | 1 | 23 | 0.5729 | 7.2995 | 8.7964 | 2.3822 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-02 | -1 | 24 | 0.5661 | 7.1714 | 8.4507 | 0.4294 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-02 | 0 | 24 | 0.6438 | 7.1382 | 7.9172 | 1.0988 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-02 | 1 | 24 | 0.6607 | 6.8427 | 7.9705 | 1.8666 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-03 | -1 | 24 | 0.8064 | 8.9376 | 12.5526 | 4.0758 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-03 | 0 | 24 | 0.9046 | 6.8466 | 9.0658 | 3.5831 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-03 | 1 | 24 | 0.954 | 5.1824 | 6.6352 | 3.2644 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-04 | -1 | 24 | 0.9149 | 6.4972 | 7.7496 | 3.9653 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-04 | 0 | 24 | 0.9575 | 5.5193 | 6.2541 | 4.1129 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-04 | 1 | 24 | 0.9139 | 6.5002 | 7.7568 | 3.9105 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-05 | -1 | 24 | -0.2732 | 10.5782 | 12.0617 | 1.3424 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-05 | 0 | 24 | -0.0625 | 9.6912 | 11.2221 | 1.0514 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-05 | 1 | 24 | 0.1631 | 8.8073 | 10.2092 | 0.8435 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-06 | -1 | 24 | -0.3948 | 10.1036 | 11.3655 | 1.2768 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-06 | 0 | 24 | -0.4067 | 9.8712 | 11.4716 | 1.1916 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-06 | 1 | 24 | -0.3888 | 9.7056 | 11.3501 | 1.2553 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-07 | -1 | 24 | 0.2136 | 15.0407 | 17.423 | -0.8946 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-07 | 0 | 24 | 0.3233 | 14.5371 | 16.5118 | -0.4123 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-07 | 1 | 24 | 0.3454 | 13.6555 | 16.3459 | 0.0755 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-08 | -1 | 24 | 0.7446 | 10.1639 | 11.6031 | -0.5818 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-08 | 0 | 24 | 0.8009 | 9.3983 | 11.0741 | -0.9809 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-08 | 1 | 24 | 0.8263 | 8.8713 | 10.9704 | -1.3607 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-09 | -1 | 24 | 0.9356 | 6.6226 | 8.2538 | 1.1669 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-09 | 0 | 24 | 0.959 | 5.5807 | 6.6093 | 1.0754 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-09 | 1 | 24 | 0.9141 | 7.8977 | 9.5381 | 1.2584 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-10 | -1 | 24 | 0.9679 | 14.731 | 20.1789 | -12.0639 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-10 | 0 | 24 | 0.9808 | 16.2634 | 19.6988 | -13.4193 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-10 | 1 | 24 | 0.9395 | 19.2593 | 23.228 | -14.6915 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-11 | -1 | 24 | 0.9387 | 25.2957 | 27.7784 | -25.2957 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-11 | 0 | 24 | 0.8821 | 26.166 | 29.7188 | -25.4454 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-11 | 1 | 24 | 0.7503 | 28.3702 | 34.0766 | -26.1799 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-12 | -1 | 24 | 0.4401 | 31.9019 | 37.9973 | -20.5597 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-12 | 0 | 24 | 0.5834 | 28.717 | 34.506 | -20.0296 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-12 | 1 | 24 | 0.671 | 27.9589 | 31.8278 | -19.0955 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-13 | -1 | 24 | 0.8878 | 12.8219 | 15.526 | -7.1568 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-13 | 0 | 24 | 0.9577 | 8.5458 | 10.9975 | -6.7431 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-13 | 1 | 24 | 0.9366 | 9.7453 | 12.1209 | -6.0861 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-14 | -1 | 24 | 0.8793 | 14.7898 | 17.3623 | -7.4262 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-14 | 0 | 24 | 0.9608 | 10.0635 | 11.9183 | -7.7256 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-14 | 1 | 24 | 0.9581 | 9.9543 | 12.4408 | -8.2883 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-15 | -1 | 24 | 0.83 | 17.7795 | 19.825 | -10.8065 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-15 | 0 | 24 | 0.9199 | 12.834 | 16.0256 | -11.1557 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-15 | 1 | 24 | 0.9551 | 11.7968 | 14.1236 | -11.1141 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-16 | -1 | 24 | 0.8736 | 12.503 | 18.0593 | -12.1298 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-16 | 0 | 24 | 0.9235 | 12.3449 | 15.1999 | -10.6787 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-16 | 1 | 24 | 0.8683 | 14.9275 | 16.501 | -9.5783 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-17 | -1 | 24 | 0.8846 | 11.803 | 14.0738 | -10.1927 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-17 | 0 | 24 | 0.9238 | 10.7312 | 12.6261 | -9.8102 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-17 | 1 | 24 | 0.8797 | 11.7709 | 13.7471 | -9.2419 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-18 | -1 | 24 | 0.934 | 12.2519 | 15.071 | -11.6512 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-18 | 0 | 24 | 0.9037 | 12.3684 | 16.1225 | -11.5472 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-18 | 1 | 24 | 0.8017 | 15.0074 | 19.3986 | -11.5056 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-19 | -1 | 24 | 0.7376 | 8.2489 | 13.4927 | -5.3631 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-19 | 0 | 24 | 0.8066 | 6.8973 | 11.9992 | -5.5627 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-19 | 1 | 24 | 0.8256 | 7.8904 | 11.7188 | -6.0339 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-20 | -1 | 24 | 0.6498 | 16.409 | 22.5352 | -8.2945 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-20 | 0 | 24 | 0.7496 | 14.6865 | 19.6431 | -8.3402 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-20 | 1 | 24 | 0.814 | 12.9406 | 17.5328 | -8.3873 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-21 | -1 | 24 | 0.7653 | 15.5468 | 19.358 | -15.5468 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-21 | 0 | 24 | 0.8788 | 15.4595 | 18.1169 | -15.4595 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-21 | 1 | 24 | 0.9206 | 15.2184 | 17.35 | -15.2184 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-22 | -1 | 24 | 0.8625 | 14.7748 | 18.9792 | -7.6768 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-22 | 0 | 24 | 0.8888 | 14.5782 | 17.5018 | -7.1425 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-22 | 1 | 24 | 0.8425 | 16.9009 | 19.3635 | -6.6408 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-23 | -1 | 24 | 0.9288 | 10.381 | 13.4131 | -9.4194 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-23 | 0 | 24 | 0.9476 | 10.596 | 12.9087 | -9.9495 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-23 | 1 | 24 | 0.9064 | 12.4505 | 15.0638 | -10.5787 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-24 | -1 | 24 | 0.596 | 11.1424 | 13.2702 | -3.8704 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-24 | 0 | 24 | 0.7266 | 9.0254 | 11.4368 | -2.9224 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-24 | 1 | 24 | 0.7178 | 8.8985 | 11.2731 | -2.0826 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-25 | -1 | 24 | 0.9739 | 7.5897 | 9.5847 | -5.748 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-25 | 0 | 24 | 0.9877 | 8.146 | 9.4115 | -7.4111 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-25 | 1 | 24 | 0.9297 | 12.2863 | 15.4572 | -9.027 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-26 | -1 | 24 | 0.4323 | 10.1778 | 11.7488 | -5.3591 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-26 | 0 | 24 | 0.6915 | 7.5817 | 9.0317 | -4.6336 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-26 | 1 | 24 | 0.8621 | 4.9491 | 6.6007 | -3.9323 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-27 | -1 | 24 | 0.7691 | 10.7128 | 12.2956 | -7.9379 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-27 | 0 | 24 | 0.9212 | 8.4744 | 10.1164 | -7.809 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-27 | 1 | 24 | 0.978 | 7.8632 | 9.09 | -7.687 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-28 | -1 | 24 | 0.2682 | 10.2521 | 12.4295 | -0.6835 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-28 | 0 | 24 | 0.4982 | 8.1885 | 10.2635 | 0.0981 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-28 | 1 | 24 | 0.655 | 6.7021 | 8.5342 | 0.8327 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-29 | -1 | 24 | 0.714 | 14.8951 | 17.4643 | 5.4512 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-29 | 0 | 24 | 0.8377 | 11.8869 | 13.7981 | 5.183 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-29 | 1 | 24 | 0.8953 | 9.1986 | 11.6399 | 4.8809 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-30 | -1 | 23 | 0.6972 | 11.1927 | 14.6031 | -8.8295 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-30 | 0 | 23 | 0.7815 | 9.073 | 13.4226 | -8.4152 | supplementary common-record diagnostic; not official daily validation |
| 2023-06-30 | 1 | 23 | 0.7551 | 9.0734 | 13.1826 | -7.7926 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_june2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_june2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_june2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_june2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_june2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_june2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_june2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_june2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_june2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_june2023_conflict_register.csv)
