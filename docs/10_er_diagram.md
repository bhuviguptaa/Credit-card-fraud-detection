# ER Diagram and Star Schema

## Reporting star schema

```mermaid
erDiagram
    DIM_CARDHOLDER ||--o{ FACT_TRANSACTION : has
    DIM_DATE ||--o{ FACT_TRANSACTION : occurs_on
    DIM_MERCHANT ||--o{ FACT_TRANSACTION : accepts
    DIM_RULE ||--o{ FACT_TRANSACTION : evaluates

    DIM_CARDHOLDER {
        string cardholder_id PK
    }
    DIM_DATE {
        date date_key PK
        int year
        int month
        int day
        int hour
    }
    DIM_MERCHANT {
        string merchant_key PK
        string merchant_name
        string merchant_category
        string mcc
    }
    FACT_TRANSACTION {
        string transaction_id PK
        string cardholder_id FK
        date date_key FK
        string merchant_key FK
        datetime timestamp
        decimal amount
        int is_fraud
        int flagged_fraud
        int high_value_flag
        int velocity_flag
        int unusual_spend_flag
    }
```

## Physical source table

The raw Kaggle file is a single denormalised table. The Python and Oracle layers keep it as `CC_FRAUD_TRANSACTIONS`. The star schema above is the reporting model you can build in Power BI using the exported CSV files:

- `cleaned_transactions.csv` → fact and dimension source.
- `fraud_analysis_results.csv` → fact with flags.
- `fraud_by_hour.csv`, `fraud_by_amount_band.csv`, `daily_fraud_trend.csv` → pre-aggregated reporting tables.

A physical star schema is optional for a beginner project. The important relationship is `cardholder_id` to the transaction fact, and date to the transaction timestamp.

The rendered diagram is available as `docs/er_diagram.png`.
