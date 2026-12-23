
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"

transactions = pd.read_csv(
    DATA_DIR / "synthetic_transactions.csv"
)

customers = pd.read_csv(
    DATA_DIR / "synthetic_customer_metadata.csv"
)

print("=" * 50)
print("TERRAFI DATASET VALIDATION")
print("=" * 50)

# 1. Dataset dimensions
print("\n1. Dataset dimensions")
print("Customers:", len(customers))
print("Transactions:", len(transactions))

# 2. Unique customers
print("\n2. Unique customers")
print("Metadata:", customers["customer_id"].nunique())
print("Transactions:", transactions["customer_id"].nunique())

# 3. Transaction IDs
print("\n3. Duplicate transaction IDs")
print(transactions["transaction_id"].duplicated().sum())

# 4. Missing values
print("\n4. Missing values")
print(transactions.isnull().sum())

# 5. Transactions per customer
counts = transactions.groupby("customer_id").size()

print("\n5. Transactions per customer")
print("Minimum:", counts.min())
print("Maximum:", counts.max())
print("Average:", round(counts.mean(), 2))

# 6. Transaction dates
dates = pd.to_datetime(
    transactions["occurred_on"],
    errors="coerce"
)

print("\n6. Transaction dates")
print("Invalid dates:", dates.isna().sum())
print("Earliest:", dates.min())
print("Latest:", dates.max())

# 7. Check customer references
unknown_customers = set(
    transactions["customer_id"]
) - set(customers["customer_id"])

print("\n7. Unknown customer references")
print(len(unknown_customers))

print("\nValidation finished.")
