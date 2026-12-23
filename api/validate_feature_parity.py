from pathlib import Path

import numpy as np
import pandas as pd

from api.feature_engineering import (
    build_model_input,
    MODEL_FEATURES,
)


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "ml" / "data"

transactions = pd.read_csv(
    DATA_DIR / "synthetic_transactions.csv"
)

training_features = pd.read_csv(
    DATA_DIR / "synthetic_swap_features.csv"
)

print("=" * 65)
print("TERRAFI API FEATURE PARITY VALIDATION")
print("=" * 65)

# Select a reproducible sample of customers.
customer_ids = (
    transactions["customer_id"]
    .drop_duplicates()
    .sort_values()
    .head(25)
    .tolist()
)

numeric_features = [
    feature
    for feature in MODEL_FEATURES
    if feature != "swap_id"
]

comparisons = 0
max_difference = 0.0

for customer_id in customer_ids:

    customer_transactions = transactions[
        transactions["customer_id"] == customer_id
    ]

    # Convert the customer's transaction history
    # into the format expected by the API.
    transaction_records = (
        customer_transactions[
            [
                "merchant_id",
                "amount_eur",
                "occurred_on",
                "payment_method",
            ]
        ]
        .to_dict(orient="records")
    )

    for swap_id in ["fashion", "energy"]:

        # Generate features using the API implementation.
        api_features = build_model_input(
            transaction_records,
            swap_id,
        )

        # Retrieve the corresponding original training row.
        expected = training_features[
            (training_features["customer_id"] == customer_id)
            & (training_features["swap_id"] == swap_id)
        ]

        assert len(expected) == 1, (
            f"Expected exactly one training row for "
            f"{customer_id}, {swap_id}"
        )

        expected = expected.iloc[0]

        # Verify categorical feature.
        assert api_features.iloc[0]["swap_id"] == expected["swap_id"]

        # Compare all numeric model features.
        api_values = api_features[numeric_features].iloc[0].to_numpy(
            dtype=float
        )

        expected_values = expected[numeric_features].to_numpy(
            dtype=float
        )

        differences = np.abs(
            api_values - expected_values
        )

        current_max_difference = float(
            differences.max()
        )

        max_difference = max(
            max_difference,
            current_max_difference,
        )

        np.testing.assert_allclose(
            api_values,
            expected_values,
            rtol=1e-10,
            atol=1e-10,
            err_msg=(
                f"Feature mismatch for customer "
                f"{customer_id}, swap {swap_id}"
            ),
        )

        comparisons += 1


print("\nVALIDATION RESULTS")
print("-" * 45)

print("Customers tested:", len(customer_ids))
print("Smart Swaps tested: 2")
print("Feature combinations compared:", comparisons)
print("Numeric features compared:", len(numeric_features))
print("Maximum absolute difference:", f"{max_difference:.12f}")

assert comparisons == 50

print("\nALL FEATURE VALUES MATCH THE TRAINING PIPELINE!")