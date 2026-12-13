# Key Test Cases

| # | Scenario | How the project tests it | Expected result |
|---|---|---|---|
| 1 | Imbalanced classes | Compare fraud count with total count and fraud percentage | Fraud is a very small minority; accuracy alone would look misleadingly high, so precision and recall are reported |
| 2 | Duplicate transactions | `duplicated(subset=['transaction_id'])` and full-row duplicate check | Duplicate IDs are removed; the data-quality report records how many were removed |
| 3 | Midnight edge case | Parse timestamps, create `hour`, `date`, and `is_midnight_window` (23:50–00:10) | Transactions on both sides of midnight keep the correct calendar date and hour; no negative or missing time gaps |
| 4 | High-value transactions | Rule 1: amount ≥ 99th percentile | A small group of very large transactions is flagged; some are fraud and some are legitimate |
| 5 | Multiple transactions in a short interval | Rule 2: ≥ 3 transactions per cardholder in a rolling 10-minute window | Burst activity is flagged even when each individual amount looks normal |
| 6 | Missing and invalid values | Coerce amount and timestamp, drop unusable rows, fill missing cardholder with `UNKNOWN` | Invalid rows do not crash the script; counts are written to `data_quality_report.csv` |
| 7 | Rule comparison | Cross-tab actual `is_fraud` against `flagged_fraud` | TP, FP, TN and FN reconcile exactly to the total row count |
| 8 | Python vs SQL reconciliation | Same thresholds and rule definitions in both scripts | KPI totals match; boundary counts may differ by a few rows at the exact 10-minute edge |
| 9 | Empty or tiny input | Script reports a clear error if required columns are absent | User gets an actionable message rather than a silent wrong answer |

## Midnight test detail

A transaction at `2024-03-01 00:05:00` belongs to 1 March, not 29 February. The pipeline uses a true datetime type and extracts `date` and `hour` after parsing. The SQL view uses `TRUNC(transaction_ts)` and `EXTRACT(HOUR FROM transaction_ts)`, which follow Oracle datetime rules.

## Duplicate policy

The project removes exact duplicate `transaction_id` rows and keeps the first occurrence. It never removes rows merely because two different transactions share an amount, merchant or timestamp.
