# Held-out classifier evaluation

- Model: `gemini-3.5-flash-lite`
- Date: 2026-12-06T19:16:35-06:00
- Dataset: `data/tickets_test.jsonl`
- n: 15
- Errors: 0 (counted as wrong; ticket ids: none)

## Per-field accuracy

| Field | Accuracy | Correct | n |
| --- | --- | --- | --- |
| category | 1.000 | 15 | 15 |
| urgency | 0.600 | 9 | 15 |
| is_bug | 0.867 | 13 | 15 |

## Per-class precision / recall / F1

### category

| Class | Precision | Recall | F1 | Support |
| --- | --- | --- | --- | --- |
| billing | 1.000 | 1.000 | 1.000 | 2 |
| account_access | 1.000 | 1.000 | 1.000 | 2 |
| integrations | 1.000 | 1.000 | 1.000 | 2 |
| scheduling | 1.000 | 1.000 | 1.000 | 2 |
| mobile_app | 1.000 | 1.000 | 1.000 | 2 |
| data_import | 1.000 | 1.000 | 1.000 | 2 |
| api | 1.000 | 1.000 | 1.000 | 2 |
| general | 1.000 | 1.000 | 1.000 | 1 |

### urgency

| Class | Precision | Recall | F1 | Support |
| --- | --- | --- | --- | --- |
| low | 0.500 | 0.600 | 0.545 | 5 |
| medium | 0.333 | 0.200 | 0.250 | 5 |
| high | 0.800 | 1.000 | 0.889 | 4 |
| critical | 1.000 | 1.000 | 1.000 | 1 |

### is_bug

| Class | Precision | Recall | F1 | Support |
| --- | --- | --- | --- | --- |
| true | 0.667 | 1.000 | 0.800 | 4 |
| false | 1.000 | 0.818 | 0.900 | 11 |

## Category confusion

| gold \ pred | billing | account_access | integrations | scheduling | mobile_app | data_import | api | general | (error) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| billing | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| account_access | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| integrations | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| scheduling | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| mobile_app | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| data_import | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |
| api | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| general | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |

Mismatches (including errors):

- none
