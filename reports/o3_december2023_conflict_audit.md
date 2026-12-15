# December 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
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
| -1 | 736 | 0.9015 | 7.5844 | 10.0463 | 1.2414 |
| 0 | 736 | 0.905 | 7.4578 | 9.8631 | 1.1743 |
| 1 | 736 | 0.8932 | 7.9826 | 10.4279 | 1.1114 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-12-03T00:00:00+00:00 | 8064 | 03-12-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-12-06T09:00:00+00:00 | 8145 | 06-12-2023 | 10:00 | -0.19957 | -0.19957 | R | R |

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
| 2023-12-01 | -1 | 23 | 0.5523 | 8.6944 | 10.6385 | 4.7234 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-01 | 0 | 23 | 0.4236 | 9.5136 | 11.0964 | 4.3698 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-01 | 1 | 23 | 0.1936 | 10.5782 | 12.1911 | 3.9331 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-02 | -1 | 23 | -0.1171 | 11.2174 | 15.255 | -9.9422 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-02 | 0 | 23 | -0.1564 | 11.2237 | 15.0768 | -9.196 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-02 | 1 | 23 | -0.1951 | 10.98 | 14.6624 | -8.2581 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-03 | -1 | 22 | -0.0249 | 15.8663 | 18.9907 | -3.4714 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-03 | 0 | 22 | 0.1938 | 14.2304 | 17.004 | -5.201 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-03 | 1 | 22 | 0.2775 | 13.5093 | 16.3529 | -6.9979 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-04 | -1 | 24 | 0.912 | 6.0152 | 7.4824 | 4.0095 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-04 | 0 | 24 | 0.8616 | 7.3018 | 9.2272 | 4.8057 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-04 | 1 | 24 | 0.7616 | 9.7349 | 11.7515 | 5.7537 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-05 | -1 | 24 | 0.2768 | 6.2495 | 8.0521 | 1.773 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-05 | 0 | 24 | 0.0746 | 6.6 | 8.9839 | 1.3073 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-05 | 1 | 24 | -0.1275 | 7.3537 | 10.1515 | 0.6975 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-06 | -1 | 21 | 0.6561 | 7.8994 | 10.8209 | -7.3927 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-06 | 0 | 21 | 0.7216 | 6.7532 | 9.4385 | -6.6039 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-06 | 1 | 21 | 0.6284 | 6.7381 | 8.6246 | -5.7462 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-07 | -1 | 24 | 0.5058 | 7.7692 | 8.9713 | 4.045 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-07 | 0 | 24 | 0.6804 | 6.2147 | 7.3874 | 3.8516 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-07 | 1 | 24 | 0.5352 | 6.8699 | 8.3792 | 3.7269 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-08 | -1 | 24 | 0.6955 | 6.9403 | 9.8586 | -2.9214 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-08 | 0 | 24 | 0.8129 | 7.2071 | 8.9364 | -4.4577 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-08 | 1 | 24 | 0.7426 | 9.4475 | 10.7447 | -6.2067 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-09 | -1 | 24 | 0.378 | 7.7569 | 9.1672 | 5.1637 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-09 | 0 | 24 | 0.4102 | 7.9877 | 8.6926 | 4.6357 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-09 | 1 | 24 | 0.4058 | 7.9251 | 8.6494 | 4.4333 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-10 | -1 | 24 | 0.8258 | 7.3428 | 8.3821 | 7.3428 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-10 | 0 | 24 | 0.6765 | 7.7447 | 9.0406 | 7.2493 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-10 | 1 | 24 | 0.4963 | 8.5975 | 9.8132 | 7.0636 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-11 | -1 | 24 | 0.9248 | 8.6039 | 11.3488 | -0.7277 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-11 | 0 | 24 | 0.9213 | 8.5488 | 11.3897 | 1.9063 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-11 | 1 | 24 | 0.893 | 10.2112 | 13.3805 | 4.5866 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-12 | -1 | 24 | 0.5356 | 9.7346 | 12.0947 | 1.5071 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-12 | 0 | 24 | 0.3934 | 10.2944 | 12.7675 | -0.0645 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-12 | 1 | 24 | -0.0693 | 12.1946 | 15.6059 | -1.3866 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-13 | -1 | 24 | 0.3876 | 7.8612 | 9.5801 | 4.106 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-13 | 0 | 24 | 0.4849 | 6.7874 | 8.7725 | 4.8377 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-13 | 1 | 24 | 0.5747 | 6.62 | 8.2522 | 5.3256 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-14 | -1 | 24 | 0.9133 | 3.3697 | 4.6343 | 1.774 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-14 | 0 | 24 | 0.9307 | 3.9758 | 4.7655 | 2.8966 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-14 | 1 | 24 | 0.8213 | 5.9515 | 7.2071 | 4.0663 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-15 | -1 | 24 | -0.4556 | 10.9582 | 12.7459 | 1.3964 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-15 | 0 | 24 | -0.3548 | 11.179 | 13.0917 | 0.1076 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-15 | 1 | 24 | -0.3253 | 11.2874 | 13.5943 | -1.1924 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-16 | -1 | 24 | 0.4317 | 7.7991 | 9.1282 | -0.9318 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-16 | 0 | 24 | 0.3338 | 8.4477 | 9.879 | -1.938 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-16 | 1 | 24 | 0.1309 | 9.0081 | 11.0063 | -2.7806 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-17 | -1 | 24 | 0.2977 | 5.887 | 6.9448 | -4.3871 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-17 | 0 | 24 | 0.3127 | 6.154 | 7.4717 | -4.8652 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-17 | 1 | 24 | 0.2499 | 6.5498 | 8.4016 | -5.5776 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-18 | -1 | 24 | 0.7157 | 8.2077 | 8.9687 | -8.2077 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-18 | 0 | 24 | 0.7027 | 7.9458 | 8.7356 | -7.9458 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-18 | 1 | 24 | 0.5747 | 7.6991 | 8.7722 | -7.6991 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-19 | -1 | 24 | 0.5214 | 10.8996 | 14.0939 | 6.268 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-19 | 0 | 24 | 0.547 | 10.4585 | 14.516 | 7.7835 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-19 | 1 | 24 | 0.588 | 10.961 | 14.5531 | 9.125 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-20 | -1 | 24 | 0.4062 | 13.3553 | 14.9445 | 13.3553 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-20 | 0 | 24 | 0.4433 | 12.1475 | 13.6959 | 12.1475 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-20 | 1 | 24 | 0.4337 | 11.4089 | 12.8774 | 11.1191 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-21 | -1 | 24 | 0.1697 | 9.3962 | 10.2837 | 9.3962 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-21 | 0 | 24 | 0.2146 | 9.0532 | 9.9174 | 9.0532 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-21 | 1 | 24 | 0.2152 | 8.74 | 9.6489 | 8.74 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-22 | -1 | 24 | 0.4333 | 12.2894 | 13.3369 | 12.2438 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-22 | 0 | 24 | 0.4148 | 12.7905 | 13.8447 | 12.7905 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-22 | 1 | 24 | 0.3433 | 13.1703 | 14.1658 | 13.1703 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-23 | -1 | 24 | 0.493 | 5.0596 | 6.3538 | 5.0596 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-23 | 0 | 24 | 0.6147 | 4.2773 | 5.1749 | 4.199 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-23 | 1 | 24 | 0.4794 | 3.9344 | 4.8335 | 3.5393 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-24 | -1 | 24 | 0.5504 | 2.5681 | 3.4009 | 2.1141 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-24 | 0 | 24 | 0.6379 | 2.6213 | 3.287 | 2.2285 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-24 | 1 | 24 | 0.6497 | 2.7802 | 3.2918 | 2.3144 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-25 | -1 | 24 | 0.6837 | 3.0933 | 3.7826 | -2.4465 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-25 | 0 | 24 | 0.5605 | 3.2616 | 4.1282 | -2.3883 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-25 | 1 | 24 | 0.3745 | 3.6463 | 4.5684 | -2.2885 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-26 | -1 | 24 | 0.9325 | 10.2222 | 14.0598 | -8.1327 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-26 | 0 | 24 | 0.9503 | 9.3018 | 12.8549 | -6.7877 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-26 | 1 | 24 | 0.9321 | 10.1042 | 13.2921 | -5.715 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-27 | -1 | 24 | 0.8914 | 5.185 | 6.3619 | -0.3229 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-27 | 0 | 24 | 0.9224 | 4.4993 | 6.2755 | -1.9943 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-27 | 1 | 24 | 0.9187 | 4.8538 | 7.0428 | -3.4883 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-28 | -1 | 24 | 0.5492 | 3.7772 | 4.6392 | 1.0795 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-28 | 0 | 24 | 0.5901 | 3.6831 | 4.4804 | 1.2437 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-28 | 1 | 24 | 0.6365 | 3.4758 | 4.4354 | 1.6928 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-29 | -1 | 24 | 0.6825 | 3.7878 | 5.2392 | 0.185 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-29 | 0 | 24 | 0.7396 | 3.6799 | 4.7845 | 1.0685 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-29 | 1 | 24 | 0.6961 | 4.1338 | 5.259 | 1.6589 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-30 | -1 | 24 | 0.8691 | 2.932 | 3.6697 | 0.8986 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-30 | 0 | 24 | 0.8724 | 2.645 | 3.5136 | 0.0151 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-30 | 1 | 24 | 0.8331 | 3.1743 | 4.1808 | -0.9578 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-31 | -1 | 23 | 0.9175 | 5.2073 | 6.664 | -0.9581 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-31 | 0 | 23 | 0.8588 | 5.292 | 7.2557 | -0.5242 | supplementary common-record diagnostic; not official daily validation |
| 2023-12-31 | 1 | 23 | 0.73 | 6.2876 | 8.2025 | -0.052 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_december2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_december2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_december2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_december2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_december2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_december2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_december2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_december2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_december2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_december2023_conflict_register.csv)
