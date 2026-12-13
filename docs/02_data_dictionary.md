# Dataset Description and Data Dictionary

## Selected dataset

**Dataset:** Synthetic Card Transactions for Fraud Detection  
**Author:** LarangeTiwari on Kaggle  
**Download:** https://www.kaggle.com/datasets/larangetiwari/synthetic-card-transactions-for-fraud-detection  
**File:** `synthetic_transactions.csv`  
**Records:** 500,000  
**Features:** 16  
**Cardholders:** 5,000  
**Period:** January–June 2024  
**Fraud records:** 2,088 (0.42%)  
**Target:** `is_fraud` (1 = fraud, 0 = normal)

## Why this dataset

It contains both a real transaction timestamp and an anonymous `cardholder_id`. That makes a genuine card-level velocity check possible. The widely used `creditcardfraud` dataset contains `Time`, `Amount`, `V1–V28` and `Class`, but no cardholder or account ID. A per-card velocity rule cannot be honestly implemented on that file unless identifiers are invented. This project avoids that problem.

## Column dictionary

| Column | Type | Meaning | Role |
|---|---|---|---|
| `transaction_id` | Text | Unique transaction identifier | Primary key |
| `cardholder_id` | Text | Anonymous cardholder hash, e.g. CH-00001234 | Customer key |
| `timestamp` | Datetime | Date and time of transaction | Time analysis |
| `merchant_name` | Text | Merchant name | Descriptive |
| `merchant_category` | Text | Business category, e.g. grocery, travel | Category analysis |
| `mcc` | Text | Merchant Category Code | Category analysis |
| `merchant_city` | Text | Merchant city | Geography |
| `merchant_state` | Text | Merchant state | Geography |
| `merchant_country` | Text | Merchant country | International analysis |
| `amount` | Decimal | Transaction amount in local currency | Amount analysis |
| `currency` | Text | Currency code | Descriptive |
| `is_online` | 0/1 | Online transaction indicator | Channel analysis |
| `is_recurring` | 0/1 | Recurring payment indicator | Pattern analysis |
| `is_international` | 0/1 | Cross-border indicator | Risk analysis |
| `is_fraud` | 0/1 | Actual fraud label | Target |
| `fraud_type` | Text | Fraud category for fraudulent rows | Descriptive only |

## Important limitation

`amount` is expressed in local currency, and the file does not provide a conversion rate. Do not add amounts across currencies as though they were all USD. For the dashboard, either treat the amount as a single reporting unit or filter to one currency. The provided pipeline keeps the original `currency` column so this limitation is visible.

`fraud_type` is a label, not an input rule. The detection rules use only transaction behaviour. Using fraud type as a predictor would leak the answer.
