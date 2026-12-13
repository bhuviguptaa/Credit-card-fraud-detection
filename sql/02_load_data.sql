-- ============================================================
-- Loading the Kaggle CSV into Oracle
-- Recommended for beginners: Oracle SQL Developer import wizard
-- ============================================================

-- STEP 1: Create the table by running 01_ddl.sql.
-- STEP 2: In SQL Developer, right-click CC_FRAUD_TRANSACTIONS > Import Data.
-- STEP 3: Choose data/synthetic_transactions.csv.
-- STEP 4: Map the CSV columns to the table columns.
-- STEP 5: Set the timestamp format to:
--         YYYY-MM-DD HH24:MI:SS
-- STEP 6: Verify the row count before running analysis.

SELECT COUNT(*) AS loaded_rows
FROM CC_FRAUD_TRANSACTIONS;

-- Expected on the full Kaggle file before any duplicate removal:
-- 500000 rows (or the exact number in your downloaded file).

-- If a row fails because the timestamp has fractional seconds or a different
-- format, load the timestamp into a VARCHAR2 staging column first, then run:
--
-- UPDATE CC_FRAUD_TRANSACTIONS
-- SET TRANSACTION_TS = TO_TIMESTAMP(TRANSACTION_TS_CHAR, 'YYYY-MM-DD HH24:MI:SS.FF')
-- WHERE TRANSACTION_TS IS NULL;
--
-- For a beginner submission, the SQL Developer import wizard is simpler and safer.

-- ------------------------------------------------------------
-- OPTIONAL: SQL*Loader control file
-- Save this section as load_transactions.ctl and run:
--   sqlldr userid=your_user/your_password@your_service control=load_transactions.ctl
-- ------------------------------------------------------------
-- LOAD DATA
-- INFILE 'synthetic_transactions.csv'
-- BADFILE 'synthetic_transactions.bad'
-- DISCARDFILE 'synthetic_transactions.dsc'
-- APPEND
-- INTO TABLE CC_FRAUD_TRANSACTIONS
-- FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
-- TRAILING NULLCOLS
-- (
--   TRANSACTION_ID,
--   CARDHOLDER_ID,
--   TRANSACTION_TS "TO_TIMESTAMP(:TRANSACTION_TS, 'YYYY-MM-DD HH24:MI:SS.FF')",
--   MERCHANT_NAME,
--   MERCHANT_CATEGORY,
--   MCC,
--   MERCHANT_CITY,
--   MERCHANT_STATE,
--   MERCHANT_COUNTRY,
--   AMOUNT,
--   CURRENCY,
--   IS_ONLINE,
--   IS_RECURRING,
--   IS_INTERNATIONAL,
--   IS_FRAUD,
--   FRAUD_TYPE
-- )

COMMIT;
