# Measurable Acceptance Criteria

| HCL requirement | Evidence in this project | Status |
|---|---|---|
| At least 3 fraud detection rules | High value, 10-minute velocity, unusual cardholder spend in Python and SQL | Met |
| Flagged vs labelled fraud | `flagged_fraud` compared with `is_fraud`; confusion matrix CSV and view | Met |
| Correct precision and recall | Formula-driven calculations in `fraud_analysis.py` and `03_analysis_queries.sql` | Met |
| Results visible in Power BI | KPI cards, confusion matrix visual, suspicious transaction table and slicers | Met by build guide and prepared CSVs |
| Reproducible cleaning and analysis | Fixed script, documented thresholds, output CSVs, requirements file | Met |
| SQL and Python reconciled | Same three rules and same KPI formulas; reconciliation query included | Met with documented boundary caveat |
| Assumptions and limitations documented | `docs/07_assumptions_and_limitations.md` | Met |

## Quantitative checks to run before submission

1. `TP + FP + TN + FN` equals the cleaned transaction count.
2. `precision = TP / (TP + FP)`, with zero-safe division.
3. `recall = TP / (TP + FN)`, with zero-safe division.
4. Python `kpi_summary.csv` totals match Oracle `VW_CC_KPI`.
5. Power BI card values match the CSV values after refresh.
6. The fraud percentage is calculated from the cleaned data, not from the raw row count.
