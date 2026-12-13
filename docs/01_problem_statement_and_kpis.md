# Problem Statement and KPI Definitions

## Problem statement

Credit card fraud is rare but expensive. A bank needs a simple, transparent first-line system that can surface suspicious transactions for review without drowning investigators in false alerts. This project analyses six months of card transactions, identifies unusual amount, timing and velocity patterns, applies three rule-based checks, and measures how well those checks recover the known fraud labels.

## Business questions

1. What share of transactions is fraudulent, and how imbalanced is the data?
2. Which transaction amounts, hours and merchant categories are associated with fraud?
3. Do high-value, high-velocity or unusual-spend rules catch real fraud?
4. What is the trade-off between catching more fraud and raising more false alarms?
5. Can the results be reproduced consistently in Python, Oracle SQL and Power BI?

## KPI definitions

| KPI | Formula | Plain-language meaning |
|---|---|---|
| Total Transactions | COUNT(*) | All valid transactions after cleaning |
| Total Fraudulent Transactions | SUM(is_fraud = 1) | Transactions labelled as fraud |
| Total Normal Transactions | SUM(is_fraud = 0) | Legitimate transactions |
| Fraud Percentage | Fraud / Total × 100 | Share of transactions that are fraud |
| Total Fraud Amount | SUM(amount where is_fraud = 1) | Money exposed to labelled fraud |
| True Positive (TP) | Actual fraud AND flagged | Fraud correctly caught |
| False Positive (FP) | Normal AND flagged | False alarm |
| True Negative (TN) | Normal AND not flagged | Normal correctly cleared |
| False Negative (FN) | Fraud AND not flagged | Fraud missed |
| Precision | TP / (TP + FP) | Of flagged transactions, the share that are really fraud |
| Recall / Fraud Detection Rate | TP / (TP + FN) | Of all real fraud, the share caught |
| F1 Score | 2 × Precision × Recall / (Precision + Recall) | Balance between precision and recall |
| Flag Rate | Flagged / Total × 100 | Operational workload created by alerts |

## Success criteria

- At least three rules are implemented and individually documented.
- Every flag is compared with the actual `is_fraud` label.
- TP, FP, TN, FN, precision and recall are calculated from the loaded data, not hard-coded.
- The same definitions are used in Python and Oracle SQL.
- Power BI displays the rule results and confusion matrix.
