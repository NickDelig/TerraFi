from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit


DATA_DIR = Path(__file__).parent / "data" / "v2"

RANDOM_STATE = 42

df = pd.read_csv(
    DATA_DIR / "synthetic_swap_dataset_v2.csv"
)

print("=" * 60)
print("TERRAFI VERSION 2 - CUSTOMER-GROUPED DATA SPLITTING")
print("=" * 60)

# --------------------------------------------------
# VALIDATE INPUT
# --------------------------------------------------

assert len(df) == 10_000
assert df["customer_id"].nunique() == 5_000
assert not df.duplicated(
    subset=["customer_id", "swap_id"]
).any()

assert set(df["accepted_swap"].unique()) == {0, 1}

# --------------------------------------------------
# FIRST SPLIT: DEVELOPMENT / TEST
# --------------------------------------------------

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

# --------------------------------------------------
# SECOND SPLIT: TRAINING / VALIDATION
# --------------------------------------------------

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

# Reset indexes without deprecated inplace usage.
train_df = train_df.reset_index(drop=True)
validation_df = validation_df.reset_index(drop=True)
test_df = test_df.reset_index(drop=True)

# --------------------------------------------------
# VALIDATE SPLITS
# --------------------------------------------------

train_customers = set(train_df["customer_id"])
validation_customers = set(validation_df["customer_id"])
test_customers = set(test_df["customer_id"])

assert train_customers.isdisjoint(validation_customers)
assert train_customers.isdisjoint(test_customers)
assert validation_customers.isdisjoint(test_customers)

assert len(train_df) + len(validation_df) + len(test_df) == len(df)

for dataset in [train_df, validation_df, test_df]:
    assert dataset["customer_id"].nunique() * 2 == len(dataset)
    assert set(dataset["accepted_swap"].unique()) == {0, 1}

# --------------------------------------------------
# SAVE DATASETS
# --------------------------------------------------

train_df.to_csv(
    DATA_DIR / "train_v2.csv",
    index=False,
)

validation_df.to_csv(
    DATA_DIR / "validation_v2.csv",
    index=False,
)

test_df.to_csv(
    DATA_DIR / "test_v2.csv",
    index=False,
)

# --------------------------------------------------
# REPORT
# --------------------------------------------------

datasets = {
    "Training": train_df,
    "Validation": validation_df,
    "Testing": test_df,
}

for name, dataset in datasets.items():

    print(f"\n{name} dataset")
    print("-" * 40)

    print("Records:", len(dataset))
    print("Customers:", dataset["customer_id"].nunique())

    print(
        "Acceptance rate:",
        f"{dataset['accepted_swap'].mean() * 100:.2f}%",
    )

print("\nCUSTOMER OVERLAP: NONE")
print("Both recommendations remain in the same split.")
print("All original records preserved.")

print("\nSaved:")
print("train_v2.csv")
print("validation_v2.csv")
print("test_v2.csv")

print("\nVERSION 2 SPLITTING COMPLETED SUCCESSFULLY!")