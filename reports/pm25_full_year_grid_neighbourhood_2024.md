# CAMS–AURN PM2.5 Full-Year Grid-Neighbourhood Validation — 2024

## Method

- AURN station: CLL2 Bloomsbury.
- AURN PM2.5 value/status columns: 17/18 (zero-based).
- AURN timestamps are GMT hour-ending.
- AURN 24:00 records are normalized to midnight on the following date.
- One hour is subtracted from AURN timestamps to obtain hour-start timestamps.
- AURN timestamps are localized to UTC.
- CAMS timestamps are not shifted.
- Only ratified (R), numeric, non-negative AURN observations are retained.
- Matching uses identical UTC hourly timestamps only.
- No AURN observations are imputed.
- CAMS original reference cell: (215,248).
- Eight neighbouring cells are sensitivity diagnostics only.
- Monthly CAMS timestamps are checked against the expected hourly sequence.
- 2024 leap-year February is expected to contain 696 hourly records.
- Each monthly archive is extracted and processed separately.

## Coverage summary

- Calendar-year hours: 8784
- Ratified AURN observations: 8255
- Matched hours: 8255
- Matched coverage of calendar-year hours: 93.98%
- CAMS hours without ratified AURN match: 529
- Ratified AURN hours without CAMS timestamp: 0

## Monthly coverage audit

```
 year  month month_name  expected_cams_hours  cams_hours  cams_missing_values_original_cell  aurn_parsed_source_rows  aurn_ratified_valid_hours  aurn_unusable_source_rows  matched_hours  cams_hours_without_ratified_aurn_match  cams_hours_with_raw_aurn_record_but_unusable  cams_hours_with_no_exact_aurn_record  ratified_aurn_hours_without_cams_timestamp  matched_coverage_of_calendar_hours_pct
 2024      1    January                  744         744                                  0                      744                        706                         38            706                                      38                                            38                                     0                                           0                               94.892473
 2024      2   February                  696         696                                  0                      696                        692                          4            692                                       4                                             4                                     0                                           0                               99.425287
 2024      3      March                  744         744                                  0                      744                        743                          1            743                                       1                                             1                                     0                                           0                               99.865591
 2024      4      April                  720         720                                  0                      720                        720                          0            720                                       0                                             0                                     0                                           0                              100.000000
 2024      5        May                  744         744                                  0                      744                        744                          0            744                                       0                                             0                                     0                                           0                              100.000000
 2024      6       June                  720         720                                  0                      720                        719                          1            719                                       1                                             1                                     0                                           0                               99.861111
 2024      7       July                  744         744                                  0                      744                        744                          0            744                                       0                                             0                                     0                                           0                              100.000000
 2024      8     August                  744         744                                  0                      744                        742                          2            742                                       2                                             2                                     0                                           0                               99.731183
 2024      9  September                  720         720                                  0                      720                        720                          0            720                                       0                                             0                                     0                                           0                              100.000000
 2024     10    October                  744         744                                  0                      744                        744                          0            744                                       0                                             0                                     0                                           0                              100.000000
 2024     11   November                  720         720                                  0                      720                        276                        444            276                                     444                                           444                                     0                                           0                               38.333333
 2024     12   December                  744         744                                  0                      744                        705                         39            705                                      39                                            39                                     0                                           0                               94.758065
```

## Annual metrics — all nine grid cells

```
   cell  latitude  longitude  original_cell  matched_records  correlation    mae   rmse   bias
214,247   51.4500    -0.2500          False             8255       0.8072 2.3514 3.4980 0.7595
214,248   51.4500    -0.1500          False             8255       0.8055 2.4688 3.6071 1.0442
214,249   51.4500    -0.0500          False             8255       0.8065 2.4646 3.5638 0.9870
215,247   51.5500    -0.2500          False             8255       0.7975 2.4980 3.7117 1.0893
215,248   51.5500    -0.1500           True             8255       0.7968 2.5629 3.7509 1.2014
215,249   51.5500    -0.0500          False             8255       0.7937 2.6630 3.8362 1.3587
216,247   51.6500    -0.2500          False             8255       0.7922 2.4033 3.5883 0.6836
216,248   51.6500    -0.1500          False             8255       0.7892 2.4457 3.6303 0.7447
216,249   51.6500    -0.0500          False             8255       0.7854 2.5225 3.7142 0.9212
```

## Seasonal metrics — all nine grid cells

```
season    cell  matched_records  correlation    mae   rmse   bias
   DJF 214,247             2103       0.6371 2.7922 4.1340 1.4601
   DJF 214,248             2103       0.6440 2.9613 4.3237 1.8091
   DJF 214,249             2103       0.6480 2.9062 4.1717 1.7175
   DJF 215,247             2103       0.6287 3.0355 4.5490 1.8924
   DJF 215,248             2103       0.6346 3.0566 4.5409 1.9742
   DJF 215,249             2103       0.6374 3.2105 4.6234 2.2090
   DJF 216,247             2103       0.6195 2.7699 4.1539 1.2980
   DJF 216,248             2103       0.6227 2.8257 4.2060 1.4054
   DJF 216,249             2103       0.6189 2.9637 4.3431 1.6800
   MAM 214,247             2207       0.8568 2.3087 3.4084 0.4912
   MAM 214,248             2207       0.8519 2.4239 3.5060 0.7424
   MAM 214,249             2207       0.8462 2.4521 3.5524 0.6857
   MAM 215,247             2207       0.8408 2.4873 3.6399 0.8127
   MAM 215,248             2207       0.8368 2.5608 3.6997 0.8966
   MAM 215,249             2207       0.8264 2.6663 3.8407 1.0358
   MAM 216,247             2207       0.8283 2.4897 3.7065 0.5373
   MAM 216,248             2207       0.8243 2.5307 3.7516 0.5706
   MAM 216,249             2207       0.8171 2.6061 3.8531 0.7262
   JJA 214,247             2205       0.7410 1.7857 2.5185 0.8307
   JJA 214,248             2205       0.7393 1.9064 2.6494 1.0751
   JJA 214,249             2205       0.7409 1.9103 2.6117 1.0595
   JJA 215,247             2205       0.7395 1.8945 2.6539 1.0312
   JJA 215,248             2205       0.7337 1.9894 2.7555 1.1916
   JJA 215,249             2205       0.7296 2.0681 2.8186 1.2971
   JJA 216,247             2205       0.7384 1.7899 2.4913 0.7426
   JJA 216,248             2205       0.7346 1.8191 2.5354 0.8024
   JJA 216,249             2205       0.7302 1.8654 2.6112 0.9134
   SON 214,247             1740       0.8611 2.5896 3.8239 0.1628
   SON 214,248             1740       0.8634 2.6430 3.8273 0.4636
   SON 214,249             1740       0.8632 2.6492 3.8174 0.3944
   SON 215,247             1740       0.8645 2.6269 3.8235 0.5429
   SON 215,248             1740       0.8640 2.6958 3.8526 0.6665
   SON 215,249             1740       0.8633 2.7509 3.8995 0.8186
   SON 216,247             1740       0.8561 2.6282 3.8655 0.0517
   SON 216,248             1740       0.8541 2.6727 3.8916 0.0938
   SON 216,249             1740       0.8545 2.7160 3.8961 0.2615
```

## Monthly metrics — all nine grid cells

```
 month month_name    cell  matched_records  correlation    mae   rmse    bias
     1    January 214,247              706       0.5610 2.7671 3.8245  0.7202
     1    January 214,248              706       0.5591 2.8690 3.9650  1.1110
     1    January 214,249              706       0.5637 2.8336 3.8983  1.0109
     1    January 215,247              706       0.5646 2.8239 3.9484  1.0635
     1    January 215,248              706       0.5895 2.7413 3.8042  1.0646
     1    January 215,249              706       0.5821 2.9211 4.0084  1.3861
     1    January 216,247              706       0.5748 2.6067 3.6168  0.3187
     1    January 216,248              706       0.5884 2.6065 3.5745  0.3892
     1    January 216,249              706       0.5813 2.6833 3.7074  0.6993
     2   February 214,247              692       0.7372 2.0864 2.9617  1.3011
     2   February 214,248              692       0.7478 2.2602 3.1476  1.5951
     2   February 214,249              692       0.7413 2.2426 3.0784  1.5419
     2   February 215,247              692       0.7363 2.3404 3.2683  1.7381
     2   February 215,248              692       0.7373 2.4424 3.3366  1.8734
     2   February 215,249              692       0.7278 2.5780 3.4637  2.0510
     2   February 216,247              692       0.6995 2.2803 3.2690  1.5144
     2   February 216,248              692       0.6977 2.3376 3.3077  1.5923
     2   February 216,249              692       0.6922 2.4579 3.4046  1.7685
     3      March 214,247              743       0.8800 2.6749 4.2067 -0.3684
     3      March 214,248              743       0.8784 2.7198 4.2094 -0.1238
     3      March 214,249              743       0.8742 2.7645 4.2792 -0.1809
     3      March 215,247              743       0.8773 2.7395 4.2264  0.0344
     3      March 215,248              743       0.8753 2.8078 4.2599  0.1295
     3      March 215,249              743       0.8644 2.9191 4.4097  0.2840
     3      March 216,247              743       0.8698 2.8482 4.3670 -0.1801
     3      March 216,248              743       0.8668 2.9009 4.4049 -0.1340
     3      March 216,249              743       0.8642 2.9320 4.4278  0.0144
     4      April 214,247              720       0.5744 1.7719 2.3327  0.8249
     4      April 214,248              720       0.5653 1.8703 2.4369  1.0167
     4      April 214,249              720       0.5550 1.8779 2.4412  0.9855
     4      April 215,247              720       0.5362 1.8545 2.4555  0.9369
     4      April 215,248              720       0.5366 1.8627 2.4510  0.9574
     4      April 215,249              720       0.5079 1.9314 2.5619  1.0701
     4      April 216,247              720       0.4499 1.8093 2.4977  0.6887
     4      April 216,248              720       0.4406 1.8066 2.5159  0.6792
     4      April 216,249              720       0.4272 1.8648 2.6012  0.7960
     5        May 214,247              744       0.8469 2.4624 3.3944  1.0269
     5        May 214,248              744       0.8382 2.6642 3.6084  1.3419
     5        May 214,249              744       0.8286 2.6958 3.6579  1.2610
     5        May 215,247              744       0.8120 2.8478 3.9533  1.4699
     5        May 215,248              744       0.8013 2.9897 4.0827  1.6037
     5        May 215,249              744       0.7917 3.1251 4.2410  1.7536
     5        May 216,247              744       0.7915 2.7902 3.9585  1.1073
     5        May 216,248              744       0.7861 2.8616 4.0309  1.1693
     5        May 216,249              744       0.7750 2.9982 4.2325  1.3694
     6       June 214,247              719       0.5623 1.7949 2.5721  0.5536
     6       June 214,248              719       0.5641 1.9067 2.6824  0.8340
     6       June 214,249              719       0.5817 1.8973 2.5858  0.8236
     6       June 215,247              719       0.5612 1.8407 2.6593  0.7091
     6       June 215,248              719       0.5552 1.9285 2.7514  0.8921
     6       June 215,249              719       0.5630 2.0031 2.7836  1.0329
     6       June 216,247              719       0.5621 1.7246 2.4514  0.3465
     6       June 216,248              719       0.5671 1.7334 2.4676  0.4119
     6       June 216,249              719       0.5762 1.7594 2.5195  0.5679
     7       July 214,247              744       0.7911 1.5873 2.2165  1.1576
     7       July 214,248              744       0.7908 1.7366 2.3771  1.3890
     7       July 214,249              744       0.7923 1.7239 2.3356  1.3739
     7       July 215,247              744       0.8056 1.7042 2.3350  1.3557
     7       July 215,248              744       0.8015 1.8176 2.4564  1.5173
     7       July 215,249              744       0.7940 1.8977 2.5272  1.6082
     7       July 216,247              744       0.7941 1.5118 2.0098  1.0392
     7       July 216,248              744       0.7886 1.5680 2.1115  1.1211
     7       July 216,249              744       0.7857 1.6330 2.1978  1.2189
     8     August 214,247              742       0.7893 1.9757 2.7409  0.7714
     8     August 214,248              742       0.7856 2.0765 2.8674  0.9940
     8     August 214,249              742       0.7789 2.1098 2.8845  0.9730
     8     August 215,247              742       0.7802 2.1376 2.9344  1.0178
     8     August 215,248              742       0.7742 2.2206 3.0296  1.1552
     8     August 215,249              742       0.7656 2.3018 3.1140  1.2414
     8     August 216,247              742       0.7702 2.1320 2.9276  0.8289
     8     August 216,248              742       0.7661 2.1540 2.9551  0.8612
     8     August 216,249              742       0.7567 2.2011 3.0443  0.9418
     9  September 214,247              720       0.8960 2.2739 3.2866  0.3191
     9  September 214,248              720       0.8981 2.3357 3.3045  0.6770
     9  September 214,249              720       0.8975 2.3519 3.3115  0.6765
     9  September 215,247              720       0.8831 2.4099 3.5064  0.6304
     9  September 215,248              720       0.8873 2.4582 3.4860  0.8146
     9  September 215,249              720       0.8838 2.5772 3.6054  1.0782
     9  September 216,247              720       0.8673 2.4828 3.6713  0.2961
     9  September 216,248              720       0.8708 2.4912 3.6340  0.3728
     9  September 216,249              720       0.8729 2.5459 3.6350  0.6009
    10    October 214,247              744       0.6895 2.2484 3.1365  0.0025
    10    October 214,248              744       0.6824 2.3152 3.1901  0.2212
    10    October 214,249              744       0.6781 2.3110 3.1767  0.1359
    10    October 215,247              744       0.7187 2.2749 3.1099  0.4652
    10    October 215,248              744       0.7058 2.3257 3.1668  0.5498
    10    October 215,249              744       0.7082 2.3434 3.1637  0.6244
    10    October 216,247              744       0.7098 2.1748 2.9969  0.1398
    10    October 216,248              744       0.7067 2.2064 3.0191  0.1873
    10    October 216,249              744       0.7144 2.2279 2.9875  0.3032
    11   November 214,247              276       0.7165 4.3329 6.1227  0.1872
    11   November 214,248              276       0.7275 4.3285 6.0356  0.5606
    11   November 214,249              276       0.7295 4.3362 6.0051  0.3555
    11   November 215,247              276       0.7476 4.1418 5.8324  0.5237
    11   November 215,248              276       0.7448 4.3134 5.9022  0.5951
    11   November 215,249              276       0.7459 4.3026 5.9138  0.6648
    11   November 216,247              276       0.7430 4.2294 5.9017 -0.8231
    11   November 216,248              276       0.7323 4.4030 6.0380 -0.8860
    11   November 216,249              276       0.7236 4.4758 6.0967 -0.7362
    12   December 214,247              705       0.6708 3.5102 5.2651  2.3570
    12   December 214,248              705       0.6790 3.7418 5.5043  2.7184
    12   December 214,249              705       0.6867 3.6302 5.2338  2.5975
    12   December 215,247              705       0.6651 3.9297 5.9692  2.8740
    12   December 215,248              705       0.6693 3.9752 6.0073  2.9839
    12   December 215,249              705       0.6748 4.1211 5.9915  3.1883
    12   December 216,247              705       0.6586 3.4138 5.2804  2.0662
    12   December 216,248              705       0.6642 3.5244 5.4070  2.2396
    12   December 216,249              705       0.6591 3.7409 5.5790  2.5752
```

## Interpretation

- Official original cell (215,248) RMSE: 3.7509 µg/m³.
- Lowest-RMSE cell in the nine-cell sensitivity analysis: 214,247 (RMSE 3.4980 µg/m³).
- The lowest-RMSE neighbouring cell is diagnostic only; the official reference remains (215,248).

## Output files

- Matched hourly nine-cell data: data\processed\cams_aurn_pm25_grid_2024_hourly_matched.csv
- Monthly coverage audit: data\processed\cams_aurn_pm25_2024_monthly_coverage_audit.csv
- Annual grid metrics: data\processed\cams_aurn_pm25_2024_annual_grid_metrics.csv
- Seasonal grid metrics: data\processed\cams_aurn_pm25_2024_seasonal_grid_metrics.csv
- Monthly grid metrics: data\processed\cams_aurn_pm25_2024_monthly_grid_metrics.csv
- CAMS unmatched hours: data\processed\cams_aurn_pm25_2024_unmatched_cams_hours.csv
- Ratified AURN unmatched hours: data\processed\cams_aurn_pm25_2024_unmatched_ratified_aurn_hours.csv

## Limitations

- This is a CAMS reanalysis-to-monitor comparison, not a forecast-skill evaluation.
- The comparison uses one AURN monitoring station and a nine-cell CAMS neighbourhood.
- Differences can reflect spatial representativeness, reanalysis error, station coverage and measurement differences.
- Metrics describe only timestamps with valid exact matches.

## Integrity

- No imputation was performed.
- No CAMS timestamps were shifted.
- Original CAMS archives were not modified.
- Original AURN source data were not modified.
- No neighbouring cell was substituted for the official reference cell.
