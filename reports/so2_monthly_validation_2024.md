# 2024 SO2 Monthly CAMS-AURN Validation

## Method

- CAMS Europe air-quality validated reanalysis, ensemble SO2.
- AURN CLL2 Bloomsbury, ratified status R observations only.
- Negative and non-numeric AURN values excluded.
- Exact UTC hour-start timestamp matching only.
- No imputation, timestamp shifting, or station substitution.
- Official CAMS grid cell: row 215, column 248.
- Units: µg/m³.

## Annual coverage

- CAMS hours: 8784
- Valid AURN observations: 7382
- Exact matched hours: 7382
- Matched coverage of CAMS hours: 84.04%
- CAMS-only hours: 1402
- AURN-only hours: 0

## Pooled official-cell metrics

- Correlation: 0.101896
- MAE: 1.074655 µg/m³
- RMSE: 1.554477 µg/m³
- Bias (CAMS − AURN): 0.881294 µg/m³

## Monthly results

|   year |   month | month_name   |   cams_hours |   valid_aurn_hours |   matched_hours |   cams_only_hours |   aurn_only_hours |   correlation |   mae_ug_m3 |   rmse_ug_m3 |   bias_ug_m3 |
|-------:|--------:|:-------------|-------------:|-------------------:|----------------:|------------------:|------------------:|--------------:|------------:|-------------:|-------------:|
|   2024 |       1 | January      |          744 |                740 |             740 |                 4 |                 0 |     0.267262  |    1.72426  |     2.17271  |     1.53958  |
|   2024 |       2 | February     |          696 |                660 |             660 |                36 |                 0 |     0.0571382 |    1.08882  |     1.47627  |     0.785014 |
|   2024 |       3 | March        |          744 |                738 |             738 |                 6 |                 0 |     0.200405  |    1.28058  |     1.62643  |     1.19491  |
|   2024 |       4 | April        |          720 |                719 |             719 |                 1 |                 0 |    -0.0224945 |    0.786273 |     1.05414  |     0.567914 |
|   2024 |       5 | May          |          744 |                742 |             742 |                 2 |                 0 |     0.385713  |    0.853895 |     1.0716   |     0.831006 |
|   2024 |       6 | June         |          720 |                718 |             718 |                 2 |                 0 |     0.0270977 |    0.655158 |     0.857523 |     0.253315 |
|   2024 |       7 | July         |          744 |                658 |             658 |                86 |                 0 |     0.165784  |    0.60581  |     1.88871  |     0.155879 |
|   2024 |       8 | August       |          744 |                710 |             710 |                34 |                 0 |     0.159587  |    0.462747 |     0.653977 |     0.111687 |
|   2024 |       9 | September    |          720 |                686 |             686 |                34 |                 0 |     0.146575  |    1.04416  |     1.25377  |     1.03462  |
|   2024 |      10 | October      |          744 |                737 |             737 |                 7 |                 0 |     0.344148  |    1.53158  |     1.81786  |     1.51564  |
|   2024 |      11 | November     |          720 |                274 |             274 |               446 |                 0 |     0.129773  |    2.74412  |     3.0865   |     2.74094  |
|   2024 |      12 | December     |          744 |                  0 |               0 |               744 |                 0 |   nan         |  nan        |   nan        |   nan        |

## December coverage note

December contains 744 CAMS hours, 0 valid CLL2 AURN observations, and 0 exact matches. No missing December AURN observations were imputed or replaced with MY1 measurements.
