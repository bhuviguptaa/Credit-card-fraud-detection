-- ============================================================
-- Credit Card Fraud Project - Oracle DDL
-- Run as the schema/user that will own the project tables.
-- ============================================================

-- Optional clean start for a training schema:
-- DROP TABLE CC_FRAUD_TRANSACTIONS PURGE;

CREATE TABLE CC_FRAUD_TRANSACTIONS (
    TRANSACTION_ID      VARCHAR2(50)    NOT NULL,
    CARDHOLDER_ID       VARCHAR2(50),
    TRANSACTION_TS      TIMESTAMP,
    MERCHANT_NAME       VARCHAR2(200),
    MERCHANT_CATEGORY   VARCHAR2(100),
    MCC                 VARCHAR2(10),
    MERCHANT_CITY       VARCHAR2(100),
    MERCHANT_STATE      VARCHAR2(100),
    MERCHANT_COUNTRY    VARCHAR2(100),
    AMOUNT              NUMBER(14,2),
    CURRENCY            VARCHAR2(10),
    IS_ONLINE           NUMBER(1),
    IS_RECURRING        NUMBER(1),
    IS_INTERNATIONAL    NUMBER(1),
    IS_FRAUD            NUMBER(1),
    FRAUD_TYPE          VARCHAR2(100),
    CONSTRAINT PK_CC_FRAUD_TRANSACTIONS PRIMARY KEY (TRANSACTION_ID),
    CONSTRAINT CK_CC_IS_FRAUD CHECK (IS_FRAUD IN (0,1)),
    CONSTRAINT CK_CC_AMOUNT CHECK (AMOUNT > 0)
);

CREATE INDEX IX_CC_CARDHOLDER_TS
    ON CC_FRAUD_TRANSACTIONS (CARDHOLDER_ID, TRANSACTION_TS);

CREATE INDEX IX_CC_FRAUD
    ON CC_FRAUD_TRANSACTIONS (IS_FRAUD);

COMMENT ON TABLE CC_FRAUD_TRANSACTIONS IS 'Cleaned credit card transactions used for fraud analysis';
COMMENT ON COLUMN CC_FRAUD_TRANSACTIONS.IS_FRAUD IS 'Actual label: 1 fraud, 0 normal';
COMMENT ON COLUMN CC_FRAUD_TRANSACTIONS.TRANSACTION_TS IS 'Transaction date and time';

COMMIT;
