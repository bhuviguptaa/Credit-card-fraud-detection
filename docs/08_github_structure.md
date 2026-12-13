# GitHub Repository Structure

```text
credit-card-fraud-analysis/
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
└── outputs/
    └── sample_demo/
```

## Suggested commit sequence

1. Initial project structure and README.
2. Add data dictionary and problem statement.
3. Add Python cleaning and EDA script.
4. Add rule engine and metrics.
5. Add Oracle DDL and analysis queries.
6. Add Power BI guide and mockup.
7. Add sample outputs and final documentation.
