# Project Demo Video Script (6–8 minutes)

## 0:00–0:30 – Introduction

"Hello, I am presenting the Credit Card Transaction and Fraud Pattern Analysis project for the HCL Data Analyst Training final project. The goal is to find suspicious transactions using simple, explainable rules and to measure how well those rules recover known fraud."

## 0:30–1:15 – Dataset

"The dataset is the Synthetic Card Transactions for Fraud Detection dataset from Kaggle. It has 500,000 transactions, 5,000 cardholders, 16 columns and 2,088 fraud cases, or 0.42 percent. It includes a timestamp and a cardholder ID, which lets us do a genuine 10-minute velocity check."

Show the Kaggle page and the data dictionary.

## 1:15–2:30 – Python cleaning and EDA

Open `python/fraud_analysis.py` and explain:

- Load the CSV.
- Parse timestamps and amounts.
- Remove duplicate transaction IDs.
- Drop invalid timestamps and non-positive amounts.
- Create hour, date and midnight-window features.
- Show fraud versus normal counts and amount distribution.

Run the script. Point to the data-quality report and the cleaned transaction count.

## 2:30–4:00 – Three rules and confusion matrix

Explain the rules one by one:

1. High value: 99th percentile.
2. Velocity: three or more transactions in 10 minutes for the same card.
3. Unusual spend: more than four times the cardholder average and above the 90th percentile.

Show the `flagged_fraud` column. Then show the confusion matrix and explain TP, FP, TN and FN. State the precision and recall values from the current run, and explain that precision answers "how often are alerts right?" while recall answers "how much fraud did we catch?"

## 4:00–5:00 – Oracle SQL

Open SQL Developer and run:

- Table creation.
- Row count and fraud percentage.
- Fraud by category and hour.
- Velocity window query.
- The KPI view with precision and recall.

Compare the totals with the Python output. Explain that the same rules are implemented in both tools.

## 5:00–6:30 – Power BI dashboard

Open the dashboard and walk through:

- KPI cards: total transactions, fraud count, fraud percentage, fraud amount, precision and recall.
- Donut chart: fraud versus normal.
- Line chart: daily fraud trend.
- Column chart: fraud by hour.
- Bar chart: fraud by amount band.
- Table: top suspicious transactions.
- Confusion matrix: actual versus flagged.
- Slicers: date, amount and fraud status.

Demonstrate one filter and one drill-down.

## 6:30–7:15 – Insights and limitations

State two or three findings from the current run. Mention that the dataset is synthetic, the rules are static, and false positives create investigation work. Explain that no production decision should rely on these rules alone.

## 7:15–7:45 – Close

"The project delivers reproducible Python cleaning, three documented fraud rules, Oracle SQL reconciliation, and a Power BI dashboard. The code and documentation are organised for GitHub submission. Thank you."
