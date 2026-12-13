"""
Flask backend for the Credit Card Fraud Analysis website.
Reuses clean_data(), add_rules() and confusion_metrics() from python/fraud_analysis.py.
Run:  python app.py   then open http://127.0.0.1:5000
"""
import io
import os
import sys
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, render_template, request, Response

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR / "python"))
import fraud_analysis as fa  # existing project logic (not duplicated)

app = Flask(__name__)

MAIN_CSV = BASE_DIR / "data" / "synthetic_transactions.csv"
SAMPLE_CSV = BASE_DIR / "data" / "sample_synthetic_transactions.csv"
CACHE_DIR = BASE_DIR / "outputs"
CACHE_DIR.mkdir(exist_ok=True)

STATE = {"df": None, "thresholds": None, "quality": None, "source": None, "cards": None}

RULE_LABELS = {
    "high_value_flag": "High-value transaction",
    "velocity_flag": "Velocity (3+ in 10 min)",
    "unusual_spend_flag": "Unusual spend vs card average",
}

TABLE_COLS = [
    "transaction_id", "cardholder_id", "timestamp", "merchant_name",
    "merchant_category", "merchant_country", "amount", "currency",
    "is_fraud", "flagged_fraud", "triggered_rules", "txn_count_10min",
]


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


@app.errorhandler(ApiError)
def handle_api_error(err):
    return jsonify({"error": err.message}), err.status


@app.errorhandler(404)
def handle_404(err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Endpoint not found"}), 404
    return render_template("index.html", page="home", error="Page not found"), 404


@app.errorhandler(Exception)
def handle_unexpected(err):
    app.logger.exception(err)
    if request.path.startswith("/api/"):
        return jsonify({"error": "Server error: " + str(err)}), 500
    return "Server error: " + str(err), 500


# ---------------------------------------------------------------- data loading
def build_rule_text(df):
    """Readable text listing which rules fired for each row."""
    text = pd.Series("", index=df.index)
    for col, label in RULE_LABELS.items():
        text = text.where(df[col] == 0, text + label + "; ")
    return text.str.rstrip("; ")


def load_data():
    """Load, clean and score the CSV once. Uses a pickle cache for fast restarts."""
    if STATE["df"] is not None:
        return
    csv_path = MAIN_CSV if MAIN_CSV.exists() else SAMPLE_CSV
    if not csv_path.exists():
        raise ApiError("Dataset not found. Put synthetic_transactions.csv in the data folder.", 500)
    STATE["source"] = csv_path.name

    stamp = f"{csv_path.stat().st_mtime_ns}_{csv_path.stat().st_size}"
    cache = CACHE_DIR / f"web_cache_{csv_path.stem}.pkl"
    if cache.exists():
        try:
            saved = pd.read_pickle(cache)
            if saved["stamp"] == stamp:
                STATE.update(df=saved["df"], thresholds=saved["thresholds"],
                             quality=saved["quality"], cards=saved["cards"])
                return
        except Exception:
            pass

    print(f"Processing {csv_path.name} (first run only, may take 1-2 minutes)...")
    raw = fa.load_data(csv_path)
    df, quality = fa.clean_data(raw)
    df, thresholds = fa.add_rules(df)
    df["triggered_rules"] = build_rule_text(df)
    df["amount_band"] = pd.cut(df["amount"], bins=fa.AMOUNT_BINS, labels=fa.AMOUNT_LABELS).astype(str)
    df["transaction_date"] = df["timestamp"].dt.strftime("%Y-%m-%d")
    for col in ["merchant_category", "merchant_country", "currency", "merchant_name"]:
        df[col] = df[col].astype("category")
    df = df.sort_values("timestamp").reset_index(drop=True)

    cards = (
        df.groupby("cardholder_id", observed=True)
        .agg(transactions=("transaction_id", "count"),
             total_amount=("amount", "sum"),
             avg_amount=("amount", "mean"),
             max_amount=("amount", "max"),
             actual_fraud=("is_fraud", "sum"),
             flagged=("flagged_fraud", "sum"),
             burst_transactions=("velocity_flag", "sum"),
             unusual_spend=("unusual_spend_flag", "sum"),
             max_in_10min=("txn_count_10min", "max"))
        .reset_index()
    )
    cards[["total_amount", "avg_amount", "max_amount"]] = cards[["total_amount", "avg_amount", "max_amount"]].round(2)

    STATE.update(df=df, thresholds=thresholds, quality=quality, cards=cards)
    pd.to_pickle({"stamp": stamp, "df": df, "thresholds": thresholds,
                  "quality": quality, "cards": cards}, cache)


@app.before_request
def ensure_loaded():
    if request.path.startswith("/api/"):
        load_data()


# ------------------------------------------------------------------- helpers
def to_number(value, name):
    if value in (None, ""):
        return None
    try:
        return float(value)
    except ValueError:
        raise ApiError(f"'{name}' must be a number.")


def to_date(value, name):
    if value in (None, ""):
        return None
    try:
        return pd.Timestamp(value)
    except Exception:
        raise ApiError(f"'{name}' must be a date like 2024-03-15.")


def apply_filters(df, args):
    """Search and filters shared by the explorer, flagged list and CSV downloads."""
    txn = args.get("transaction_id", "").strip()
    card = args.get("cardholder_id", "").strip()
    if txn:
        df = df[df["transaction_id"].str.contains(txn, case=False, regex=False)]
    if card:
        df = df[df["cardholder_id"].str.contains(card, case=False, regex=False)]

    d_from = to_date(args.get("date_from"), "date_from")
    d_to = to_date(args.get("date_to"), "date_to")
    if d_from is not None:
        df = df[df["timestamp"] >= d_from]
    if d_to is not None:
        df = df[df["timestamp"] < d_to + pd.Timedelta(days=1)]
    if d_from is not None and d_to is not None and d_from > d_to:
        raise ApiError("Start date must be before end date.")

    a_min = to_number(args.get("min_amount"), "min_amount")
    a_max = to_number(args.get("max_amount"), "max_amount")
    if a_min is not None:
        df = df[df["amount"] >= a_min]
    if a_max is not None:
        df = df[df["amount"] <= a_max]
    if a_min is not None and a_max is not None and a_min > a_max:
        raise ApiError("Minimum amount cannot exceed maximum amount.")

    status = args.get("status", "all")
    if status == "fraud":
        df = df[df["is_fraud"] == 1]
    elif status == "normal":
        df = df[df["is_fraud"] == 0]
    elif status != "all":
        raise ApiError("status must be all, fraud or normal.")

    flagged = args.get("flagged", "all")
    if flagged == "yes":
        df = df[df["flagged_fraud"] == 1]
    elif flagged == "no":
        df = df[df["flagged_fraud"] == 0]

    rule = args.get("rule", "")
    if rule:
        if rule not in RULE_LABELS:
            raise ApiError("Unknown rule.")
        df = df[df[rule] == 1]
    return df


def paginate(df, args, default_size=25):
    try:
        page = max(int(args.get("page", 1)), 1)
        size = min(max(int(args.get("per_page", default_size)), 1), 200)
    except ValueError:
        raise ApiError("page and per_page must be whole numbers.")
    total = len(df)
    pages = max((total + size - 1) // size, 1)
    page = min(page, pages)
    chunk = df.iloc[(page - 1) * size: page * size]
    return chunk, {"page": page, "per_page": size, "total": total, "pages": pages}


def records(df, cols=TABLE_COLS):
    out = df[cols].copy()
    out["timestamp"] = out["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    for col in out.select_dtypes(include="category").columns:
        out[col] = out[col].astype(str)
    out["amount"] = out["amount"].round(2)
    out["txn_count_10min"] = out["txn_count_10min"].astype(int)
    out["is_fraud"] = out["is_fraud"].astype(int)
    out["flagged_fraud"] = out["flagged_fraud"].astype(int)
    return out.to_dict(orient="records")


def csv_response(df, filename):
    out = df[TABLE_COLS].copy()
    buffer = io.StringIO()
    out.to_csv(buffer, index=False)
    return Response(buffer.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={filename}"})


def summary_numbers(df):
    metrics = fa.confusion_metrics(df)
    fraud = int(df["is_fraud"].sum())
    return {
        "total_transactions": int(len(df)),
        "fraud_transactions": fraud,
        "normal_transactions": int(len(df) - fraud),
        "fraud_percentage": round(fa.safe_divide(fraud, len(df)) * 100, 4),
        "total_fraud_amount": round(float(df.loc[df["is_fraud"] == 1, "amount"].sum()), 2),
        "flagged_transactions": int(df["flagged_fraud"].sum()),
        **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in metrics.items()},
    }


# --------------------------------------------------------------------- pages
@app.route("/")
def home():
    return render_template("index.html", page="home")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html", page="dashboard")


@app.route("/transactions")
def transactions_page():
    return render_template("transactions.html", page="transactions")


@app.route("/fraud-detection")
def fraud_detection_page():
    return render_template("fraud_detection.html", page="fraud")


@app.route("/cardholders")
def cardholder_page():
    return render_template("cardholder.html", page="cardholder")


@app.route("/reports")
def reports_page():
    return render_template("reports.html", page="reports")


@app.route("/about")
def about_page():
    return render_template("about.html", page="about")


# ----------------------------------------------------------------------- API
@app.route("/api/summary")
def api_summary():
    df = STATE["df"]
    data = summary_numbers(df)
    data["data_source"] = STATE["source"]
    data["cardholders"] = int(df["cardholder_id"].nunique())
    data["date_min"] = df["timestamp"].min().strftime("%Y-%m-%d")
    data["date_max"] = df["timestamp"].max().strftime("%Y-%m-%d")
    data["thresholds"] = STATE["thresholds"]
    data["quality"] = [{"check": k, "value": int(v)} for k, v in STATE["quality"]]
    return jsonify(data)


@app.route("/api/dashboard")
def api_dashboard():
    df = STATE["df"]
    fraud = df[df["is_fraud"] == 1]

    daily = df.groupby("transaction_date").agg(total=("transaction_id", "count"), fraud=("is_fraud", "sum")).reset_index()
    cat = df.groupby("merchant_category", observed=True).agg(total=("transaction_id", "count"), fraud=("is_fraud", "sum")).reset_index()
    cat["fraud_rate"] = (cat["fraud"] / cat["total"] * 100).round(3)
    cat["merchant_category"] = cat["merchant_category"].astype(str)
    hour = df.groupby("transaction_hour").agg(total=("transaction_id", "count"), fraud=("is_fraud", "sum")).reset_index()
    order = fa.AMOUNT_LABELS
    band = df.groupby("amount_band").agg(total=("transaction_id", "count"), fraud=("is_fraud", "sum")).reindex(order).fillna(0).reset_index()
    fraud_types = fraud["fraud_type"].value_counts().head(8)

    return jsonify({
        "summary": summary_numbers(df),
        "trend": daily.to_dict(orient="records"),
        "by_category": cat.sort_values("fraud", ascending=False).to_dict(orient="records"),
        "by_hour": hour.to_dict(orient="records"),
        "by_amount_band": band.astype({"total": int, "fraud": int}).to_dict(orient="records"),
        "fraud_types": [{"fraud_type": k, "count": int(v)} for k, v in fraud_types.items()],
    })


@app.route("/api/transactions")
def api_transactions():
    df = apply_filters(STATE["df"], request.args)
    chunk, meta = paginate(df, request.args)
    return jsonify({"rows": records(chunk), **meta})


@app.route("/api/fraud-analysis")
def api_fraud_analysis():
    df = STATE["df"]
    metrics = fa.confusion_metrics(df)
    rules = fa.rule_performance(df).to_dict(orient="records")
    for row in rules:
        row["label"] = RULE_LABELS[row["rule"]]
    flagged = apply_filters(df[df["flagged_fraud"] == 1], request.args)
    flagged = flagged.sort_values(["rule_hits", "amount"], ascending=[False, False])
    chunk, meta = paginate(flagged, request.args, default_size=20)
    return jsonify({
        "metrics": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in metrics.items()},
        "rules": rules,
        "thresholds": STATE["thresholds"],
        "rows": records(chunk),
        **meta,
    })


@app.route("/api/cardholders")
def api_cardholders():
    cards = STATE["cards"]
    q = request.args.get("q", "").strip()
    if q:
        cards = cards[cards["cardholder_id"].str.contains(q, case=False, regex=False)]
    sort = request.args.get("sort", "burst_transactions")
    if sort not in cards.columns:
        raise ApiError("Invalid sort column.")
    cards = cards.sort_values([sort, "transactions"], ascending=False)
    chunk, meta = paginate(cards, request.args, default_size=15)
    return jsonify({"rows": chunk.to_dict(orient="records"), **meta})


@app.route("/api/cardholders/<card_id>")
def api_cardholder_detail(card_id):
    df = STATE["df"]
    rows = df[df["cardholder_id"] == card_id]
    if rows.empty:
        raise ApiError("Cardholder not found.", 404)
    bursts = rows[rows["velocity_flag"] == 1]
    unusual = rows[rows["unusual_spend_flag"] == 1]
    history, meta = paginate(rows.sort_values("timestamp", ascending=False), request.args, default_size=20)
    return jsonify({
        "cardholder_id": card_id,
        "summary": {
            "transactions": int(len(rows)),
            "total_amount": round(float(rows["amount"].sum()), 2),
            "average_amount": round(float(rows["amount"].mean()), 2),
            "actual_fraud": int(rows["is_fraud"].sum()),
            "flagged": int(rows["flagged_fraud"].sum()),
            "burst_transactions": int(len(bursts)),
            "unusual_spend": int(len(unusual)),
        },
        "bursts": records(bursts.head(50)),
        "unusual": records(unusual.head(50)),
        "history": records(history),
        **meta,
    })


@app.route("/api/reports/<name>")
def api_report(name):
    df = STATE["df"]
    if name == "filtered_transactions.csv":
        return csv_response(apply_filters(df, request.args), name)
    if name == "flagged_transactions.csv":
        return csv_response(apply_filters(df[df["flagged_fraud"] == 1], request.args), name)
    if name == "actual_fraud_transactions.csv":
        return csv_response(apply_filters(df[df["is_fraud"] == 1], request.args), name)
    if name == "kpi_summary.csv":
        s = summary_numbers(df)
        out = pd.DataFrame(list(s.items()), columns=["metric", "value"])
    elif name == "rule_performance.csv":
        out = fa.rule_performance(df)
    elif name == "cardholder_summary.csv":
        out = STATE["cards"]
    elif name == "data_quality_report.csv":
        out = pd.DataFrame(STATE["quality"], columns=["check", "value"])
    else:
        raise ApiError("Unknown report.", 404)
    buffer = io.StringIO()
    out.to_csv(buffer, index=False)
    return Response(buffer.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={name}"})


@app.route("/api/oracle-status")
def api_oracle_status():
    """Optional: reports whether Oracle is configured and reachable (env vars ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN)."""
    user, pwd, dsn = (os.getenv("ORACLE_USER"), os.getenv("ORACLE_PASSWORD"), os.getenv("ORACLE_DSN"))
    if not (user and pwd and dsn):
        return jsonify({"configured": False, "message": "Oracle not configured. The website is using the CSV file."})
    try:
        import oracledb
        with oracledb.connect(user=user, password=pwd, dsn=dsn) as conn:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*), SUM(IS_FRAUD) FROM CC_FRAUD_TRANSACTIONS")
            total, fraud = cur.fetchone()
        df = STATE["df"]
        return jsonify({"configured": True, "oracle_total": int(total), "oracle_fraud": int(fraud or 0),
                        "python_total": int(len(df)), "python_fraud": int(df["is_fraud"].sum()),
                        "reconciled": int(total) == len(df) and int(fraud or 0) == int(df["is_fraud"].sum())})
    except Exception as exc:
        return jsonify({"configured": True, "error": str(exc)}), 502


@app.route("/check")
def check_page():
    return render_template("check.html", page="check")


@app.route("/api/check", methods=["POST"])
def api_check():
    """Apply the same three rules to a transaction typed in by the user."""
    body = request.get_json(silent=True) or {}
    df = STATE["df"]
    th = STATE["thresholds"]

    amount = to_number(str(body.get("amount", "")).strip(), "amount")
    if amount is None or amount <= 0:
        raise ApiError("Enter an amount greater than 0.")
    ts_text = str(body.get("timestamp", "")).strip()
    if not ts_text:
        raise ApiError("Enter the transaction date and time.")
    ts = to_date(ts_text, "timestamp")
    card_id = str(body.get("cardholder_id", "")).strip()

    history = df[df["cardholder_id"] == card_id] if card_id else df.iloc[0:0]
    known_card = len(history) > 0

    # Rule 1: high value (needs no card history)
    r1 = amount >= th["high_value_threshold_p99"]
    r1_text = f"Amount {amount:,.2f} vs high-value threshold {th['high_value_threshold_p99']:,.2f}"

    # Rule 2: velocity - this transaction plus earlier ones in the previous 10 minutes
    if known_card:
        window = history[(history["timestamp"] >= ts - pd.Timedelta(minutes=10)) & (history["timestamp"] <= ts)]
        count = len(window) + 1
        r2 = count >= 3
        r2_text = f"{count} transactions on this card in the 10 minutes up to this time (rule fires at 3 or more)"
    else:
        r2, r2_text = False, "Not evaluated: cardholder ID not found in the dataset"

    # Rule 3: unusual spend vs this card's average
    if known_card:
        avg = float(history["amount"].mean())
        r3 = amount > 4 * avg and amount >= th["unusual_spend_overall_p90"]
        r3_text = f"Card average {avg:,.2f}; needs amount above {4 * avg:,.2f} and above {th['unusual_spend_overall_p90']:,.2f}"
    else:
        r3, r3_text = False, "Not evaluated: cardholder ID not found in the dataset"

    rules = [
        {"rule": "High-value transaction", "fired": bool(r1), "detail": r1_text},
        {"rule": "Velocity (3+ in 10 min)", "fired": bool(r2), "detail": r2_text},
        {"rule": "Unusual spend vs card average", "fired": bool(r3), "detail": r3_text},
    ]
    return jsonify({
        "flagged": bool(r1 or r2 or r3),
        "rules": rules,
        "known_card": bool(known_card),
        "card_transactions": int(len(history)),
    })


if __name__ == "__main__":
    load_data()
    print(f"Loaded {len(STATE['df']):,} cleaned transactions from {STATE['source']}")
    app.run(debug=False, host="127.0.0.1", port=5000)
