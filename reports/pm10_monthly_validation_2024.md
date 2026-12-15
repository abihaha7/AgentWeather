# 2024 PM10 Monthly CAMS–AURN Validation

## Method

- Official CAMS reference cell: `(215,248)`.
- AURN station: CLL2 Bloomsbury.
- Matching: exact UTC hour-start timestamps only.
- AURN inclusion: ratified (`R`), numeric, non-negative observations.
- No imputation, timestamp shifting, or bias correction.
- Error defined as CAMS minus AURN.
- Units: µg/m³.

## Monthly results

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

## Notes

Monthly results are calculated independently. The annual pooled analysis will be calculated separately from all valid matched hourly observations.
