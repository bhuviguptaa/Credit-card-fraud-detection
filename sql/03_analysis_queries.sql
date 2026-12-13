-- ============================================================
-- Credit Card Fraud Project - Oracle Analysis Queries
-- Every query is runnable after 01_ddl.sql and data loading.
-- ============================================================

-- 1. Basic preview
SELECT *
FROM CC_FRAUD_TRANSACTIONS
FETCH FIRST 10 ROWS ONLY;

-- 2. Total, fraud and normal counts
SELECT
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN IS_FRAUD = 1 THEN 1 ELSE 0 END) AS fraud_transactions,
    SUM(CASE WHEN IS_FRAUD = 0 THEN 1 ELSE 0 END) AS normal_transactions
FROM CC_FRAUD_TRANSACTIONS;

-- 3. Fraud percentage
SELECT
    ROUND(100 * SUM(CASE WHEN IS_FRAUD = 1 THEN 1 ELSE 0 END) / COUNT(*), 4) AS fraud_percentage
FROM CC_FRAUD_TRANSACTIONS;

-- 4. Total fraud amount
SELECT
    ROUND(SUM(CASE WHEN IS_FRAUD = 1 THEN AMOUNT ELSE 0 END), 2) AS total_fraud_amount
FROM CC_FRAUD_TRANSACTIONS;

-- 5. Fraud by merchant category (GROUP BY and HAVING)
SELECT
    MERCHANT_CATEGORY,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN IS_FRAUD = 1 THEN 1 ELSE 0 END) AS fraud_transactions,
    ROUND(100 * SUM(CASE WHEN IS_FRAUD = 1 THEN 1 ELSE 0 END) / COUNT(*), 4) AS fraud_rate_pct
FROM CC_FRAUD_TRANSACTIONS
GROUP BY MERCHANT_CATEGORY
HAVING COUNT(*) >= 100
ORDER BY fraud_transactions DESC;

-- 6. Fraud analysis by amount band
SELECT
    CASE
        WHEN AMOUNT <= 25 THEN '0-25'
        WHEN AMOUNT <= 50 THEN '26-50'
        WHEN AMOUNT <= 100 THEN '51-100'
        WHEN AMOUNT <= 250 THEN '101-250'
        WHEN AMOUNT <= 500 THEN '251-500'
        WHEN AMOUNT <= 1000 THEN '501-1000'
        ELSE '1000+'
    END AS amount_band,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN IS_FRAUD = 1 THEN 1 ELSE 0 END) AS fraud_transactions,
    ROUND(AVG(AMOUNT), 2) AS average_amount
FROM CC_FRAUD_TRANSACTIONS
GROUP BY
    CASE
        WHEN AMOUNT <= 25 THEN '0-25'
        WHEN AMOUNT <= 50 THEN '26-50'
        WHEN AMOUNT <= 100 THEN '51-100'
        WHEN AMOUNT <= 250 THEN '101-250'
        WHEN AMOUNT <= 500 THEN '251-500'
        WHEN AMOUNT <= 1000 THEN '501-1000'
        ELSE '1000+'
    END
ORDER BY MIN(AMOUNT);

-- 7. Fraud by hour of day
SELECT
    EXTRACT(HOUR FROM TRANSACTION_TS) AS transaction_hour,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN IS_FRAUD = 1 THEN 1 ELSE 0 END) AS fraud_transactions,
    ROUND(100 * SUM(CASE WHEN IS_FRAUD = 1 THEN 1 ELSE 0 END) / COUNT(*), 4) AS fraud_rate_pct
FROM CC_FRAUD_TRANSACTIONS
GROUP BY EXTRACT(HOUR FROM TRANSACTION_TS)
ORDER BY transaction_hour;

-- 8. Midnight edge-case check (23:50 to 00:10)
SELECT
    TRANSACTION_ID,
    TRANSACTION_TS,
    TRUNC(TRANSACTION_TS) AS transaction_date,
    EXTRACT(HOUR FROM TRANSACTION_TS) AS transaction_hour
FROM CC_FRAUD_TRANSACTIONS
WHERE (EXTRACT(HOUR FROM TRANSACTION_TS) = 23 AND EXTRACT(MINUTE FROM TRANSACTION_TS) >= 50)
   OR (EXTRACT(HOUR FROM TRANSACTION_TS) = 0 AND EXTRACT(MINUTE FROM TRANSACTION_TS) <= 10)
ORDER BY TRANSACTION_TS
FETCH FIRST 50 ROWS ONLY;

-- 9. Three fraud rules and a combined flag
WITH rule_base AS (
    SELECT
        T.*,
        (SELECT PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY AMOUNT)
         FROM CC_FRAUD_TRANSACTIONS) AS high_value_threshold,
        (SELECT PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY AMOUNT)
         FROM CC_FRAUD_TRANSACTIONS) AS overall_p90,
        AVG(AMOUNT) OVER (PARTITION BY CARDHOLDER_ID) AS card_avg_amount,
        COUNT(*) OVER (
            PARTITION BY CARDHOLDER_ID
            ORDER BY TRANSACTION_TS
            RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING AND CURRENT ROW
        ) AS txn_count_10min
    FROM CC_FRAUD_TRANSACTIONS T
),
rule_flags AS (
    SELECT
        R.*,
        CASE WHEN AMOUNT >= high_value_threshold THEN 1 ELSE 0 END AS high_value_flag,
        CASE WHEN txn_count_10min >= 3 THEN 1 ELSE 0 END AS velocity_flag,
        CASE WHEN AMOUNT > 4 * card_avg_amount AND AMOUNT >= overall_p90 THEN 1 ELSE 0 END AS unusual_spend_flag
    FROM rule_base R
)
SELECT
    R.*,
    CASE WHEN high_value_flag + velocity_flag + unusual_spend_flag > 0 THEN 1 ELSE 0 END AS flagged_fraud
FROM rule_flags R;

-- 10. Confusion matrix counts
WITH rule_base AS (
    SELECT
        T.*,
        (SELECT PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY AMOUNT)
         FROM CC_FRAUD_TRANSACTIONS) AS high_value_threshold,
        (SELECT PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY AMOUNT)
         FROM CC_FRAUD_TRANSACTIONS) AS overall_p90,
        AVG(AMOUNT) OVER (PARTITION BY CARDHOLDER_ID) AS card_avg_amount,
        COUNT(*) OVER (
            PARTITION BY CARDHOLDER_ID
            ORDER BY TRANSACTION_TS
            RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING AND CURRENT ROW
        ) AS txn_count_10min
    FROM CC_FRAUD_TRANSACTIONS T
),
scored AS (
    SELECT
        R.*,
        CASE WHEN high_value_flag + velocity_flag + unusual_spend_flag > 0 THEN 1 ELSE 0 END AS flagged_fraud
    FROM (
        SELECT
            R.*,
            CASE WHEN AMOUNT >= high_value_threshold THEN 1 ELSE 0 END AS high_value_flag,
            CASE WHEN txn_count_10min >= 3 THEN 1 ELSE 0 END AS velocity_flag,
            CASE WHEN AMOUNT > 4 * card_avg_amount AND AMOUNT >= overall_p90 THEN 1 ELSE 0 END AS unusual_spend_flag
        FROM rule_base R
    ) R
)
SELECT
    SUM(CASE WHEN IS_FRAUD = 1 AND flagged_fraud = 1 THEN 1 ELSE 0 END) AS true_positives,
    SUM(CASE WHEN IS_FRAUD = 0 AND flagged_fraud = 1 THEN 1 ELSE 0 END) AS false_positives,
    SUM(CASE WHEN IS_FRAUD = 0 AND flagged_fraud = 0 THEN 1 ELSE 0 END) AS true_negatives,
    SUM(CASE WHEN IS_FRAUD = 1 AND flagged_fraud = 0 THEN 1 ELSE 0 END) AS false_negatives
FROM scored;

-- 11. Precision, recall and F1
WITH rule_base AS (
    SELECT
        T.*,
        (SELECT PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY AMOUNT)
         FROM CC_FRAUD_TRANSACTIONS) AS high_value_threshold,
        (SELECT PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY AMOUNT)
         FROM CC_FRAUD_TRANSACTIONS) AS overall_p90,
        AVG(AMOUNT) OVER (PARTITION BY CARDHOLDER_ID) AS card_avg_amount,
        COUNT(*) OVER (
            PARTITION BY CARDHOLDER_ID
            ORDER BY TRANSACTION_TS
            RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING AND CURRENT ROW
        ) AS txn_count_10min
    FROM CC_FRAUD_TRANSACTIONS T
),
scored AS (
    SELECT
        R.*,
        CASE WHEN high_value_flag + velocity_flag + unusual_spend_flag > 0 THEN 1 ELSE 0 END AS flagged_fraud
    FROM (
        SELECT
            R.*,
            CASE WHEN AMOUNT >= high_value_threshold THEN 1 ELSE 0 END AS high_value_flag,
            CASE WHEN txn_count_10min >= 3 THEN 1 ELSE 0 END AS velocity_flag,
            CASE WHEN AMOUNT > 4 * card_avg_amount AND AMOUNT >= overall_p90 THEN 1 ELSE 0 END AS unusual_spend_flag
        FROM rule_base R
    ) R
),
cm AS (
    SELECT
        SUM(CASE WHEN IS_FRAUD = 1 AND flagged_fraud = 1 THEN 1 ELSE 0 END) AS tp,
        SUM(CASE WHEN IS_FRAUD = 0 AND flagged_fraud = 1 THEN 1 ELSE 0 END) AS fp,
        SUM(CASE WHEN IS_FRAUD = 0 AND flagged_fraud = 0 THEN 1 ELSE 0 END) AS tn,
        SUM(CASE WHEN IS_FRAUD = 1 AND flagged_fraud = 0 THEN 1 ELSE 0 END) AS fn
    FROM scored
)
SELECT
    tp,
    fp,
    tn,
    fn,
    ROUND(tp / NULLIF(tp + fp, 0), 4) AS precision,
    ROUND(tp / NULLIF(tp + fn, 0), 4) AS recall,
    ROUND(2 * (tp / NULLIF(tp + fp, 0)) * (tp / NULLIF(tp + fn, 0))
          / NULLIF((tp / NULLIF(tp + fp, 0)) + (tp / NULLIF(tp + fn, 0)), 0), 4) AS f1_score
FROM cm;

-- 12. Rule-by-rule performance
WITH rule_base AS (
    SELECT
        T.*,
        (SELECT PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY AMOUNT)
         FROM CC_FRAUD_TRANSACTIONS) AS high_value_threshold,
        (SELECT PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY AMOUNT)
         FROM CC_FRAUD_TRANSACTIONS) AS overall_p90,
        AVG(AMOUNT) OVER (PARTITION BY CARDHOLDER_ID) AS card_avg_amount,
        COUNT(*) OVER (
            PARTITION BY CARDHOLDER_ID
            ORDER BY TRANSACTION_TS
            RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING AND CURRENT ROW
        ) AS txn_count_10min
    FROM CC_FRAUD_TRANSACTIONS T
),
scored AS (
    SELECT
        R.*,
        CASE WHEN AMOUNT >= high_value_threshold THEN 1 ELSE 0 END AS high_value_flag,
        CASE WHEN txn_count_10min >= 3 THEN 1 ELSE 0 END AS velocity_flag,
        CASE WHEN AMOUNT > 4 * card_avg_amount AND AMOUNT >= overall_p90 THEN 1 ELSE 0 END AS unusual_spend_flag
    FROM rule_base R
)
SELECT 'high_value' AS rule_name,
       SUM(CASE WHEN high_value_flag = 1 THEN 1 ELSE 0 END) AS flagged,
       SUM(CASE WHEN IS_FRAUD = 1 AND high_value_flag = 1 THEN 1 ELSE 0 END) AS true_positives,
       SUM(CASE WHEN IS_FRAUD = 0 AND high_value_flag = 1 THEN 1 ELSE 0 END) AS false_positives
FROM scored
UNION ALL
SELECT 'velocity',
       SUM(CASE WHEN velocity_flag = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN IS_FRAUD = 1 AND velocity_flag = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN IS_FRAUD = 0 AND velocity_flag = 1 THEN 1 ELSE 0 END)
FROM scored
UNION ALL
SELECT 'unusual_spend',
       SUM(CASE WHEN unusual_spend_flag = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN IS_FRAUD = 1 AND unusual_spend_flag = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN IS_FRAUD = 0 AND unusual_spend_flag = 1 THEN 1 ELSE 0 END)
FROM scored;
