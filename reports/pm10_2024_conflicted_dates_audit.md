# 2024 PM10 Conflicted Timestamp and Coverage Audit

## Method

- CAMS reference cell: `(215,248)`.
- AURN station: CLL2 Bloomsbury.
- Exact UTC hour-start timestamps used.
- AURN records retained in this investigation, including unusable records.
- Adjacent-hour checks are diagnostic only; no timestamps were shifted.
- No imputation or replacement of missing AURN values.

## Overall findings

- CAMS-only timestamps: 529.
- Exact AURN source records present: 529.
- Gaps with a valid adjacent-hour observation: 10.
- Gaps with both adjacent hours valid: 3.

## Exclusion reasons

| Reason | Hours |
|---|---:|
| AURN status missing | 529 |

## Monthly gap summary

| Month | Unmatched | Exact AURN rows | Adjacent valid |
|---|---:|---:|---:|
| 01 | 38 | 38 | 1 |
| 02 | 4 | 4 | 3 |
| 03 | 1 | 1 | 1 |
| 06 | 1 | 1 | 1 |
| 08 | 2 | 2 | 2 |
| 11 | 444 | 444 | 1 |
| 12 | 39 | 39 | 1 |

## Interpretation

An adjacent-hour observation does not establish that the original timestamp is incorrect. No time shifts or substitutions were made. Unusable observations remain excluded from validation.
