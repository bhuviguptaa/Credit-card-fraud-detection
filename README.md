# Credit Card Transaction and Fraud Pattern Analysis

**HCL Data Analyst Training – Final Project (Project 7)**  
Domain: Banking and Finance

A beginner-friendly, end-to-end fraud analytics project using **Python, Oracle SQL and Power BI**. It cleans transaction data, explores fraud patterns, applies three transparent rule-based checks, compares flagged fraud with actual labels, and prepares reporting tables for a Power BI dashboard.

> **Result honesty:** No precision, recall or fraud result in this repository is invented. Metrics are calculated by the Python and SQL scripts from the data you load. The included `sample_demo` outputs come from a clearly labelled synthetic smoke-test file, not from the Kaggle dataset.

---

## 1. Dataset

**Name:** Synthetic Card Transactions for Fraud Detection  
**Source:** Kaggle – LarangeTiwari  
**Download:** https://www.kaggle.com/datasets/larangetiwari/synthetic-card-transactions-for-fraud-detection  
**File to download:** `synthetic_transactions.csv`

The dataset contains **500,000 transactions**, **16 columns**, **5,000 synthetic cardholders**, six months of activity (Jan–Jun 2024), and **2,088 fraudulent transactions (0.42%)**. It includes a real datetime column and an anonymous cardholder ID, so card-level velocity analysis is genuinely possible. The target column is `is_fraud` (1 = fraud, 0 = normal).

Why this dataset: the popular `creditcardfraud` dataset has no cardholder identifier, so it cannot support genuine per-card velocity analysis. This dataset solves that limitation without inventing identifiers.

Full column definitions: [`docs/02_data_dictionary.md`](docs/02_data_dictionary.md).

---

## 2. Project structure

```text
credit_card_fraud_project/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── README.md
│   └── sample_synthetic_transactions.csv
├── python/
│   ├── generate_sample_data.py
│   ├── fraud_analysis.py
│   └── Credit_Card_Fraud_Analysis.ipynb
├── sql/
│   ├── 01_ddl.sql
│   ├── 02_load_data.sql
│   ├── 03_analysis_queries.sql
│   └── 04_views.sql
├── powerbi/
│   └── POWERBI_BUILD_GUIDE.md
├── docs/
│   ├── 01_problem_statement_and_kpis.md
│   ├── 02_data_dictionary.md
│   ├── 03_data_quality_report.md
│   ├── 04_insights_summary.md
│   ├── 05_test_cases.md
│   ├── 06_acceptance_criteria.md
│   ├── 07_assumptions_and_limitations.md
│   ├── 08_github_structure.md
│   ├── 09_demo_video_script.md
│   ├── 10_er_diagram.md
│   ├── dashboard_mockup.png
│   └── er_diagram.png
├── outputs/
│   └── sample_demo/
└── powerbi/
```

---

## 3. Windows setup

Open **Command Prompt** or **PowerShell** in the project folder.

```bat
py -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Download the Kaggle CSV and save it as:

```text
data/synthetic_transactions.csv
```

If you do not have Kaggle access yet, run the included smoke-test sample first:

```bat
python python/generate_sample_data.py
python python/fraud_analysis.py --input data/sample_synthetic_transactions.csv --output outputs/sample_demo
```

Then run the real project:

```bat
python python/fraud_analysis.py --input data/synthetic_transactions.csv --output outputs
```

Open the notebook alternative:

```bat
jupyter notebook python/Credit_Card_Fraud_Analysis.ipynb
```

---

## 4. Outputs created by Python

The script writes these files to the chosen output folder:

| File | Purpose |
|---|---|
| `cleaned_transactions.csv` | Clean, de-duplicated transaction table |
| `fraud_analysis_results.csv` | Every transaction with rule flags and final flag |
| `kpi_summary.csv` | Total, fraud, normal, fraud %, fraud amount, precision, recall |
| `confusion_matrix.csv` | TP, FP, TN, FN |
| `fraud_by_hour.csv` | Fraud counts by hour for Power BI |
| `fraud_by_amount_band.csv` | Fraud counts by amount band |
| `daily_fraud_trend.csv` | Daily normal vs fraud trend |
| `top_suspicious_transactions.csv` | Highest-risk flagged transactions |
| `data_quality_report.csv` | Cleaning and validation counts |
| `rule_performance.csv` | Individual performance of each rule |

Use these CSVs in Power BI. The complete dashboard recipe is in [`powerbi/POWERBI_BUILD_GUIDE.md`](powerbi/POWERBI_BUILD_GUIDE.md).

---

## 5. Fraud rules used

1. **High-value transaction:** amount at or above the 99th percentile of all valid transactions.
2. **Velocity check:** three or more transactions by the same cardholder within any rolling 10-minute window.
3. **Unusual cardholder spend:** amount above four times that cardholder's average AND above the overall 90th percentile.

A transaction is flagged if **any** rule fires. Flags are compared with the actual `is_fraud` label.

- **Precision** = TP / (TP + FP): when we flag fraud, how often are we right?
- **Recall / fraud detection rate** = TP / (TP + FN): of all real fraud, how much did we catch?
- **False positive:** normal transaction incorrectly flagged.
- **False negative:** fraud that the rules missed.

The rules are deliberately simple and explainable. They are not a production fraud engine.

---

## 6. Oracle SQL and Power BI

Run the scripts in this order in Oracle SQL Developer:

1. `sql/01_ddl.sql` – creates the table.
2. `sql/02_load_data.sql` – loading instructions and SQL*Loader control file.
3. `sql/03_analysis_queries.sql` – exploration, fraud percentages, time analysis, velocity, precision/recall.
4. `sql/04_views.sql` – reporting views for Power BI.

Power BI connects to the exported CSV files or to the Oracle views. The full step-by-step dashboard guide, DAX measures and visual mapping are in [`powerbi/POWERBI_BUILD_GUIDE.md`](powerbi/POWERBI_BUILD_GUIDE.md).

No `.pbix` file is included because a genuine Power BI file cannot be generated in this environment. The guide lets you build it manually from the prepared tables.

---

## 7. Documentation index

- Problem statement and KPIs: `docs/01_problem_statement_and_kpis.md`
- Data dictionary: `docs/02_data_dictionary.md`
- Data quality report: `docs/03_data_quality_report.md`
- Insights summary: `docs/04_insights_summary.md`
- Test cases: `docs/05_test_cases.md`
- Acceptance criteria: `docs/06_acceptance_criteria.md`
- Assumptions and limitations: `docs/07_assumptions_and_limitations.md`
- GitHub structure: `docs/08_github_structure.md`
- Demo video script: `docs/09_demo_video_script.md`
- ER / star schema: `docs/10_er_diagram.md`
- Dashboard mockup: `docs/dashboard_mockup.png` (clearly labelled mockup)

---

## 8. Reproducibility checklist

- Use the same Kaggle file and the same Python script.
- Do not change rule thresholds without recording the change.
- Run the Python script before refreshing Power BI.
- Compare Python KPI output with the Oracle `VW_CC_KPI` view.
- Small differences at the 10-minute boundary are possible because Python and Oracle treat the exact left edge of a window slightly differently; the scripts use inclusive windows to minimise this.


---

## 9. Website (Flask)

A Flask website reads the same dataset and reuses `python/fraud_analysis.py` (cleaning, rules, metrics).

```bat
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The first start processes all 500,000 rows (about 1-2 minutes) and saves a cache in `outputs/`; later starts are fast. If `data/synthetic_transactions.csv` is missing, the site falls back to the sample file and says so in the sidebar.

Pages: Home, Dashboard, Transaction Explorer, Fraud Detection, Cardholder Analysis, Reports, About. API: `/api/summary`, `/api/dashboard`, `/api/transactions`, `/api/fraud-analysis`, `/api/cardholders`, `/api/cardholders/<id>`, `/api/reports/<name>`, `/api/oracle-status`.

Optional Oracle reconciliation: set `ORACLE_USER`, `ORACLE_PASSWORD`, `ORACLE_DSN` environment variables and open `/api/oracle-status`.
