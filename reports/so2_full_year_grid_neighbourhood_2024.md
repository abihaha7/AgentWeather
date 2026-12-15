# 2024 SO2 Full-Year CAMS-AURN Grid Neighbourhood Analysis

## Methodology

- CAMS Europe air-quality validated reanalysis, ensemble SO2.
- AURN CLL2 Bloomsbury ratified observations only.
- AURN status R, numeric and nonnegative values only.
- Exact UTC hour-start timestamp matching.
- No imputation, timestamp shifting or station substitution.
- Official CAMS cell: row 215, column 248.
- Neighbourhood: rows 214-216, columns 247-249.
- Units: µg/m³.
- Neighbouring cells are sensitivity diagnostics only.

## Coverage

- Total 2024 calendar hours: 8,784
- Valid CLL2 AURN SO2 observations: 7382
- Exact matched hours: 7382
- Matched coverage: 84.04%
- December: zero valid CLL2 SO2 observations; zero matches.

## Annual metrics: all nine cells

|   row |   col | is_official_cell   |    n |   correlation |   mae_ug_m3 |   rmse_ug_m3 |   bias_ug_m3 |
|------:|------:|:-------------------|-----:|--------------:|------------:|-------------:|-------------:|
|   214 |   247 | False              | 7382 |     0.111566  |    0.853905 |      1.2973  |     0.578119 |
|   214 |   248 | False              | 7382 |     0.0925201 |    1.05063  |      1.53894 |     0.84635  |
|   214 |   249 | False              | 7382 |     0.0866166 |    1.02482  |      1.50058 |     0.82262  |
|   215 |   247 | False              | 7382 |     0.110648  |    0.96244  |      1.41099 |     0.730541 |
|   215 |   248 | True               | 7382 |     0.101896  |    1.07465  |      1.55448 |     0.881294 |
|   215 |   249 | False              | 7382 |     0.0877068 |    1.16318  |      1.66249 |     0.997969 |
|   216 |   247 | False              | 7382 |     0.107843  |    0.716018 |      1.10806 |     0.371201 |
|   216 |   248 | False              | 7382 |     0.105489  |    0.776266 |      1.18191 |     0.472975 |
|   216 |   249 | False              | 7382 |     0.0891216 |    0.85262  |      1.26961 |     0.59679  |

## Official cell annual result: (215,248)

- Matched observations: 7382
- Correlation: 0.101896
- MAE: 1.074655 µg/m³
- RMSE: 1.554477 µg/m³
- Bias: 0.881294 µg/m³

## Best RMSE cell (diagnostic only)

- Cell: (216,247)
- RMSE: 1.108060 µg/m³
- This does not replace the predefined official cell (215,248).

## Monthly metrics: official cell

|   month |   row |   col | is_official_cell   |   n |   correlation |   mae_ug_m3 |   rmse_ug_m3 |   bias_ug_m3 |
|--------:|------:|------:|:-------------------|----:|--------------:|------------:|-------------:|-------------:|
|       1 |   215 |   248 | True               | 740 |     0.267262  |    1.72426  |     2.17271  |     1.53958  |
|       2 |   215 |   248 | True               | 660 |     0.0571382 |    1.08882  |     1.47627  |     0.785014 |
|       3 |   215 |   248 | True               | 738 |     0.200405  |    1.28058  |     1.62643  |     1.19491  |
|       4 |   215 |   248 | True               | 719 |    -0.0224945 |    0.786273 |     1.05414  |     0.567914 |
|       5 |   215 |   248 | True               | 742 |     0.385713  |    0.853895 |     1.0716   |     0.831006 |
|       6 |   215 |   248 | True               | 718 |     0.0270977 |    0.655158 |     0.857523 |     0.253315 |
|       7 |   215 |   248 | True               | 658 |     0.165784  |    0.60581  |     1.88871  |     0.155879 |
|       8 |   215 |   248 | True               | 710 |     0.159587  |    0.462747 |     0.653977 |     0.111687 |
|       9 |   215 |   248 | True               | 686 |     0.146575  |    1.04416  |     1.25377  |     1.03462  |
|      10 |   215 |   248 | True               | 737 |     0.344148  |    1.53158  |     1.81786  |     1.51564  |
|      11 |   215 |   248 | True               | 274 |     0.129773  |    2.74412  |     3.0865   |     2.74094  |
|      12 |   215 |   248 | True               |   0 |   nan         |  nan        |   nan        |   nan        |

## Seasonal metrics: official cell

| season   |   row |   col | is_official_cell   |    n |   correlation |   mae_ug_m3 |   rmse_ug_m3 |   bias_ug_m3 |
|:---------|------:|------:|:-------------------|-----:|--------------:|------------:|-------------:|-------------:|
| DJF      |   215 |   248 | True               | 1400 |      0.156861 |    1.4247   |      1.87687 |     1.18386  |
| MAM      |   215 |   248 | True               | 2199 |      0.196805 |    0.974985 |      1.28007 |     0.867111 |
| JJA      |   215 |   248 | True               | 2086 |      0.118883 |    0.574102 |      1.23447 |     0.174375 |
| SON      |   215 |   248 | True               | 1697 |      0.350847 |    1.53032  |      1.89968 |     1.51903  |

## Interpretation notes

Metrics are calculated only on exact matched observations. December is retained as a zero-match month and is not imputed. The low correlation observed in the monthly validation should be reported as a validation finding rather than corrected through timestamp changes, station substitution or post-hoc adjustment.
