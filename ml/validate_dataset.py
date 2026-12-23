
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"

df = pd.read_csv(
    DATA_DIR / "synthetic_swap_dataset.csv"
)

metadata = pd.read_csv(
    DATA_DIR / "synthetic_acceptance_metadata.csv"
)

print("=" * 55)
print("TERRAFI FINAL ML DATASET VALIDATION")
print("=" * 55)

# 1. Dataset dimensions
assert len(df) == 10_000
assert df["customer_id"].nunique() == 5_000

print("\n1. Dataset dimensions: PASSED")

# 2. Valid target values
assert set(df["accepted_swap"].unique()) == {0, 1}

print("2. Binary target variable: PASSED")

# 3. Every customer must have two records
counts = df.groupby("customer_id").size()

assert (counts == 2).all()

print("3. Two recommendations per customer: PASSED")

# 4. No duplicate customer-swap combinations
assert not df.duplicated(
    subset=["customer_id", "swap_id"]
).any()

print("4. Duplicate combinations: NONE")

# 5. Both swaps must have accepted and rejected examples
for swap in ["fashion", "energy"]:

    subset = df[df["swap_id"] == swap]

    assert set(subset["accepted_swap"].unique()) == {0, 1}

print("5. Both swaps contain both classes: PASSED")

# 6. No missing values
assert df.isnull().sum().sum() == 0

print("6. Missing values: NONE")

# 7. Check that hidden information is not in training data
forbidden_columns = [
    "persona",
    "green_affinity",
    "price_sensitivity",
    "customer_effect",
    "acceptance_probability",
    "label_flipped",
]

for column in forbidden_columns:
    assert column not in df.columns, (
        f"Potential data leakage: {column}"
    )

print("7. Hidden metadata leakage check: PASSED")

# 8. Metadata must remain separate
assert len(metadata) == 10_000

assert "acceptance_probability" in metadata.columns
assert "persona" in metadata.columns

print("8. Separate acceptance metadata: PASSED")

# 9. Display target distribution
print("\nTARGET DISTRIBUTION")
print("-" * 40)

print(df["accepted_swap"].value_counts())

print("\nAcceptance percentages:")
print(
    df.groupby("swap_id")["accepted_swap"]
    .mean()
    .mul(100)
    .round(2)
)

# 10. Check acceptance variation among customers
customer_acceptance = df.groupby("customer_id")[
    "accepted_swap"
].sum()

print("\nCUSTOMER ACCEPTANCE PATTERNS")
print("-" * 40)

print("Accepted neither:",
      (customer_acceptance == 0).sum())

print("Accepted one:",
      (customer_acceptance == 1).sum())

print("Accepted both:",
      (customer_acceptance == 2).sum())

print("\nALL FINAL VALIDATION CHECKS PASSED!")
