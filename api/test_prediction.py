from pathlib import Path
import json
import urllib.request

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "ml" / "data"
V2_DIR = DATA_DIR / "v2"

API_URL = "http://127.0.0.1:8000/predict"

# Load synthetic transaction history.
with pd.option_context("mode.max_threads", 1):

    transactions_df = pd.read_csv(
        DATA_DIR / "synthetic_transactions.csv"
    )

    test_df = pd.read_csv(
        V2_DIR / "test_v2.csv"
    )

    expected_df = pd.read_csv(
        V2_DIR / "test_predictions_v2.csv"
    )

# Select a reproducible customer from the test set.
customer_id = test_df["customer_id"].iloc[0]

customer_transactions = transactions_df[
    transactions_df["customer_id"] == customer_id
].sort_values("occurred_on")

assert 20 <= len(customer_transactions) <= 120

print("=" * 65)
print("TERRAFI API - END-TO-END PREDICTION TEST")
print("=" * 65)

print("\nCustomer:", customer_id)
print("Transactions:", len(customer_transactions))

for swap_id in ["fashion", "energy"]:

    # Create the exact request format expected by React.
    transaction_records = []

    for _, row in customer_transactions.iterrows():

        transaction_records.append({
            "merchantId": row["merchant_id"],
            "amount": float(row["amount_eur"]),
            "occurredOn": pd.to_datetime(
                row["occurred_on"]
            ).date().isoformat(),
            "method": row["payment_method"],
        })

    payload = {
        "swapId": swap_id,
        "transactions": transaction_records,
    }

    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
        },
        method="POST",
    )

    # Call FastAPI.
    with urllib.request.urlopen(request) as response:
        result = json.loads(response.read().decode("utf-8"))

        assert response.status == 200

    # Retrieve the expected offline prediction.
    expected = expected_df[
        (expected_df["customer_id"] == customer_id)
        & (expected_df["swap_id"] == swap_id)
    ]

    assert len(expected) == 1

    expected_probability = float(
    expected.iloc[0]["acceptance_probability"]
    )

    expected_rounded = round(expected_probability, 4)

    actual_probability = result["acceptance_probability"]

    difference = abs(
    actual_probability - expected_rounded
    )

    print(f"\n{swap_id.upper()} SMART SWAP")
    print("-" * 45)

    print(
        "API acceptance probability:",
        f"{actual_probability:.8f}",
    )

    print(
    "Offline acceptance probability (rounded):",
    f"{expected_rounded:.8f}",
    )

    print(
        "Absolute difference:",
        f"{difference:.10f}",
    )

    print(
        "Predicted acceptance:",
        result["predicted_acceptance"],
    )

    print(
        "HTTP response:",
        "200 OK",
    )

    # Verify prediction consistency.
    assert difference < 1e-8
    assert (
        result["predicted_acceptance"]
        == bool(expected.iloc[0]["predicted_acceptance"])
    )

print("\nALL API PREDICTION TESTS PASSED!")