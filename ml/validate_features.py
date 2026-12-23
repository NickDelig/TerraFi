
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"

df = pd.read_csv(
    DATA_DIR / "synthetic_swap_features.csv"
)

print("=" * 55)
print("TERRAFI FEATURE DATASET VALIDATION")
print("=" * 55)

# 1. Dataset dimensions
assert len(df) == 10_000
assert df["customer_id"].nunique() == 5_000

print("\n1. Dataset dimensions: PASSED")

# 2. Each customer must have exactly two records.
records_per_customer = df.groupby("customer_id").size()

assert (records_per_customer == 2).all()

print("2. Two records per customer: PASSED")

# 3. No duplicate customer-swap combinations.
assert not df.duplicated(
    subset=["customer_id", "swap_id"]
).any()

print("3. Duplicate combinations: NONE")

# 4. Correct recommendation categories.
assert set(df["swap_id"].unique()) == {
    "fashion", "energy"
}

print("4. Smart Swap categories: PASSED")

# 5. No missing values.
assert df.isnull().sum().sum() == 0

print("5. Missing values: NONE")

# 6. Spending shares must be between 0 and 1.
share_columns = [
    "high_esg_spend_share",
    "low_esg_spend_share",
    "pay_later_spend_share",
    "recent_spend_share_30d",
    "category_spend_share",
]

for column in share_columns:
    assert df[column].between(0, 1).all(), column

print("6. Spending percentages: PASSED")

# 7. Correct Fashion configuration.
fashion = df[df["swap_id"] == "fashion"]

assert (fashion["from_esg"] == 28).all()
assert (fashion["to_esg"] == 91).all()
assert (fashion["esg_delta"] == 63).all()
assert (fashion["price_delta_eur"] == 12).all()

print("7. Fashion swap configuration: PASSED")

# 8. Correct Energy configuration.
energy = df[df["swap_id"] == "energy"]

assert (energy["from_esg"] == 42).all()
assert (energy["to_esg"] == 87).all()
assert (energy["esg_delta"] == 45).all()
assert (energy["price_delta_eur"] == 6).all()

print("8. Energy swap configuration: PASSED")

# 9. Valid purchase history features.
assert (df["tx_count_6m"] >= 20).all()
assert (df["total_spend_6m"] > 0).all()
assert (df["from_merchant_spend"] <= df["total_spend_6m"] + 0.01).all()

print("9. Customer spending features: PASSED")

# 10. Display some statistics.
print("\nFEATURE SUMMARY")
print("=" * 55)

print(
    df.groupby("swap_id")[
        [
            "total_spend_6m",
            "avg_ticket_6m",
            "spend_weighted_esg_6m",
            "category_spend_share",
            "price_delta_eur",
            "esg_delta",
        ]
    ].mean().round(2)
)

print("\nALL FEATURE VALIDATION CHECKS PASSED!")
