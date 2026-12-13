# Insights Summary

> **Important:** The figures below are generated from the included synthetic smoke-test file to prove the pipeline works. They are not Kaggle dataset results. Replace this section with the output of `python/fraud_analysis.py --input data/synthetic_transactions.csv --output outputs` before submission.

## What the analysis answers

1. **Class imbalance:** Fraud is a tiny share of transactions. A model that predicts "normal" for everything would look accurate but catch zero fraud, so the project reports precision and recall instead of accuracy.
2. **Amount pattern:** Fraudulent transactions tend to sit in the upper tail of the amount distribution, but many high-value transactions are legitimate. High value alone is not enough.
3. **Time pattern:** Fraud is not evenly spread across the day. The hour table shows where alerts concentrate, which helps schedule review staff.
4. **Velocity pattern:** Several cards show bursts of transactions inside a 10-minute window. These are easy to miss when each transaction is reviewed individually.
5. **Rule trade-off:** The combined rule catches more fraud than any single rule, but it also raises false positives. The confusion matrix makes that trade-off visible.


## Verified smoke-test snapshot

| Metric | Value |
|---|---|
| Cleaned transactions | 5,078 |
| Fraudulent transactions | 78 |
| Fraud percentage | 1.536% |
| Fraud amount | 164,511.97 |
| Precision | 85.71% |
| Recall | 100.00% |
| F1 score | 92.31% |
| Flagged transactions | 91 |

The unusually strong recall is caused by the smoke-test design: every injected fraud has either a very high amount, a burst pattern or both. Real Kaggle data will produce a more realistic trade-off. Treat this table as a pipeline check only.

## How to write the final insight section

After running on the real Kaggle file, report:

- Total transactions and fraud percentage.
- The three highest-fraud merchant categories.
- The peak fraud hour.
- The number and share of fraud cases caught by each rule.
- Overall precision, recall and F1.
- The estimated review workload: flagged transactions per 1,000 transactions.
- One recommendation: tune the high-value threshold, add a merchant-risk rule, or require a second signal before alerting.

Do not copy the sample numbers into the final report.
