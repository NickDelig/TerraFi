from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit


DATA_DIR = Path(__file__).parent / "data"
RANDOM_STATE = 42

df = pd.read_csv(DATA_DIR / "synthetic_swap_dataset.csv")

print("=" * 60)
print("TERRAFI CUSTOMER-GROUPED DATASET SPLITTING")
print("=" * 60)

# First split: 85% development data, 15% test data.
test_splitter = GroupShuffleSplit(
    n_splits=1,
    test_size=0.15,
    random_state=RANDOM_STATE,
)

train_val_idx, test_idx = next(
    test_splitter.split(
        df,
        groups=df["customer_id"],
    )
)

train_val_df = df.iloc[train_val_idx].copy()
test_df = df.iloc[test_idx].copy()

# Second split: 70% training, 15% validation overall.
validation_fraction = 0.15 / 0.85

validation_splitter = GroupShuffleSplit(
    n_splits=1,
    test_size=validation_fraction,
    random_state=RANDOM_STATE,
)

train_idx, validation_idx = next(
    validation_splitter.split(
        train_val_df,
        groups=train_val_df["customer_id"],
    )
)

train_df = train_val_df.iloc[train_idx].copy()
validation_df = train_val_df.iloc[validation_idx].copy()

# Reset indexes.
train_df.reset_index(drop=True, inplace=True)
validation_df.reset_index(drop=True, inplace=True)
test_df.reset_index(drop=True, inplace=True)

# Verify that customers do not overlap between datasets.
train_customers = set(train_df["customer_id"])
validation_customers = set(validation_df["customer_id"])
test_customers = set(test_df["customer_id"])

assert train_customers.isdisjoint(validation_customers)
assert train_customers.isdisjoint(test_customers)
assert validation_customers.isdisjoint(test_customers)

# Verify that all original records are preserved.
assert len(train_df) + len(validation_df) + len(test_df) == len(df)

# Save datasets.
train_df.to_csv(DATA_DIR / "train.csv", index=False)
validation_df.to_csv(DATA_DIR / "validation.csv", index=False)
test_df.to_csv(DATA_DIR / "test.csv", index=False)

# Report results.
datasets = {
    "Training": train_df,
    "Validation": validation_df,
    "Testing": test_df,
}

for name, dataset in datasets.items():
    print(f"\n{name} dataset")
    print("-" * 40)
    print(f"Records: {len(dataset)}")
    print(f"Customers: {dataset['customer_id'].nunique()}")
    print(
        f"Acceptance rate: "
        f"{dataset['accepted_swap'].mean() * 100:.2f}%"
    )

print("\nCustomer overlap: NONE")
print("All original records preserved.")

print("\nDataset files saved:")
print("ml/data/train.csv")
print("ml/data/validation.csv")
print("ml/data/test.csv")

print("\nSPLITTING COMPLETED SUCCESSFULLY!")