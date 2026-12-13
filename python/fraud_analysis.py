"""
Credit Card Transaction and Fraud Pattern Analysis
HCL Data Analyst Training - Final Project

Beginner-friendly pipeline:
1. Load and validate the transaction file
2. Clean duplicates and invalid rows
3. Explore normal vs fraudulent behaviour
4. Apply three explainable rules
5. Compare flags with actual labels
6. Export Power BI ready CSV files

Usage:
    python python/fraud_analysis.py --input data/synthetic_transactions.csv --output outputs
"""

import argparse
from pathlib import Path
import numpy as np
import pandas as pd

REQUIRED_COLUMNS = [
    "transaction_id", "cardholder_id", "timestamp", "merchant_name",
    "merchant_category", "mcc", "merchant_city", "merchant_state",
    "merchant_country", "amount", "currency", "is_online", "is_recurring",
    "is_international", "is_fraud", "fraud_type",
]

BINARY_COLUMNS = ["is_online", "is_recurring", "is_international", "is_fraud"]
AMOUNT_BINS = [-0.01, 25, 50, 100, 250, 500, 1000, np.inf]
AMOUNT_LABELS = ["0-25", "26-50", "51-100", "101-250", "251-500", "501-1000", "1000+"]


def safe_divide(numerator, denominator):
    """Return 0 when the denominator is zero."""
    return float(numerator) / float(denominator) if denominator else 0.0


def load_data(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Input file not found: {path}\n"
            "Download the Kaggle CSV and save it as data/synthetic_transactions.csv, "
            "or run python/generate_sample_data.py for the smoke-test file."
        )
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            "The file is missing required columns: " + ", ".join(missing) + "\n"
            "Check that you downloaded synthetic_transactions.csv from the Kaggle dataset."
        )
    return df


def clean_data(raw):
    report = []
    report.append(("raw_rows", len(raw)))
    report.append(("raw_columns", raw.shape[1]))

    df = raw.copy()
    before = len(df)
    df = df.drop_duplicates(subset=["transaction_id"], keep="first")
    report.append(("duplicate_transaction_ids_removed", before - len(df)))

    before = len(df)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    invalid_timestamps = df["timestamp"].isna().sum()
    df = df.dropna(subset=["timestamp"])
    report.append(("invalid_timestamps_removed", int(invalid_timestamps)))

    before = len(df)
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    invalid_amounts = (df["amount"].isna() | (df["amount"] <= 0)).sum()
    df = df[df["amount"].notna() & (df["amount"] > 0)]
    report.append(("invalid_or_nonpositive_amounts_removed", int(invalid_amounts)))

    before = len(df)
    df["is_fraud"] = pd.to_numeric(df["is_fraud"], errors="coerce")
    invalid_labels = df["is_fraud"].isna() | (~df["is_fraud"].isin([0, 1]))
    df = df[~invalid_labels]
    report.append(("invalid_fraud_labels_removed", int(invalid_labels.sum())))

    missing_cardholder = df["cardholder_id"].isna().sum()
    df["cardholder_id"] = df["cardholder_id"].fillna("UNKNOWN").astype(str)
    report.append(("missing_cardholder_ids_filled", int(missing_cardholder)))

    invalid_binary_total = 0
    for col in ["is_online", "is_recurring", "is_international"]:
        df[col] = df[col].replace({
            True: 1,
            False: 0,
            "True": 1,
            "False": 0,
        })
        df[col] = pd.to_numeric(df[col], errors="coerce")
        invalid = df[col].isna() | (~df[col].isin([0, 1]))
        invalid_binary_total += int(invalid.sum())
        df.loc[invalid, col] = 0
        df[col] = df[col].astype(int)
    report.append(("invalid_binary_flags_replaced_with_0", invalid_binary_total))

    for col in ["merchant_name", "merchant_category", "merchant_city",
                "merchant_state", "merchant_country"]:
        df[col] = df[col].fillna("UNKNOWN")
    df["fraud_type"] = df["fraud_type"].fillna("NONE")
    df["currency"] = df["currency"].fillna("UNKNOWN")

    df["is_fraud"] = df["is_fraud"].astype(int)
    for col in ["is_online", "is_recurring", "is_international"]:
        df[col] = df[col].astype(int)
    df["amount"] = df["amount"].astype(float)

    df["transaction_date"] = df["timestamp"].dt.date
    df["transaction_hour"] = df["timestamp"].dt.hour
    df["transaction_dayofweek"] = df["timestamp"].dt.day_name()
    df["is_midnight_window"] = (
        (df["timestamp"].dt.hour == 23) & (df["timestamp"].dt.minute >= 50)
    ) | ((df["timestamp"].dt.hour == 0) & (df["timestamp"].dt.minute <= 10))

    df = df.sort_values(["cardholder_id", "timestamp"]).reset_index(drop=True)
    report.append(("cleaned_rows", len(df)))
    report.append(("remaining_missing_values", int(df.isna().sum().sum())))
    return df, report


def add_rules(df):
    high_value_threshold = float(df["amount"].quantile(0.99))
    overall_p90 = float(df["amount"].quantile(0.90))
    df["card_avg_amount"] = df.groupby("cardholder_id")["amount"].transform("mean")

    df["high_value_flag"] = (df["amount"] >= high_value_threshold).astype(int)

    # Count each cardholder's transactions in a rolling 10-minute window.
    # A small loop keeps the logic easy to read and avoids fragile index alignment.
    velocity_counts = pd.Series(0, index=df.index, dtype="int64")
    for _, card_rows in df.groupby("cardholder_id", sort=False):
        ordered = card_rows.sort_values("timestamp")
        roll = (
            ordered.set_index("timestamp")["transaction_id"]
            .rolling("10min", closed="both")
            .count()
        )
        velocity_counts.loc[ordered.index] = roll.to_numpy()
    df["txn_count_10min"] = velocity_counts.astype(int)
    df["velocity_flag"] = (df["txn_count_10min"] >= 3).astype(int)

    df["unusual_spend_flag"] = (
        (df["amount"] > 4 * df["card_avg_amount"]) & (df["amount"] >= overall_p90)
    ).astype(int)

    flag_cols = ["high_value_flag", "velocity_flag", "unusual_spend_flag"]
    df["rule_hits"] = df[flag_cols].sum(axis=1)
    df["flagged_fraud"] = (df["rule_hits"] > 0).astype(int)
    df["risk_segment"] = pd.cut(
        df["rule_hits"], bins=[-1, 0, 1, 2, 3], labels=["Clear", "Low", "Medium", "High"]
    ).astype(str)

    thresholds = {
        "high_value_threshold_p99": high_value_threshold,
        "unusual_spend_overall_p90": overall_p90,
        "velocity_window_minutes": 10,
        "velocity_min_transactions": 3,
    }
    return df, thresholds


def confusion_metrics(df):
    actual = df["is_fraud"].astype(int)
    predicted = df["flagged_fraud"].astype(int)
    tp = int(((actual == 1) & (predicted == 1)).sum())
    fp = int(((actual == 0) & (predicted == 1)).sum())
    tn = int(((actual == 0) & (predicted == 0)).sum())
    fn = int(((actual == 1) & (predicted == 0)).sum())

    precision = safe_divide(tp, tp + fp)
    recall = safe_divide(tp, tp + fn)
    f1 = safe_divide(2 * precision * recall, precision + recall)
    flagged_rate = safe_divide(tp + fp, len(df))
    return {
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": precision, "recall": recall, "f1": f1,
        "flagged_rate": flagged_rate,
    }


def rule_performance(df):
    rows = []
    for rule in ["high_value_flag", "velocity_flag", "unusual_spend_flag"]:
        tp = int(((df["is_fraud"] == 1) & (df[rule] == 1)).sum())
        fp = int(((df["is_fraud"] == 0) & (df[rule] == 1)).sum())
        fn = int(((df["is_fraud"] == 1) & (df[rule] == 0)).sum())
        precision = safe_divide(tp, tp + fp)
        recall = safe_divide(tp, tp + fn)
        rows.append({
            "rule": rule,
            "flagged": tp + fp,
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
        })
    return pd.DataFrame(rows)


def build_outputs(df, metrics, thresholds):
    kpi = pd.DataFrame([
        ("Total Transactions", len(df)),
        ("Total Fraudulent Transactions", int(df["is_fraud"].sum())),
        ("Total Normal Transactions", int((df["is_fraud"] == 0).sum())),
        ("Fraud Percentage", round(safe_divide(df["is_fraud"].sum(), len(df)) * 100, 4)),
        ("Total Transaction Amount", round(df["amount"].sum(), 2)),
        ("Total Fraud Amount", round(df.loc[df["is_fraud"] == 1, "amount"].sum(), 2)),
        ("Flagged Transactions", int(df["flagged_fraud"].sum())),
        ("Precision", round(metrics["precision"], 4)),
        ("Recall", round(metrics["recall"], 4)),
        ("F1 Score", round(metrics["f1"], 4)),
        ("Flag Rate", round(metrics["flagged_rate"], 4)),
        ("High Value Threshold P99", round(thresholds["high_value_threshold_p99"], 2)),
    ], columns=["metric", "value"])
    return kpi


def build_powerbi_tables(df):
    hour = (
        df.groupby("transaction_hour")
        .agg(total_transactions=("transaction_id", "count"),
             fraud_transactions=("is_fraud", "sum"),
             fraud_amount=("amount", lambda s: s[df.loc[s.index, "is_fraud"] == 1].sum()))
        .reset_index()
    )
    hour["normal_transactions"] = hour["total_transactions"] - hour["fraud_transactions"]
    hour["fraud_rate_pct"] = (hour["fraud_transactions"] / hour["total_transactions"] * 100).round(4)

    band_df = df.copy()
    band_df["amount_band"] = pd.cut(band_df["amount"], bins=AMOUNT_BINS, labels=AMOUNT_LABELS)
    band = (
        band_df.groupby("amount_band", observed=False)
        .agg(total_transactions=("transaction_id", "count"),
             fraud_transactions=("is_fraud", "sum"),
             fraud_amount=("amount", lambda s: s[band_df.loc[s.index, "is_fraud"] == 1].sum()))
        .reset_index()
    )
    band["amount_band"] = band["amount_band"].astype(str)
    band["fraud_rate_pct"] = (band["fraud_transactions"] / band["total_transactions"] * 100).round(4)

    daily = (
        df.groupby("transaction_date")
        .agg(total_transactions=("transaction_id", "count"),
             fraud_transactions=("is_fraud", "sum"),
             fraud_amount=("amount", lambda s: s[df.loc[s.index, "is_fraud"] == 1].sum()))
        .reset_index()
    )
    daily["normal_transactions"] = daily["total_transactions"] - daily["fraud_transactions"]
    daily["fraud_rate_pct"] = (daily["fraud_transactions"] / daily["total_transactions"] * 100).round(4)

    top = (
        df[df["flagged_fraud"] == 1]
        .sort_values(["rule_hits", "amount"], ascending=[False, False])
        [["transaction_id", "cardholder_id", "timestamp", "merchant_name",
          "merchant_category", "amount", "txn_count_10min", "rule_hits",
          "high_value_flag", "velocity_flag", "unusual_spend_flag", "is_fraud"]]
        .head(200)
    )
    return hour, band, daily, top


def main():
    parser = argparse.ArgumentParser(description="Credit card fraud cleaning, rules and KPI pipeline")
    parser.add_argument("--input", default="data/synthetic_transactions.csv", help="Input CSV path")
    parser.add_argument("--output", default="outputs", help="Output folder")
    args = parser.parse_args()

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    raw = load_data(args.input)
    print(f"Loaded {len(raw):,} rows and {raw.shape[1]} columns from {args.input}")

    print("\nFirst five rows:")
    print(raw.head())
    print("\nDataset information:")
    raw.info()
    print("\nSummary statistics:")
    print(raw.describe(include="all").T.head(20))

    df, quality = clean_data(raw)
    df, thresholds = add_rules(df)
    metrics = confusion_metrics(df)

    print("\nCleaning summary:")
    for item in quality:
        print(f"  {item[0]}: {item[1]:,}")

    print("\nRule thresholds:")
    for key, value in thresholds.items():
        print(f"  {key}: {value}")

    print("\nActual vs flagged:")
    print(pd.crosstab(df["is_fraud"], df["flagged_fraud"], rownames=["Actual"], colnames=["Flagged"]))

    print("\nMetrics:")
    for key, value in metrics.items():
        print(f"  {key}: {value}")

    df.to_csv(output_dir / "cleaned_transactions.csv", index=False)
    df.to_csv(output_dir / "fraud_analysis_results.csv", index=False)

    kpi = build_outputs(df, metrics, thresholds)
    kpi.to_csv(output_dir / "kpi_summary.csv", index=False)

    cm = pd.DataFrame([
        ("Normal", "Normal", metrics["tn"]),
        ("Normal", "Fraud", metrics["fp"]),
        ("Fraud", "Normal", metrics["fn"]),
        ("Fraud", "Fraud", metrics["tp"]),
    ], columns=["actual_label", "predicted_label", "transaction_count"])
    cm.to_csv(output_dir / "confusion_matrix.csv", index=False)

    hourly, amount_band, daily, top = build_powerbi_tables(df)
    hourly.to_csv(output_dir / "fraud_by_hour.csv", index=False)
    amount_band.to_csv(output_dir / "fraud_by_amount_band.csv", index=False)
    daily.to_csv(output_dir / "daily_fraud_trend.csv", index=False)
    top.to_csv(output_dir / "top_suspicious_transactions.csv", index=False)

    rule_perf = rule_performance(df)
    rule_perf.to_csv(output_dir / "rule_performance.csv", index=False)

    quality_df = pd.DataFrame(quality, columns=["check", "value"])
    quality_df.to_csv(output_dir / "data_quality_report.csv", index=False)

    print(f"\nAll outputs written to: {output_dir.resolve()}")
    print("Re-run this same script after changing the input file or rule thresholds.")


if __name__ == "__main__":
    main()
