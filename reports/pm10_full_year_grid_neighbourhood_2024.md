# 2024 PM10 Full-Year CAMS–AURN Grid Neighbourhood Analysis

## Method

- AURN station: CLL2 Bloomsbury.
- Official CAMS reference cell: `(215,248)`.
- Supplementary grid: 3×3 neighbourhood, rows 214–216 and columns 247–249.
- Matching: exact UTC hour-start timestamps.
- AURN inclusion: ratified (`R`), numeric, non-negative observations.
- No imputation, timestamp shifting, substitution, or bias correction.
- Error defined as CAMS minus AURN.
- Units: µg/m³.

## Coverage

- Exact matched hours: 8255.
- Expected calendar hours in 2024: 8784.
- Exact-match coverage: 93.98%.

## Annual metrics — all nine cells

| Cell | Matches | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| (214,247) | 8255 | 0.7311 | 3.8054 | 5.3728 | 0.1457 |
| (214,248) | 8255 | 0.7278 | 3.8974 | 5.4564 | 0.5819 |
| (214,249) | 8255 | 0.7308 | 3.8892 | 5.4057 | 0.4970 |
| (215,247) | 8255 | 0.7193 | 3.9938 | 5.5999 | 0.8298 |
| (215,248) | 8255 | 0.7164 | 4.0114 | 5.6374 | 0.8425 |
| (215,249) | 8255 | 0.7112 | 4.1450 | 5.7590 | 1.1841 |
| (216,247) | 8255 | 0.7186 | 3.8856 | 5.4903 | 0.1816 |
| (216,248) | 8255 | 0.7151 | 3.9071 | 5.5246 | 0.2051 |
| (216,249) | 8255 | 0.7066 | 4.0217 | 5.6350 | 0.5448 |

## Official reference cell

- Cell: `(215,248)`.
- Matched hours: 8255.
- Correlation: 0.7164.
- MAE: 4.0114 µg/m³.
- RMSE: 5.6374 µg/m³.
- Bias: 0.8425 µg/m³.

## Best supplementary neighbouring cells

- Lowest RMSE: (214,247), RMSE 5.3728.
- Lowest MAE: (214,247), MAE 3.8054.
- Highest correlation: (214,247), correlation 0.7311.

Neighbouring cells are sensitivity diagnostics only. The official reference cell is not replaced.

## Official cell — seasonal metrics

| Season | Matches | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| DJF | 2103 | 0.5535 | 4.6274 | 6.5738 | 2.1942 |
| JJA | 2205 | 0.6107 | 3.4561 | 4.5752 | 0.5538 |
| MAM | 2207 | 0.7999 | 3.6551 | 4.9891 | 0.6849 |
| SON | 1740 | 0.7757 | 4.4222 | 6.3596 | -0.2254 |

## Official cell — monthly metrics

| Month | Matches | Correlation | MAE | RMSE | Bias |
|---|---:|---:|---:|---:|---:|
| Jan | 706 | 0.5760 | 4.1381 | 5.4852 | 0.6930 |
| Feb | 692 | 0.7092 | 3.6991 | 4.9921 | 1.8475 |
| Mar | 743 | 0.8457 | 4.1468 | 5.6870 | 0.0958 |
| Apr | 720 | 0.4989 | 2.8505 | 3.7015 | 0.7874 |
| May | 744 | 0.7755 | 3.9428 | 5.3178 | 1.1739 |
| Jun | 719 | 0.3792 | 3.5768 | 4.7459 | 0.1310 |
| Jul | 744 | 0.6545 | 3.1301 | 4.3182 | 0.9460 |
| Aug | 742 | 0.6529 | 3.6661 | 4.6564 | 0.5701 |
| Sep | 720 | 0.8224 | 4.2562 | 6.2988 | -0.4526 |
| Oct | 744 | 0.5741 | 4.0545 | 5.6196 | -0.5607 |
| Nov | 276 | 0.6773 | 5.8467 | 8.1455 | 1.2713 |
| Dec | 705 | 0.4821 | 6.0287 | 8.6208 | 4.0379 |

## Interpretation notes

Monthly and seasonal metrics are calculated independently from their respective matched observations. Annual metrics are pooled across all valid matched hourly observations.

Daily statistics are supplied as a separate output for the official cell. They are descriptive and do not replace the hourly validation metrics.
