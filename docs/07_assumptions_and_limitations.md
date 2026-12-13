# Assumptions and Limitations

## Assumptions

- Each row is one transaction and `transaction_id` is unique after cleaning.
- `is_fraud` is the correct historical label for evaluation.
- A cardholder ID represents the same card/account over the six-month period.
- Amount thresholds are calculated from the loaded dataset, not from an external bank policy.
- The 10-minute velocity window is a teaching rule, not a regulatory definition of fraud.
- Local currency amounts are compared within the same currency context; no FX conversion is applied.

## Limitations

1. **Synthetic data:** The Kaggle file is synthetic. Patterns are realistic but not a bank's production portfolio.
2. **No cost matrix:** A false positive has an investigation cost and a false negative has a loss cost. This project reports counts but does not optimise a monetary cost.
3. **Rules are static:** Thresholds do not adapt to seasonality, customer tenure or merchant risk.
4. **Label leakage avoided:** `fraud_type` is not used as a rule input because it is only available after fraud is confirmed.
5. **No card network data:** Device fingerprints, IP reputation, 3-D Secure outcomes and chargeback history are absent.
6. **Class imbalance:** Accuracy is not a useful headline metric. Precision, recall and alert volume matter more.
7. **Timestamp boundary:** Python and Oracle may differ by a handful of rows at the exact left edge of a rolling window.
8. **Power BI file:** No `.pbix` is claimed. The dashboard is built from the instructions and CSV outputs.
