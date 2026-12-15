# August 2023 SO2 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `so2`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-8-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 744 | 744 | 744 | 744 | 744 | 744 | 691 | 691 | 691 | 92.8763 | 53 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 677 | -0.0906 | 0.604 | 0.8438 | 0.1893 |
| 0 | 677 | -0.0482 | 0.5932 | 0.8292 | 0.1884 |
| 1 | 677 | 0.0007 | 0.5786 | 0.8046 | 0.1934 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-08-02T09:00:00+00:00 | 5121 | 02-08-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T10:00:00+00:00 | 5122 | 02-08-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T11:00:00+00:00 | 5123 | 02-08-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T12:00:00+00:00 | 5124 | 02-08-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T13:00:00+00:00 | 5125 | 02-08-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T14:00:00+00:00 | 5126 | 02-08-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T15:00:00+00:00 | 5127 | 02-08-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T16:00:00+00:00 | 5128 | 02-08-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T17:00:00+00:00 | 5129 | 02-08-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T18:00:00+00:00 | 5130 | 02-08-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T19:00:00+00:00 | 5131 | 02-08-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T20:00:00+00:00 | 5132 | 02-08-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T21:00:00+00:00 | 5133 | 02-08-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T22:00:00+00:00 | 5134 | 02-08-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-08-02T23:00:00+00:00 | 5135 | 02-08-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T00:00:00+00:00 | 5136 | 03-08-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T01:00:00+00:00 | 5137 | 03-08-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T02:00:00+00:00 | 5138 | 03-08-2023 | 03:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T03:00:00+00:00 | 5139 | 03-08-2023 | 04:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T04:00:00+00:00 | 5140 | 03-08-2023 | 05:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T05:00:00+00:00 | 5141 | 03-08-2023 | 06:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T06:00:00+00:00 | 5142 | 03-08-2023 | 07:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T07:00:00+00:00 | 5143 | 03-08-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T08:00:00+00:00 | 5144 | 03-08-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T09:00:00+00:00 | 5145 | 03-08-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T10:00:00+00:00 | 5146 | 03-08-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-08-03T11:00:00+00:00 | 5147 | 03-08-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-08-07T14:00:00+00:00 | 5246 | 07-08-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-08-07T15:00:00+00:00 | 5247 | 07-08-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-08-07T16:00:00+00:00 | 5248 | 07-08-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-08-07T17:00:00+00:00 | 5249 | 07-08-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-08-10T17:00:00+00:00 | 5321 | 10-08-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-08-23T09:00:00+00:00 | 5625 | 23-08-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-08-23T10:00:00+00:00 | 5626 | 23-08-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-08-23T11:00:00+00:00 | 5627 | 23-08-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-08-24T10:00:00+00:00 | 5650 | 24-08-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-08-24T11:00:00+00:00 | 5651 | 24-08-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-08-24T12:00:00+00:00 | 5652 | 24-08-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-08-24T13:00:00+00:00 | 5653 | 24-08-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-08-24T14:00:00+00:00 | 5654 | 24-08-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-08-24T15:00:00+00:00 | 5655 | 24-08-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-08-29T14:00:00+00:00 | 5774 | 29-08-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-08-29T15:00:00+00:00 | 5775 | 29-08-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-08-29T16:00:00+00:00 | 5776 | 29-08-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-08-29T17:00:00+00:00 | 5777 | 29-08-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-08-29T18:00:00+00:00 | 5778 | 29-08-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-08-29T19:00:00+00:00 | 5779 | 29-08-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-08-29T20:00:00+00:00 | 5780 | 29-08-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-08-29T21:00:00+00:00 | 5781 | 29-08-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-08-29T22:00:00+00:00 | 5782 | 29-08-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-08-29T23:00:00+00:00 | 5783 | 29-08-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-08-30T00:00:00+00:00 | 5784 | 30-08-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-08-30T01:00:00+00:00 | 5785 | 30-08-2023 | 02:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 70 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-08-01 | -1 | 23 | 0.0491 | 0.2572 | 0.3303 | 0.0983 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-01 | 0 | 23 | 0.0719 | 0.2517 | 0.3553 | 0.0486 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-01 | 1 | 23 | 0.4625 | 0.2122 | 0.2729 | 0.0447 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-02 | -1 | 8 | 0.3763 | 0.5175 | 0.5825 | -0.4811 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-02 | 0 | 8 | -0.3736 | 0.4576 | 0.501 | -0.4151 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-02 | 1 | 8 | -0.603 | 0.4866 | 0.5286 | -0.4866 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-03 | -1 | 11 | -0.769 | 1.0865 | 1.3731 | -0.0793 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-03 | 0 | 11 | -0.7906 | 1.0825 | 1.3845 | -0.1042 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-03 | 1 | 11 | -0.6666 | 0.7576 | 0.9474 | 0.1534 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-04 | -1 | 24 | -0.4624 | 0.4455 | 0.5404 | -0.0563 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-04 | 0 | 24 | -0.3694 | 0.4251 | 0.5192 | -0.0334 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-04 | 1 | 24 | -0.2978 | 0.4247 | 0.5127 | -0.0182 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-05 | -1 | 24 | -0.2012 | 1.5957 | 1.9465 | -1.3001 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-05 | 0 | 24 | -0.0943 | 1.5852 | 1.9243 | -1.3201 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-05 | 1 | 24 | 0.0717 | 1.5677 | 1.8949 | -1.3658 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-06 | -1 | 24 | -0.0616 | 0.7242 | 0.8234 | -0.5616 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-06 | 0 | 24 | -0.0538 | 0.7252 | 0.8193 | -0.5159 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-06 | 1 | 24 | -0.0081 | 0.6793 | 0.7838 | -0.4778 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-07 | -1 | 18 | -0.1811 | 0.3534 | 0.4507 | -0.0794 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-07 | 0 | 18 | 0.121 | 0.2671 | 0.3463 | -0.1631 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-07 | 1 | 18 | 0.1575 | 0.2966 | 0.3861 | -0.1314 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-08 | -1 | 24 | -0.2312 | 0.4433 | 0.5502 | 0.4433 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-08 | 0 | 24 | -0.2547 | 0.469 | 0.5691 | 0.469 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-08 | 1 | 24 | -0.2288 | 0.4538 | 0.5402 | 0.4538 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-09 | -1 | 24 | -0.0646 | 0.7319 | 0.8734 | 0.7066 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-09 | 0 | 24 | 0.1865 | 0.7352 | 0.843 | 0.7123 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-09 | 1 | 24 | 0.3197 | 0.7237 | 0.8355 | 0.7237 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-10 | -1 | 21 | -0.4156 | 1.2997 | 1.4695 | 1.2997 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-10 | 0 | 21 | -0.2995 | 1.2997 | 1.4569 | 1.2997 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-10 | 1 | 21 | -0.1752 | 1.3074 | 1.4504 | 1.3074 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-11 | -1 | 24 | 0.3818 | 0.2479 | 0.3064 | 0.1071 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-11 | 0 | 24 | 0.3702 | 0.2659 | 0.3154 | 0.1185 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-11 | 1 | 24 | 0.1306 | 0.3136 | 0.3723 | 0.1452 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-12 | -1 | 24 | -0.3798 | 0.2643 | 0.3204 | 0.0483 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-12 | 0 | 24 | -0.4428 | 0.2669 | 0.3268 | 0.0369 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-12 | 1 | 24 | -0.3768 | 0.2686 | 0.331 | 0.0445 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-13 | -1 | 24 | 0.0155 | 0.2904 | 0.3508 | 0.2692 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-13 | 0 | 24 | -0.122 | 0.3126 | 0.3689 | 0.2949 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-13 | 1 | 24 | -0.336 | 0.3112 | 0.3742 | 0.2796 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-14 | -1 | 24 | -0.072 | 0.2888 | 0.3574 | 0.0357 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-14 | 0 | 24 | 0.0509 | 0.2287 | 0.3179 | 0.01 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-14 | 1 | 24 | 0.1662 | 0.2411 | 0.2973 | 0.0024 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-15 | -1 | 24 | -0.4371 | 0.7859 | 0.9197 | 0.7304 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-15 | 0 | 24 | -0.1638 | 0.7889 | 0.8925 | 0.739 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-15 | 1 | 24 | 0.2278 | 0.7674 | 0.8449 | 0.7352 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-16 | -1 | 24 | 0.0024 | 0.8652 | 1.0082 | 0.6441 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-16 | 0 | 24 | 0.0967 | 0.8772 | 0.988 | 0.6498 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-16 | 1 | 24 | 0.1033 | 0.9012 | 0.9989 | 0.6651 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-17 | -1 | 24 | 0.1095 | 0.3924 | 0.4571 | 0.3323 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-17 | 0 | 24 | -0.0149 | 0.3964 | 0.4687 | 0.3294 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-17 | 1 | 24 | -0.2302 | 0.4189 | 0.516 | 0.3485 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-18 | -1 | 24 | 0.7734 | 0.3505 | 0.3955 | 0.2305 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-18 | 0 | 24 | 0.733 | 0.3277 | 0.3966 | 0.1848 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-18 | 1 | 24 | 0.7046 | 0.2905 | 0.3693 | 0.1239 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-19 | -1 | 24 | -0.3111 | 0.6532 | 0.7171 | -0.5137 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-19 | 0 | 24 | -0.3817 | 0.6328 | 0.6957 | -0.468 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-19 | 1 | 24 | -0.2735 | 0.5929 | 0.66 | -0.4414 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-20 | -1 | 24 | 0.4373 | 0.209 | 0.2621 | -0.0782 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-20 | 0 | 24 | 0.3929 | 0.2154 | 0.2704 | -0.0896 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-20 | 1 | 24 | 0.4463 | 0.2413 | 0.2741 | -0.1049 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-21 | -1 | 24 | 0.4901 | 0.2137 | 0.2569 | 0.0295 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-21 | 0 | 24 | 0.521 | 0.2297 | 0.2552 | 0.0123 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-21 | 1 | 24 | 0.3899 | 0.245 | 0.2777 | 0.0199 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-22 | -1 | 24 | 0.2527 | 0.2642 | 0.3602 | 0.1187 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-22 | 0 | 24 | 0.3117 | 0.258 | 0.35 | 0.1473 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-22 | 1 | 24 | 0.2047 | 0.272 | 0.3815 | 0.1777 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-23 | -1 | 19 | -0.1343 | 1.2711 | 1.4866 | 0.8658 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-23 | 0 | 19 | -0.1528 | 1.3169 | 1.5047 | 0.8803 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-23 | 1 | 19 | -0.1414 | 1.3245 | 1.5045 | 0.8947 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-24 | -1 | 16 | 0.1486 | 1.6032 | 1.7608 | 1.6032 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-24 | 0 | 16 | 0.5058 | 1.5818 | 1.7059 | 1.5818 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-24 | 1 | 16 | 0.4289 | 1.4586 | 1.6007 | 1.4561 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-25 | -1 | 24 | -0.1347 | 0.4569 | 0.5859 | -0.0512 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-25 | 0 | 24 | 0.0948 | 0.4095 | 0.534 | -0.0626 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-25 | 1 | 24 | 0.1428 | 0.409 | 0.5598 | -0.0169 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-26 | -1 | 24 | -0.0078 | 0.3729 | 0.456 | 0.0621 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-26 | 0 | 24 | 0.1403 | 0.3962 | 0.4995 | 0.0078 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-26 | 1 | 24 | 0.3521 | 0.3565 | 0.4347 | -0.0379 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-27 | -1 | 24 | -0.2713 | 0.489 | 0.6598 | -0.1132 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-27 | 0 | 24 | -0.2004 | 0.4186 | 0.573 | -0.0332 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-27 | 1 | 24 | 0.0437 | 0.4173 | 0.5351 | -0.0408 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-28 | -1 | 24 | -0.407 | 0.6251 | 0.7361 | -0.0437 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-28 | 0 | 24 | -0.3943 | 0.5819 | 0.7169 | -0.058 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-28 | 1 | 24 | -0.239 | 0.5555 | 0.7069 | -0.0047 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-29 | -1 | 13 | -0.1563 | 0.8554 | 0.8892 | 0.4317 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-29 | 0 | 13 | 0.0904 | 0.7236 | 0.7834 | 0.3526 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-29 | 1 | 13 | 0.3777 | 0.5267 | 0.6047 | 0.2823 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-30 | -1 | 21 | -0.0125 | 0.3903 | 0.5272 | 0.2385 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-30 | 0 | 21 | 0.0607 | 0.3618 | 0.5137 | 0.2417 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-30 | 1 | 21 | 0.1451 | 0.3447 | 0.4985 | 0.2662 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-31 | -1 | 23 | 0.6266 | 1.177 | 1.3193 | 1.177 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-31 | 0 | 23 | 0.7163 | 1.2032 | 1.3225 | 1.2032 | supplementary common-record diagnostic; not official daily validation |
| 2023-08-31 | 1 | 23 | 0.705 | 1.2333 | 1.351 | 1.2333 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_so2_conflict_audit_august2023_unmatched_timestamps.csv](../data/processed/cams_aurn_so2_conflict_audit_august2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_so2_conflict_audit_august2023_alignment_common_records.csv](../data/processed/cams_aurn_so2_conflict_audit_august2023_alignment_common_records.csv)
- [data/processed/cams_aurn_so2_conflict_audit_august2023_alignment_common_summary.csv](../data/processed/cams_aurn_so2_conflict_audit_august2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_so2_conflict_audit_august2023_daily_alignment.csv](../data/processed/cams_aurn_so2_conflict_audit_august2023_daily_alignment.csv)
- [data/processed/cams_aurn_so2_conflict_audit_august2023_conflict_register.csv](../data/processed/cams_aurn_so2_conflict_audit_august2023_conflict_register.csv)
