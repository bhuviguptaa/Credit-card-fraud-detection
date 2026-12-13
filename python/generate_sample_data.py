"""Create a clearly labelled synthetic smoke-test file so the pipeline can be tested without Kaggle."""

from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
n_normal = 5000
cardholders = [f"CH-{i:08d}" for i in range(1, 61)]
start = pd.Timestamp("2024-01-01")
end = pd.Timestamp("2024-03-31 23:59:59")

merchants = ["FreshMart", "CityFuel", "CloudNine Travel", "TechHub", "Cafe Aroma",
             "Metro Pharmacy", "StylePoint", "StreamBox", "BookNook", "HomeDepot"]
categories = ["Grocery", "Fuel", "Travel", "Electronics", "Dining",
              "Pharmacy", "Fashion", "Subscription", "Books", "Home"]
countries = ["US", "US", "US", "US", "CA", "GB", "US", "US", "US", "US"]

rows = []
for i in range(n_normal):
    ts = start + pd.to_timedelta(int(rng.integers(0, int((end - start).total_seconds()))), unit="s")
    amount = float(np.round(rng.lognormal(mean=4.1, sigma=0.65), 2))
    rows.append({
        "transaction_id": f"TXN{i+1:07d}",
        "cardholder_id": str(rng.choice(cardholders)),
        "timestamp": ts,
        "merchant_name": str(rng.choice(merchants)),
        "merchant_category": str(rng.choice(categories)),
        "mcc": f"{rng.integers(1000, 9999)}",
        "merchant_city": str(rng.choice(["Austin", "Dallas", "Seattle", "Chicago", "Miami"])),
        "merchant_state": str(rng.choice(["TX", "WA", "IL", "FL"])),
        "merchant_country": str(rng.choice(countries)),
        "amount": amount,
        "currency": "USD",
        "is_online": int(rng.random() < 0.35),
        "is_recurring": int(rng.random() < 0.08),
        "is_international": int(rng.random() < 0.06),
        "is_fraud": 0,
        "fraud_type": "NONE",
    })

fraud_types = ["Stolen Card", "Card Not Present", "Account Takeover", "Velocity Fraud"]
fraud_rows = []
fid = n_normal
for card in rng.choice(cardholders, size=12, replace=False):
    burst_start = start + pd.to_timedelta(int(rng.integers(0, 80)), unit="D") + pd.Timedelta(hours=2)
    for j in range(4):
        fid += 1
        fraud_rows.append({
            "transaction_id": f"TXN{fid:07d}", "cardholder_id": str(card),
            "timestamp": burst_start + pd.Timedelta(minutes=j * 2),
            "merchant_name": "QuickCash Online", "merchant_category": "Electronics",
            "mcc": "5999", "merchant_city": "Unknown", "merchant_state": "NA",
            "merchant_country": "RU", "amount": round(float(rng.uniform(600, 2400)), 2),
            "currency": "USD", "is_online": 1, "is_recurring": 0,
            "is_international": 1, "is_fraud": 1,
            "fraud_type": str(rng.choice(fraud_types)),
        })

for _ in range(30):
    fid += 1
    ts = start + pd.to_timedelta(int(rng.integers(0, 90)), unit="D") + pd.Timedelta(hours=0, minutes=int(rng.integers(0, 15)))
    fraud_rows.append({
        "transaction_id": f"TXN{fid:07d}", "cardholder_id": str(rng.choice(cardholders)),
        "timestamp": ts, "merchant_name": "Luxury Watches Intl",
        "merchant_category": "Fashion", "mcc": "5944",
        "merchant_city": "Dubai", "merchant_state": "NA", "merchant_country": "AE",
        "amount": round(float(rng.uniform(1200, 5000)), 2), "currency": "USD",
        "is_online": 1, "is_recurring": 0, "is_international": 1,
        "is_fraud": 1, "fraud_type": str(rng.choice(fraud_types)),
    })

df = pd.concat([pd.DataFrame(rows), pd.DataFrame(fraud_rows)], ignore_index=True)
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

dup = df.sample(12, random_state=7).copy()
df = pd.concat([df, dup], ignore_index=True)

bad = pd.DataFrame([{
    "transaction_id": "BAD001", "cardholder_id": "CH-00000001", "timestamp": "not-a-date",
    "merchant_name": "Broken", "merchant_category": "Grocery", "mcc": "5411",
    "merchant_city": "Austin", "merchant_state": "TX", "merchant_country": "US",
    "amount": 25.0, "currency": "USD", "is_online": 0, "is_recurring": 0,
    "is_international": 0, "is_fraud": 0, "fraud_type": "NONE",
}, {
    "transaction_id": "BAD002", "cardholder_id": "CH-00000002", "timestamp": "2024-02-10 12:00:00",
    "merchant_name": "Broken", "merchant_category": "Fuel", "mcc": "5541",
    "merchant_city": "Dallas", "merchant_state": "TX", "merchant_country": "US",
    "amount": -10.0, "currency": "USD", "is_online": 0, "is_recurring": 0,
    "is_international": 0, "is_fraud": 0, "fraud_type": "NONE",
}])
df = pd.concat([df, bad], ignore_index=True)

out = Path("data/sample_synthetic_transactions.csv")
out.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(out, index=False)
print(f"Wrote {len(df):,} smoke-test rows to {out}")
