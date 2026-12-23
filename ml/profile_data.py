
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"

transactions = pd.read_csv(
    DATA_DIR / "synthetic_transactions.csv"
)

metadata = pd.read_csv(
    DATA_DIR / "synthetic_customer_metadata.csv"
)

# Join hidden persona information for analysis only.
df = transactions.merge(
    metadata[["customer_id", "persona"]],
    on="customer_id",
    how="left",
    validate="many_to_one",
)

# Calculate spending categories.
df["high_esg_spend"] = (
    df["merchant_esg"] >= 70
) * df["amount_eur"]

df["low_esg_spend"] = (
    df["merchant_esg"] < 40
) * df["amount_eur"]

# Aggregate spending information per persona.
profile = df.groupby("persona").agg(
    customers=("customer_id", "nunique"),
    transactions=("transaction_id", "count"),
    total_spending=("amount_eur", "sum"),
    avg_transaction=("amount_eur", "mean"),
    avg_merchant_esg=("merchant_esg", "mean"),
    total_high_esg_spending=("high_esg_spend", "sum"),
    total_low_esg_spending=("low_esg_spend", "sum"),
)

profile["high_esg_spend_pct"] = (
    profile["total_high_esg_spending"]
    / profile["total_spending"] * 100
)

profile["low_esg_spend_pct"] = (
    profile["total_low_esg_spending"]
    / profile["total_spending"] * 100
)

print("\nCUSTOMER BEHAVIOUR ANALYSIS")
print("=" * 75)

print(
    profile[
        [
            "customers",
            "transactions",
            "avg_transaction",
            "avg_merchant_esg",
            "high_esg_spend_pct",
            "low_esg_spend_pct",
        ]
    ].round(2).to_string()
)

print("\nOVERALL DATASET AVERAGES")
print("=" * 75)

print("Average transaction: €",
      round(df["amount_eur"].mean(), 2))

print("Average merchant ESG:",
      round(df["merchant_esg"].mean(), 2))

print("\nAnalysis completed.")
