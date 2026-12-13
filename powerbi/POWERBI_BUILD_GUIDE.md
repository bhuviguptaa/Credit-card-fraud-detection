# Power BI Build Guide

**Dashboard title:** Credit Card Fraud Detection and Analysis Dashboard

No `.pbix` file is included. This guide builds the report from the Python output CSVs, or from the Oracle views.

---

## 1. Files to load

Use **Get Data > Text/CSV** and load:

| File | Use |
|---|---|
| `fraud_analysis_results.csv` | Main fact table with flags |
| `daily_fraud_trend.csv` | Daily line chart |
| `fraud_by_hour.csv` | Hourly column chart |
| `fraud_by_amount_band.csv` | Amount band bar chart |
| `confusion_matrix.csv` | Confusion matrix |
| `top_suspicious_transactions.csv` | Optional pre-filtered table |

`fraud_analysis_results.csv` already includes `transaction_date`, `transaction_hour`, `high_value_flag`, `velocity_flag`, `unusual_spend_flag`, `rule_hits`, `risk_segment` and `flagged_fraud`.

If you connect to Oracle instead, load `VW_CC_RULE_FLAGS`, `VW_CC_KPI`, `VW_CC_DAILY`, `VW_CC_HOURLY`, `VW_CC_CONFUSION` and `VW_CC_TOP_SUSPICIOUS`.

---

## 2. Create a date table

Use **Modeling > New Table**:

```DAX
DateTable =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2024, 1, 1 ), DATE ( 2024, 6, 30 ) ),
    "Year", YEAR ( [Date] ),
    "Month Number", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "mmm" ),
    "Day", DAY ( [Date] ),
    "Weekday", FORMAT ( [Date], "ddd" )
)
```

Mark it as a date table using the `Date` column.

Create a relationship:

- `DateTable[Date]` (one) → `fraud_analysis_results[transaction_date]` (many).

If you use a different date range, replace the calendar boundaries with the minimum and maximum transaction dates.

---

## 3. DAX measures

Create a dedicated measure table or add these to `fraud_analysis_results`.

```DAX
Total Transactions =
COUNTROWS ( 'fraud_analysis_results' )

Total Fraudulent Transactions =
CALCULATE (
    [Total Transactions],
    'fraud_analysis_results'[is_fraud] = 1
)

Total Normal Transactions =
CALCULATE (
    [Total Transactions],
    'fraud_analysis_results'[is_fraud] = 0
)

Fraud Percentage =
DIVIDE ( [Total Fraudulent Transactions], [Total Transactions], 0 )

Total Fraud Amount =
CALCULATE (
    SUM ( 'fraud_analysis_results'[amount] ),
    'fraud_analysis_results'[is_fraud] = 1
)

Flagged Transactions =
CALCULATE (
    [Total Transactions],
    'fraud_analysis_results'[flagged_fraud] = 1
)

True Positives =
CALCULATE (
    [Total Transactions],
    'fraud_analysis_results'[is_fraud] = 1,
    'fraud_analysis_results'[flagged_fraud] = 1
)

False Positives =
CALCULATE (
    [Total Transactions],
    'fraud_analysis_results'[is_fraud] = 0,
    'fraud_analysis_results'[flagged_fraud] = 1
)

True Negatives =
CALCULATE (
    [Total Transactions],
    'fraud_analysis_results'[is_fraud] = 0,
    'fraud_analysis_results'[flagged_fraud] = 0
)

False Negatives =
CALCULATE (
    [Total Transactions],
    'fraud_analysis_results'[is_fraud] = 1,
    'fraud_analysis_results'[flagged_fraud] = 0
)

Precision =
DIVIDE ( [True Positives], [True Positives] + [False Positives], 0 )

Recall =
DIVIDE ( [True Positives], [True Positives] + [False Negatives], 0 )

F1 Score =
DIVIDE (
    2 * [Precision] * [Recall],
    [Precision] + [Recall],
    0
)

Flag Rate =
DIVIDE ( [Flagged Transactions], [Total Transactions], 0 )
```

Format `Fraud Percentage`, `Precision`, `Recall`, `F1 Score` and `Flag Rate` as percentages with two decimals.

### Fraud status helper column

For slicers, create a calculated column:

```DAX
Fraud Status =
IF ( 'fraud_analysis_results'[is_fraud] = 1, "Fraud", "Normal" )
```

For detection outcome:

```DAX
Detection Outcome =
SWITCH (
    TRUE (),
    'fraud_analysis_results'[is_fraud] = 1
        && 'fraud_analysis_results'[flagged_fraud] = 1, "True Positive",
    'fraud_analysis_results'[is_fraud] = 0
        && 'fraud_analysis_results'[flagged_fraud] = 1, "False Positive",
    'fraud_analysis_results'[is_fraud] = 0
        && 'fraud_analysis_results'[flagged_fraud] = 0, "True Negative",
    "False Negative"
)
```

---

## 4. Page layout

Use a 16:9 canvas. Suggested top-to-bottom layout:

1. Title and subtitle.
2. Seven KPI cards in one row.
3. Three slicers in a filter strip.
4. Donut and line chart side by side.
5. Hourly column chart and amount bar chart side by side.
6. Suspicious transaction table and confusion matrix side by side.
7. Amount histogram or amount distribution at the bottom.

Use a dark navy background with white cards, or a clean white background with a dark blue header. Keep the same accent colour for fraud across every visual.

---

## 5. KPI cards

Create seven **Card** visuals:

| Card | Field |
|---|---|
| Total Transactions | `[Total Transactions]` |
| Fraudulent Transactions | `[Total Fraudulent Transactions]` |
| Normal Transactions | `[Total Normal Transactions]` |
| Fraud Percentage | `[Fraud Percentage]` |
| Total Fraud Amount | `[Total Fraud Amount]` |
| Precision | `[Precision]` |
| Recall | `[Recall]` |

Turn on labels and set a short callout value. Add a text box under each card only if the label is not already clear.

---

## 6. Fraud vs normal donut

- Visual: **Donut chart**.
- Legend: `Fraud Status`.
- Values: `[Total Transactions]`.
- Title: "Fraud vs Normal Transactions".
- Turn on data labels and show both count and percentage.

Expected shape: a very large normal slice and a very small fraud slice. That visual imbalance is the point of the project.

---

## 7. Fraud by transaction amount

Use the prepared `fraud_by_amount_band.csv`:

- Visual: **Clustered bar chart**.
- Y-axis: `amount_band`.
- X-axis: `fraud_transactions`.
- Tooltip: `total_transactions`, `fraud_rate_pct`.
- Sort by the band order, not alphabetically.

Alternative using the fact table:

- Create a numeric bin on `amount` with bin size 100 or 250.
- Axis: amount bin.
- Values: `[Total Fraudulent Transactions]`.

---

## 8. Fraud trend over time

Use `daily_fraud_trend.csv` or the fact table:

- Visual: **Line chart**.
- X-axis: `transaction_date` from `DateTable`.
- Y-axis: `[Total Fraudulent Transactions]`.
- Secondary line: `[Total Transactions]` if you want scale context.
- Add a slicer for date.

Fraud is sparse, so the daily fraud line will be jagged. That is normal. Consider a 7-day rolling average if the line is too noisy.

```DAX
Fraud 7-Day Average =
AVERAGEX (
    DATESINPERIOD ( DateTable[Date], MAX ( DateTable[Date] ), -7, DAY ),
    [Total Fraudulent Transactions]
)
```

---

## 9. Fraud by transaction time

Use `fraud_by_hour.csv`:

- Visual: **Clustered column chart**.
- X-axis: `transaction_hour`.
- Y-axis: `fraud_transactions`.
- Tooltip: `total_transactions`, `fraud_rate_pct`.
- Sort the hour in ascending order.

This chart answers whether fraud clusters late at night. The midnight window is preserved as hour 0 and hour 23.

---

## 10. Top suspicious transactions

- Visual: **Table**.
- Columns: `transaction_id`, `cardholder_id`, `timestamp`, `merchant_name`, `amount`, `rule_hits`, `flagged_fraud`, `is_fraud`.
- Filter: `flagged_fraud = 1`.
- Sort: `rule_hits` descending, then `amount` descending.
- Add conditional formatting on `rule_hits`: light yellow for 1, orange for 2, red for 3.

Do not show only fraud rows. Showing flagged normal rows is important because it exposes false positives.

---

## 11. Confusion matrix

Use `confusion_matrix.csv`:

- Visual: **Matrix**.
- Rows: `actual_label`.
- Columns: `predicted_label`.
- Values: `Sum of transaction_count`.
- Turn on row and column subtotals.
- Add conditional formatting with a light background.

Label the rows "Actual" and the columns "Predicted". Explain in a text box:

- Top-left: True Negative.
- Top-right: False Positive.
- Bottom-left: False Negative.
- Bottom-right: True Positive.

The visual must make clear that this is a rule-based classifier, not a machine-learning model.

---

## 12. Fraud amount distribution

Use the fact table:

- Visual: **Column chart** or **Histogram**.
- Axis: amount bins (bin size 50 or 100).
- Values: `[Total Fraudulent Transactions]`.
- Filter: `is_fraud = 1`.

If the histogram is too skewed, use a log-scale axis or show the 0–1,000 range and add a note about the long tail.

---

## 13. Slicers

Add three slicers in a horizontal strip:

| Slicer | Field | Style |
|---|---|---|
| Transaction Date | `DateTable[Date]` | Between / range |
| Transaction Amount | `amount` | Between / range |
| Fraud Status | `Fraud Status` | Tile or dropdown |

Optional fourth slicer: `risk_segment` with Clear, Low, Medium, High.

Set **Edit interactions** so the KPI cards and the confusion matrix are not accidentally filtered out by the fraud-status slicer when you are demonstrating overall performance.

---

## 14. Formatting and polish

- Title: "Credit Card Fraud Detection and Analysis Dashboard".
- Subtitle: "Rule-based analysis of 500,000 card transactions".
- Add a footer: "Synthetic Kaggle data. Rule-based flags are not production fraud decisions."
- Use consistent number formats: amounts with thousands separators, percentages with two decimals.
- Add a bookmark or tooltip explaining precision and recall.
- Add a "Reset filters" bookmark if you want a clean demo.

---

## 15. Mockup versus actual result

`docs/dashboard_mockup.png` is a **layout mockup** built from the synthetic smoke-test output. It is clearly labelled as a mockup. It is not a screenshot of a finished Power BI report and its numbers are not Kaggle results.

When you build the real dashboard, replace the mockup with your own screenshot in the README and keep the label "Built from the Kaggle dataset".
