# Data Quality Report

This report is generated from the data actually loaded. The Python script writes `data_quality_report.csv` so the counts can be checked and reproduced.

## Checks performed

| Check | Method | Action |
|---|---|---|
| Missing values | `isna().sum()` for every column | Recorded; critical rows handled |
| Duplicate transaction IDs | `duplicated(subset=['transaction_id'])` | Keep first, remove rest |
| Invalid timestamps | `pd.to_datetime(..., errors='coerce')` | Drop rows with no valid timestamp |
| Invalid amounts | Numeric coercion, non-positive check | Drop missing, zero and negative amounts |
| Missing cardholder | Blank or null `cardholder_id` | Fill with `UNKNOWN` and report |
| Invalid binary flags | Values outside 0/1 | Set to 0 and report |
| Amount outliers | IQR rule | Flagged, not deleted |
| Midnight handling | Hour and date extraction | Validated around 00:00 |

## Current run

Open `outputs/data_quality_report.csv` after running the script. The package includes a sample run in `outputs/sample_demo/`, computed from the included synthetic smoke-test file.

> The sample run is a code check, not a Kaggle result. Re-run the script on `data/synthetic_transactions.csv` and use that report in the final submission.


## Verified smoke-test result

The included sample run produced these exact values from `data/sample_synthetic_transactions.csv`:

| Check | Value |
|---|---|
| Raw rows | 5,092 |
| Duplicate transaction IDs removed | 12 |
| Invalid timestamps removed | 1 |
| Invalid or non-positive amounts removed | 1 |
| Cleaned rows | 5,078 |
| Remaining missing values | 0 |

These are **not** Kaggle results. They verify that duplicate handling, invalid-value handling and the output files work end to end.

## Expected data profile on the Kaggle file

- 500,000 raw rows.
- 16 columns.
- 2,088 labelled fraud rows (0.42%) before cleaning.
- 5,000 distinct cardholders.
- Six months of timestamps.
- No genuine cardholder identifier needs to be invented.

Exact post-cleaning counts depend on duplicates and invalid rows present in the downloaded file; the script reports them rather than assuming a number.
