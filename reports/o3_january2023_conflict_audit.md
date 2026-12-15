# January 2023 O3 supplementary conflict audit

This is a supplementary timestamp/conflict audit. It does not replace or modify the existing validation, metrics, or official 0-hour baseline.

## Method and source conventions
- CAMS variable: `o3`; reported units: `\udcc2\udcb5g/m3`.
- CAMS time units: `hours since 2023-1-1 00:00:00`; CAMS timestamps are not shifted in the official baseline.
- Original CAMS reference cell: `(215,248)`.
- AURN was read with the established four metadata-row skip; `24:00` was rolled to the next date, then hour-ending timestamps were converted to UTC hour-start by subtracting one hour.
- Only AURN status `R` with numeric, nonnegative values enters alignment comparisons. Raw values and statuses remain in the unmatched evidence.
- Common-record offsets use the same original CAMS timestamps valid under all three shifts. Daily rows use the same original timestamps within that day.
- Offset results are supplementary diagnostics; 0h remains the official baseline.

## Coverage

| expected_hours | cams_raw_records | cams_unique_timestamps | cams_valid_readings | aurn_raw_records | aurn_raw_unique_timestamps | aurn_ratified_usable_records | aurn_ratified_unique_timestamps | exact_timestamp_matches | exact_match_coverage_percent | unmatched_cams_timestamps | unmatched_aurn_timestamps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 744 | 744 | 744 | 744 | 744 | 744 | 579 | 579 | 579 | 77.8226 | 165 | 0 |

Coverage is reported numerically. No low-coverage or material-difference threshold was introduced.

## Common-record offset comparison

| shift_hours | common_records | correlation | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- |
| -1 | 561 | 0.8247 | 9.1407 | 12.6697 | -2.4985 |
| 0 | 561 | 0.8248 | 9.059 | 12.6586 | -2.5245 |
| 1 | 561 | 0.8009 | 9.6859 | 13.4475 | -2.5688 |

All three rows use the same monthly common-record set. Daily common-record details are in the supplementary daily CSV below.

## Raw AURN records for unmatched CAMS timestamps

| timestamp_utc | aurn_record_index | aurn_source_date | aurn_source_time | aurn_raw_value | aurn_numeric_value | aurn_raw_status | aurn_normalized_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-06T00:00:00+00:00 | 120 | 06-01-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-01-11T00:00:00+00:00 | 240 | 11-01-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-01-11T12:00:00+00:00 | 252 | 11-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-11T13:00:00+00:00 | 253 | 11-01-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-01-13T10:00:00+00:00 | 298 | 13-01-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-01-13T11:00:00+00:00 | 299 | 13-01-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T10:00:00+00:00 | 346 | 15-01-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T11:00:00+00:00 | 347 | 15-01-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T12:00:00+00:00 | 348 | 15-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T13:00:00+00:00 | 349 | 15-01-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T14:00:00+00:00 | 350 | 15-01-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T15:00:00+00:00 | 351 | 15-01-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T16:00:00+00:00 | 352 | 15-01-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T17:00:00+00:00 | 353 | 15-01-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T18:00:00+00:00 | 354 | 15-01-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T19:00:00+00:00 | 355 | 15-01-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T20:00:00+00:00 | 356 | 15-01-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T21:00:00+00:00 | 357 | 15-01-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T22:00:00+00:00 | 358 | 15-01-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-01-15T23:00:00+00:00 | 359 | 15-01-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T00:00:00+00:00 | 360 | 16-01-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T01:00:00+00:00 | 361 | 16-01-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T02:00:00+00:00 | 362 | 16-01-2023 | 03:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T03:00:00+00:00 | 363 | 16-01-2023 | 04:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T04:00:00+00:00 | 364 | 16-01-2023 | 05:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T05:00:00+00:00 | 365 | 16-01-2023 | 06:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T06:00:00+00:00 | 366 | 16-01-2023 | 07:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T07:00:00+00:00 | 367 | 16-01-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T08:00:00+00:00 | 368 | 16-01-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T09:00:00+00:00 | 369 | 16-01-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T10:00:00+00:00 | 370 | 16-01-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T11:00:00+00:00 | 371 | 16-01-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T12:00:00+00:00 | 372 | 16-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T13:00:00+00:00 | 373 | 16-01-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T14:00:00+00:00 | 374 | 16-01-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T15:00:00+00:00 | 375 | 16-01-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T16:00:00+00:00 | 376 | 16-01-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T17:00:00+00:00 | 377 | 16-01-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T18:00:00+00:00 | 378 | 16-01-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T19:00:00+00:00 | 379 | 16-01-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T20:00:00+00:00 | 380 | 16-01-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T21:00:00+00:00 | 381 | 16-01-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T22:00:00+00:00 | 382 | 16-01-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-01-16T23:00:00+00:00 | 383 | 16-01-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T00:00:00+00:00 | 384 | 17-01-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T01:00:00+00:00 | 385 | 17-01-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T02:00:00+00:00 | 386 | 17-01-2023 | 03:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T03:00:00+00:00 | 387 | 17-01-2023 | 04:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T04:00:00+00:00 | 388 | 17-01-2023 | 05:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T05:00:00+00:00 | 389 | 17-01-2023 | 06:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T06:00:00+00:00 | 390 | 17-01-2023 | 07:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T07:00:00+00:00 | 391 | 17-01-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T08:00:00+00:00 | 392 | 17-01-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T09:00:00+00:00 | 393 | 17-01-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T10:00:00+00:00 | 394 | 17-01-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T11:00:00+00:00 | 395 | 17-01-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T12:00:00+00:00 | 396 | 17-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T13:00:00+00:00 | 397 | 17-01-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T14:00:00+00:00 | 398 | 17-01-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T15:00:00+00:00 | 399 | 17-01-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T16:00:00+00:00 | 400 | 17-01-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T17:00:00+00:00 | 401 | 17-01-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T18:00:00+00:00 | 402 | 17-01-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T19:00:00+00:00 | 403 | 17-01-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T20:00:00+00:00 | 404 | 17-01-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T21:00:00+00:00 | 405 | 17-01-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T22:00:00+00:00 | 406 | 17-01-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-01-17T23:00:00+00:00 | 407 | 17-01-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-01-18T00:00:00+00:00 | 408 | 18-01-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T04:00:00+00:00 | 460 | 20-01-2023 | 05:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T05:00:00+00:00 | 461 | 20-01-2023 | 06:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T06:00:00+00:00 | 462 | 20-01-2023 | 07:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T07:00:00+00:00 | 463 | 20-01-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T08:00:00+00:00 | 464 | 20-01-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T09:00:00+00:00 | 465 | 20-01-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T10:00:00+00:00 | 466 | 20-01-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T11:00:00+00:00 | 467 | 20-01-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T12:00:00+00:00 | 468 | 20-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T13:00:00+00:00 | 469 | 20-01-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T14:00:00+00:00 | 470 | 20-01-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T15:00:00+00:00 | 471 | 20-01-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T16:00:00+00:00 | 472 | 20-01-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T17:00:00+00:00 | 473 | 20-01-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T18:00:00+00:00 | 474 | 20-01-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T19:00:00+00:00 | 475 | 20-01-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T20:00:00+00:00 | 476 | 20-01-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T21:00:00+00:00 | 477 | 20-01-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T22:00:00+00:00 | 478 | 20-01-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-01-20T23:00:00+00:00 | 479 | 20-01-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T00:00:00+00:00 | 480 | 21-01-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T01:00:00+00:00 | 481 | 21-01-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T02:00:00+00:00 | 482 | 21-01-2023 | 03:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T03:00:00+00:00 | 483 | 21-01-2023 | 04:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T04:00:00+00:00 | 484 | 21-01-2023 | 05:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T05:00:00+00:00 | 485 | 21-01-2023 | 06:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T06:00:00+00:00 | 486 | 21-01-2023 | 07:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T07:00:00+00:00 | 487 | 21-01-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T08:00:00+00:00 | 488 | 21-01-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T09:00:00+00:00 | 489 | 21-01-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T10:00:00+00:00 | 490 | 21-01-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T11:00:00+00:00 | 491 | 21-01-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T12:00:00+00:00 | 492 | 21-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T13:00:00+00:00 | 493 | 21-01-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T14:00:00+00:00 | 494 | 21-01-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T15:00:00+00:00 | 495 | 21-01-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T16:00:00+00:00 | 496 | 21-01-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T17:00:00+00:00 | 497 | 21-01-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T18:00:00+00:00 | 498 | 21-01-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T19:00:00+00:00 | 499 | 21-01-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T20:00:00+00:00 | 500 | 21-01-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T21:00:00+00:00 | 501 | 21-01-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T22:00:00+00:00 | 502 | 21-01-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-01-21T23:00:00+00:00 | 503 | 21-01-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T00:00:00+00:00 | 504 | 22-01-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T01:00:00+00:00 | 505 | 22-01-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T02:00:00+00:00 | 506 | 22-01-2023 | 03:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T03:00:00+00:00 | 507 | 22-01-2023 | 04:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T04:00:00+00:00 | 508 | 22-01-2023 | 05:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T05:00:00+00:00 | 509 | 22-01-2023 | 06:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T06:00:00+00:00 | 510 | 22-01-2023 | 07:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T07:00:00+00:00 | 511 | 22-01-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T08:00:00+00:00 | 512 | 22-01-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T09:00:00+00:00 | 513 | 22-01-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T10:00:00+00:00 | 514 | 22-01-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T11:00:00+00:00 | 515 | 22-01-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T12:00:00+00:00 | 516 | 22-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T13:00:00+00:00 | 517 | 22-01-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T14:00:00+00:00 | 518 | 22-01-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T15:00:00+00:00 | 519 | 22-01-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T16:00:00+00:00 | 520 | 22-01-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T17:00:00+00:00 | 521 | 22-01-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T18:00:00+00:00 | 522 | 22-01-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T19:00:00+00:00 | 523 | 22-01-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T20:00:00+00:00 | 524 | 22-01-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T21:00:00+00:00 | 525 | 22-01-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T22:00:00+00:00 | 526 | 22-01-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-01-22T23:00:00+00:00 | 527 | 22-01-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T00:00:00+00:00 | 528 | 23-01-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T01:00:00+00:00 | 529 | 23-01-2023 | 02:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T02:00:00+00:00 | 530 | 23-01-2023 | 03:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T03:00:00+00:00 | 531 | 23-01-2023 | 04:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T04:00:00+00:00 | 532 | 23-01-2023 | 05:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T05:00:00+00:00 | 533 | 23-01-2023 | 06:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T06:00:00+00:00 | 534 | 23-01-2023 | 07:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T07:00:00+00:00 | 535 | 23-01-2023 | 08:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T08:00:00+00:00 | 536 | 23-01-2023 | 09:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T09:00:00+00:00 | 537 | 23-01-2023 | 10:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T10:00:00+00:00 | 538 | 23-01-2023 | 11:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T11:00:00+00:00 | 539 | 23-01-2023 | 12:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T12:00:00+00:00 | 540 | 23-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T13:00:00+00:00 | 541 | 23-01-2023 | 14:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T14:00:00+00:00 | 542 | 23-01-2023 | 15:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T15:00:00+00:00 | 543 | 23-01-2023 | 16:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T16:00:00+00:00 | 544 | 23-01-2023 | 17:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T17:00:00+00:00 | 545 | 23-01-2023 | 18:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T18:00:00+00:00 | 546 | 23-01-2023 | 19:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T19:00:00+00:00 | 547 | 23-01-2023 | 20:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T20:00:00+00:00 | 548 | 23-01-2023 | 21:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T21:00:00+00:00 | 549 | 23-01-2023 | 22:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T22:00:00+00:00 | 550 | 23-01-2023 | 23:00 | (blank) |  | (blank) | (blank) |
| 2023-01-23T23:00:00+00:00 | 551 | 23-01-2023 | 24:00 | (blank) |  | (blank) | (blank) |
| 2023-01-24T00:00:00+00:00 | 552 | 24-01-2023 | 01:00 | (blank) |  | (blank) | (blank) |
| 2023-01-25T01:00:00+00:00 | 577 | 25-01-2023 | 02:00 | -0.06652 | -0.06652 | R | R |
| 2023-01-26T12:00:00+00:00 | 612 | 26-01-2023 | 13:00 | (blank) |  | (blank) | (blank) |
| 2023-01-26T13:00:00+00:00 | 613 | 26-01-2023 | 14:00 | (blank) |  | (blank) | (blank) |

The raw AURN status/value evidence is descriptive only; no mismatch cause is assumed. Any detected issue remains `UNRESOLVED` unless later documented as reviewed.

## Conflict register checks and status counts

| status | issues_or_checks |
| --- | --- |
| UNRESOLVED | 91 |
| PASS | 12 |

The complete date-level register, including timestamps and evidence, is in the conflict-register CSV.

## Supplementary daily common-record alignment

| date_utc | shift_hours | common_records | correlation | mae | rmse | bias | analysis_scope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | -1 | 23 | 0.965 | 8.2653 | 8.8742 | -8.2653 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-01 | 0 | 23 | 0.9203 | 7.4876 | 8.6569 | -7.3188 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-01 | 1 | 23 | 0.8112 | 7.6741 | 9.7567 | -6.7982 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-02 | -1 | 24 | 0.7712 | 12.7795 | 15.3101 | -10.4932 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-02 | 0 | 24 | 0.8499 | 10.6446 | 12.8243 | -8.9257 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-02 | 1 | 24 | 0.8481 | 9.6231 | 11.7692 | -7.3042 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-03 | -1 | 24 | 0.9527 | 5.4778 | 6.8408 | -1.3388 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-03 | 0 | 24 | 0.9366 | 7.4473 | 9.2778 | -3.9374 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-03 | 1 | 24 | 0.8919 | 9.2705 | 11.8324 | -6.177 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-04 | -1 | 24 | 0.8947 | 5.3251 | 6.1463 | 2.7454 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-04 | 0 | 24 | 0.8391 | 5.5104 | 6.5973 | 3.3607 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-04 | 1 | 24 | 0.7259 | 6.0477 | 7.2752 | 4.026 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-05 | -1 | 23 | 0.9616 | 4.564 | 6.0493 | -4.1106 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-05 | 0 | 23 | 0.8565 | 6.0755 | 7.7595 | -4.4266 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-05 | 1 | 23 | 0.5997 | 8.5767 | 10.9708 | -4.7947 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-06 | -1 | 22 | 0.6314 | 9.1497 | 11.6786 | -7.3158 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-06 | 0 | 22 | 0.6877 | 8.3945 | 11.0025 | -7.0422 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-06 | 1 | 22 | 0.4809 | 8.6752 | 12.2741 | -6.4828 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-07 | -1 | 24 | 0.5407 | 4.7515 | 6.5849 | -2.4253 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-07 | 0 | 24 | 0.5584 | 5.2461 | 6.7226 | -2.841 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-07 | 1 | 24 | 0.3658 | 6.1208 | 7.3908 | -3.0046 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-08 | -1 | 24 | 0.6761 | 7.8857 | 9.1486 | -7.8857 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-08 | 0 | 24 | 0.7528 | 7.709 | 8.7134 | -7.709 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-08 | 1 | 24 | 0.7546 | 7.7248 | 8.6926 | -7.6924 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-09 | -1 | 24 | 0.2842 | 8.5919 | 10.1741 | 2.4079 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-09 | 0 | 24 | 0.3587 | 7.6065 | 9.375 | 3.2581 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-09 | 1 | 24 | 0.3451 | 7.7178 | 9.1423 | 3.7543 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-10 | -1 | 23 | 0.0384 | 6.4864 | 7.415 | -0.6821 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-10 | 0 | 23 | 0.1205 | 6.1739 | 7.1515 | -1.1912 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-10 | 1 | 23 | -0.166 | 7.0301 | 8.9338 | -1.7971 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-11 | -1 | 18 | 0.7709 | 5.7145 | 6.5088 | -4.9339 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-11 | 0 | 18 | 0.7989 | 5.5081 | 6.0675 | -4.5043 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-11 | 1 | 18 | 0.7016 | 5.9761 | 6.7451 | -4.9081 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-12 | -1 | 24 | 0.9198 | 2.6164 | 3.2211 | -2.4345 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-12 | 0 | 24 | 0.9216 | 2.5613 | 3.1999 | -2.4282 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-12 | 1 | 24 | 0.8173 | 3.1126 | 4.0361 | -2.467 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-13 | -1 | 20 | 0.7595 | 8.751 | 9.5062 | -2.7821 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-13 | 0 | 20 | 0.763 | 8.1252 | 9.0217 | -2.1535 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-13 | 1 | 20 | 0.6947 | 8.3066 | 9.6097 | -1.573 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-14 | -1 | 24 | 0.8209 | 3.3909 | 4.2291 | 0.0149 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-14 | 0 | 24 | 0.8501 | 2.9225 | 3.7393 | -0.6317 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-14 | 1 | 24 | 0.7228 | 4.178 | 5.1079 | -1.1971 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-15 | -1 | 9 | 0.2514 | 6.9879 | 7.953 | -6.9879 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-15 | 0 | 9 | 0.6719 | 7.7418 | 7.9958 | -7.7418 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-15 | 1 | 9 | 0.598 | 7.7659 | 8.07 | -7.7659 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-16 | -1 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-16 | 0 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-16 | 1 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-17 | -1 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-17 | 0 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-17 | 1 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-18 | -1 | 22 | 0.7147 | 7.4017 | 8.7734 | 5.7626 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-18 | 0 | 22 | 0.9009 | 5.999 | 7.0364 | 5.6621 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-18 | 1 | 22 | 0.7971 | 6.5356 | 7.9948 | 5.6432 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-19 | -1 | 24 | 0.6749 | 5.7217 | 7.0613 | 1.9991 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-19 | 0 | 24 | 0.7852 | 4.9282 | 6.2907 | 2.1426 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-19 | 1 | 24 | 0.7031 | 5.3893 | 6.8653 | 2.0456 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-20 | -1 | 3 | 0.9293 | 15.3719 | 15.7039 | 15.3719 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-20 | 0 | 3 | 0.9316 | 8.9524 | 9.2738 | 8.9524 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-20 | 1 | 3 | 0.7012 | 5.476 | 5.5558 | 2.4553 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-21 | -1 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-21 | 0 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-21 | 1 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-22 | -1 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-22 | 0 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-22 | 1 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-23 | -1 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-23 | 0 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-23 | 1 | 0 |  |  |  |  | supplementary common-record diagnostic; not official daily validation |
| 2023-01-24 | -1 | 22 | 0.6027 | 20.1256 | 22.0629 | -20.1256 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-24 | 0 | 22 | 0.466 | 19.0333 | 22.0933 | -18.9629 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-24 | 1 | 22 | 0.3948 | 17.7493 | 21.7701 | -17.5848 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-25 | -1 | 21 | 0.4855 | 5.4524 | 9.3108 | 3.3136 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-25 | 0 | 21 | 0.7934 | 4.6619 | 6.2864 | 1.6956 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-25 | 1 | 21 | 0.8942 | 3.986 | 4.62 | -0.0015 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-26 | -1 | 20 | 0.4229 | 12.2393 | 14.243 | 12.1305 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-26 | 0 | 20 | 0.4986 | 12.0984 | 14.1697 | 11.9933 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-26 | 1 | 20 | 0.357 | 12.4556 | 14.8175 | 11.8702 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-27 | -1 | 24 | 0.9067 | 7.7801 | 10.1593 | 6.8197 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-27 | 0 | 24 | 0.8583 | 9.8966 | 12.0294 | 7.9132 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-27 | 1 | 24 | 0.7222 | 12.4359 | 15.2341 | 8.9249 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-28 | -1 | 24 | -0.5045 | 26.9406 | 31.1105 | -24.6716 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-28 | 0 | 24 | -0.497 | 27.2171 | 31.0785 | -25.0604 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-28 | 1 | 24 | -0.4779 | 28.0835 | 31.3995 | -25.7838 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-29 | -1 | 24 | 0.6004 | 15.9469 | 20.4404 | -14.7434 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-29 | 0 | 24 | 0.5483 | 16.1231 | 21.7894 | -15.8743 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-29 | 1 | 24 | 0.5235 | 16.7302 | 22.3616 | -16.2928 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-30 | -1 | 24 | 0.8722 | 13.3554 | 15.6419 | 10.1569 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-30 | 0 | 24 | 0.9132 | 13.8386 | 16.272 | 12.2004 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-30 | 1 | 24 | 0.8778 | 15.4467 | 18.0768 | 13.5143 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-31 | -1 | 23 | 0.7327 | 10.3075 | 13.6831 | 7.8694 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-31 | 0 | 23 | 0.5612 | 11.9589 | 14.9508 | 6.3098 | supplementary common-record diagnostic; not official daily validation |
| 2023-01-31 | 1 | 23 | 0.196 | 13.7044 | 17.4651 | 5.2541 | supplementary common-record diagnostic; not official daily validation |

These daily metrics are calculated on the per-day intersection of original CAMS timestamps valid at -1h, 0h, and +1h. They are separate from the existing official 0h daily validation.

## Supplementary outputs
- [data/processed/cams_aurn_o3_conflict_audit_january2023_unmatched_timestamps.csv](../data/processed/cams_aurn_o3_conflict_audit_january2023_unmatched_timestamps.csv)
- [data/processed/cams_aurn_o3_conflict_audit_january2023_alignment_common_records.csv](../data/processed/cams_aurn_o3_conflict_audit_january2023_alignment_common_records.csv)
- [data/processed/cams_aurn_o3_conflict_audit_january2023_alignment_common_summary.csv](../data/processed/cams_aurn_o3_conflict_audit_january2023_alignment_common_summary.csv)
- [data/processed/cams_aurn_o3_conflict_audit_january2023_daily_alignment.csv](../data/processed/cams_aurn_o3_conflict_audit_january2023_daily_alignment.csv)
- [data/processed/cams_aurn_o3_conflict_audit_january2023_conflict_register.csv](../data/processed/cams_aurn_o3_conflict_audit_january2023_conflict_register.csv)
