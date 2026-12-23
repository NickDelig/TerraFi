from pathlib import Path
import json

import joblib
import pandas as pd

from api.feature_engineering import build_model_input


ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "ml" / "data"
V2_DIR = DATA_DIR / "v2"

TRANSACTIONS_PATH = DATA_DIR / "synthetic_transactions.csv"
TRAIN_PATH = V2_DIR / "train_v2.csv"

MODEL_PATH = ROOT_DIR / "ml" / "models" / "v2" / "best_model_v2.joblib"
METADATA_PATH = ROOT_DIR / "ml" / "models" / "v2" / "model_metadata_v2.json"

OUTPUT_PATH = ROOT_DIR / "api" / "demo_transactions.json"

AS_OF_DATE = pd.Timestamp("2026-10-01")
WINDOW_START = AS_OF_DATE - pd.DateOffset(months=6)


# --------------------------------------------------
# LOAD TRAINED MODEL AND THRESHOLD
# --------------------------------------------------

model = joblib.load(MODEL_PATH)

with open(METADATA_PATH, "r", encoding="utf-8") as file:
    metadata = json.load(file)

threshold = float(metadata["selected_f1_threshold"])

print("=" * 65)
print("TERRAFI - DEMO CUSTOMER SELECTION")
print("=" * 65)
print("Model:", metadata["selected_model"])
print(f"Classification threshold: {threshold:.2%}")


# --------------------------------------------------
# LOAD SYNTHETIC TRANSACTION DATA
# --------------------------------------------------

with pd.option_context("mode.max_threads", 1):
    train_df = pd.read_csv(
        TRAIN_PATH,
        usecols=["customer_id"],
    )

    transactions_df = pd.read_csv(
        TRANSACTIONS_PATH,
    )

transactions_df["occurred_on"] = pd.to_datetime(
    transactions_df["occurred_on"],
    errors="raise",
)

training_customers = set(train_df["customer_id"])

transactions_df = transactions_df[
    transactions_df["customer_id"].isin(training_customers)
].copy()

transactions_df = transactions_df[
    (transactions_df["occurred_on"] > WINDOW_START)
    & (transactions_df["occurred_on"] <= AS_OF_DATE)
].copy()


# --------------------------------------------------
# IDENTIFY ELIGIBLE CUSTOMERS
# --------------------------------------------------

counts = transactions_df.groupby("customer_id").size()

valid_customers = [
    customer_id
    for customer_id, count in counts.items()
    if 20 <= count <= 120
]

print("Eligible customers:", len(valid_customers))
print("Evaluating Fashion and Energy predictions...\n")


# --------------------------------------------------
# EVALUATE ACTUAL MODEL PREDICTIONS
# --------------------------------------------------

results = []

for index, customer_id in enumerate(sorted(valid_customers), start=1):

    customer_df = (
        transactions_df[
            transactions_df["customer_id"] == customer_id
        ]
        .sort_values("occurred_on")
    )

    records = []

    for _, row in customer_df.iterrows():
        records.append({
            "merchant_id": str(row["merchant_id"]),
            "amount_eur": float(row["amount_eur"]),
            "occurred_on": row["occurred_on"].date().isoformat(),
            "payment_method": str(row["payment_method"]),
        })

    try:
        probabilities = {}

        for swap_id in ["fashion", "energy"]:

            features = build_model_input(
                transactions=records,
                swap_id=swap_id,
            )

            probability = float(
                model.predict_proba(features)[0, 1]
            )

            probabilities[swap_id] = probability

        fashion = probabilities["fashion"]
        energy = probabilities["energy"]

        results.append({
            "customer_id": customer_id,
            "fashion": fashion,
            "energy": energy,
            "gap": abs(fashion - energy),
            "transaction_count": len(records),
            "records": records,
        })

    except Exception as error:
        print(f"Skipping {customer_id}: {error}")

    if index % 250 == 0:
        print(f"Evaluated {index}/{len(valid_customers)} customers")


if not results:
    raise RuntimeError("No eligible customer predictions were generated.")


# --------------------------------------------------
# SELECT A CUSTOMER WITH CONTRASTING PREDICTIONS
# --------------------------------------------------

strong_candidates = [
    result for result in results
    if max(result["fashion"], result["energy"]) >= 0.60
    and min(result["fashion"], result["energy"]) <= 0.30
]

crossing_candidates = [
    result for result in results
    if (
        (result["fashion"] >= threshold and result["energy"] < threshold)
        or
        (result["energy"] >= threshold and result["fashion"] < threshold)
    )
]

if strong_candidates:
    selected = max(
        strong_candidates,
        key=lambda result: result["gap"],
    )
    selection_reason = "Strong contrast: one prediction >= 60%, the other <= 30%."

elif crossing_candidates:
    selected = max(
        crossing_candidates,
        key=lambda result: result["gap"],
    )
    selection_reason = "One prediction above and one below the classification threshold."

else:
    selected = max(
        results,
        key=lambda result: result["gap"],
    )
    selection_reason = "Largest available probability difference."


# --------------------------------------------------
# DISPLAY TOP CANDIDATES
# --------------------------------------------------

print("\nTOP 10 CUSTOMERS BY PREDICTION DIFFERENCE")
print("-" * 65)

top_candidates = sorted(
    results,
    key=lambda result: result["gap"],
    reverse=True,
)[:10]

for result in top_candidates:
    print(
        f'{result["customer_id"]}: '
        f'Fashion {result["fashion"]:.2%} | '
        f'Energy {result["energy"]:.2%} | '
        f'Gap {result["gap"]:.2%}'
    )


# --------------------------------------------------
# CREATE DEMO FIXTURE
# --------------------------------------------------

fixture = {
    "customerId": "DEMO-SYNTHETIC-001",
    "dataSource": "synthetic_training_partition",
    "sourceCustomerId": selected["customer_id"],
    "asOfDate": AS_OF_DATE.date().isoformat(),
    "transactionCount": selected["transaction_count"],
    "transactions": [
        {
            "merchantId": tx["merchant_id"],
            "amount": round(tx["amount_eur"], 2),
            "occurredOn": tx["occurred_on"],
            "method": tx["payment_method"],
        }
        for tx in selected["records"]
    ],
}

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(fixture, file, indent=2, ensure_ascii=False)


# --------------------------------------------------
# REPORT
# --------------------------------------------------

print("\n" + "=" * 65)
print("SELECTED DEMO CUSTOMER")
print("=" * 65)

print("Source customer:", selected["customer_id"])
print("Demo customer:", fixture["customerId"])
print("Transactions:", selected["transaction_count"])
print(f'Fashion probability: {selected["fashion"]:.2%}')
print(f'Energy probability:  {selected["energy"]:.2%}')
print(f'Probability difference: {selected["gap"]:.2%}')
print("Selection reason:", selection_reason)
print("\nFixture saved to:", OUTPUT_PATH)
print("\nDEMO CUSTOMER GENERATED SUCCESSFULLY!")
