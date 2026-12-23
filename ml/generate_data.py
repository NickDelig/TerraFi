
"""
Terrafi Synthetic Transaction Generator

Generates synthetic customer profiles and transaction histories.

All generated customers and transactions are artificial.
A fixed random seed makes the dataset reproducible.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from ml.merchant_config import MERCHANTS


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

N_CUSTOMERS = 5_000
RANDOM_SEED = 42

START_DATE = pd.Timestamp("2026-04-02")
END_DATE = pd.Timestamp("2026-10-01")

MIN_TRANSACTIONS = 20
MAX_TRANSACTIONS = 120

OUTPUT_DIR = Path(__file__).parent / "data"


# --------------------------------------------------
# 2. CUSTOMER PERSONAS
# --------------------------------------------------

# The weights represent illustrative merchant preferences.
# They are not real customer statistics.

PERSONAS = {
    "eco_minded": {
        "probability": 0.25,
        "green_mean": 0.82,
        "green_std": 0.10,
        "price_mean": 0.35,
        "price_std": 0.12,
        "pay_later_probability": 0.10,
        "merchant_weights": {
            "public": 0.08,
            "ab": 0.15,
            "ecowear": 0.24,
            "greenbean": 0.12,
            "greenpower": 0.15,
            "shell": 0.04,
            "generic": 0.07,
            "fastfashion": 0.15,
        },
    },

    "price_sensitive": {
        "probability": 0.25,
        "green_mean": 0.35,
        "green_std": 0.15,
        "price_mean": 0.85,
        "price_std": 0.08,
        "pay_later_probability": 0.30,
        "merchant_weights": {
            "public": 0.10,
            "ab": 0.22,
            "ecowear": 0.04,
            "greenbean": 0.10,
            "greenpower": 0.04,
            "shell": 0.22,
            "generic": 0.11,
            "fastfashion": 0.17,
        },
    },

    "convenience_driven": {
        "probability": 0.25,
        "green_mean": 0.48,
        "green_std": 0.15,
        "price_mean": 0.45,
        "price_std": 0.15,
        "pay_later_probability": 0.20,
        "merchant_weights": {
            "public": 0.10,
            "ab": 0.18,
            "ecowear": 0.10,
            "greenbean": 0.15,
            "greenpower": 0.08,
            "shell": 0.12,
            "generic": 0.12,
            "fastfashion": 0.15,
        },
    },

    "balanced": {
        "probability": 0.25,
        "green_mean": 0.58,
        "green_std": 0.14,
        "price_mean": 0.55,
        "price_std": 0.15,
        "pay_later_probability": 0.15,
        "merchant_weights": {
            "public": 0.10,
            "ab": 0.16,
            "ecowear": 0.12,
            "greenbean": 0.12,
            "greenpower": 0.09,
            "shell": 0.13,
            "generic": 0.12,
            "fastfashion": 0.16,
        },
    },
}


# Typical purchase amounts by merchant category.
# These are artificial simulation assumptions.

CATEGORY_MEDIANS = {
    "Retail": 40,
    "Supermarket": 55,
    "Fashion": 75,
    "Coffee": 12,
    "Energy": 80,
}


# --------------------------------------------------
# 3. HELPER FUNCTIONS
# --------------------------------------------------

def clipped_normal(rng, mean, std):
    """Generate a value between zero and one."""
    return float(np.clip(rng.normal(mean, std), 0, 1))


def choose_merchant(rng, weights, green_affinity):
    """
    Choose a merchant based on persona preferences
    and the customer's synthetic environmental preference.
    """

    merchant_ids = list(MERCHANTS.keys())

    adjusted_weights = []

    for merchant_id in merchant_ids:
        base_weight = weights[merchant_id]
        esg = MERCHANTS[merchant_id]["esg"]

        green_adjustment = np.exp(
            1.2 * (green_affinity - 0.5) * (esg - 55) / 45
        )

        adjusted_weights.append(
            base_weight * green_adjustment
        )

    probabilities = np.array(adjusted_weights, dtype=float)
    probabilities /= probabilities.sum()

    return str(
        rng.choice(merchant_ids, p=probabilities)
    )


def generate_transaction_amount(rng, category):
    """Generate a positive, artificial purchase amount."""

    median = CATEGORY_MEDIANS[category]

    amount = rng.lognormal(
        mean=np.log(median),
        sigma=0.45,
    )

    amount = np.clip(amount, 2, 500)

    return round(float(amount), 2)


# --------------------------------------------------
# 4. GENERATE CUSTOMERS AND TRANSACTIONS
# --------------------------------------------------

def generate_data():
    rng = np.random.default_rng(RANDOM_SEED)

    persona_names = list(PERSONAS.keys())

    persona_probabilities = [
        PERSONAS[p]["probability"]
        for p in persona_names
    ]

    transactions = []
    customer_metadata = []

    total_days = (END_DATE - START_DATE).days + 1

    for customer_number in range(1, N_CUSTOMERS + 1):

        customer_id = f"C{customer_number:05d}"

        # Assign a synthetic customer persona.
        persona_name = str(
            rng.choice(
                persona_names,
                p=persona_probabilities,
            )
        )

        persona = PERSONAS[persona_name]

        green_affinity = clipped_normal(
            rng,
            persona["green_mean"],
            persona["green_std"],
        )

        price_sensitivity = clipped_normal(
            rng,
            persona["price_mean"],
            persona["price_std"],
        )

        customer_effect = float(rng.normal(0, 0.5))

        # Store hidden characteristics separately.
        customer_metadata.append({
            "customer_id": customer_id,
            "persona": persona_name,
            "green_affinity": round(green_affinity, 4),
            "price_sensitivity": round(price_sensitivity, 4),
            "customer_effect": round(customer_effect, 4),
        })

        # Generate the customer's purchase count.
        transaction_count = int(
            rng.integers(
                MIN_TRANSACTIONS,
                MAX_TRANSACTIONS + 1,
            )
        )

        for transaction_number in range(1, transaction_count + 1):

            merchant_id = choose_merchant(
                rng,
                persona["merchant_weights"],
                green_affinity,
            )

            merchant = MERCHANTS[merchant_id]

            amount = generate_transaction_amount(
                rng,
                merchant["category"],
            )

            days_after_start = int(
                rng.integers(0, total_days)
            )

            purchase_date = (
                START_DATE
                + pd.Timedelta(days=days_after_start)
            )

            payment_method = (
                "Snappi Pay Later"
                if rng.random() < persona["pay_later_probability"]
                else "Snappi Mastercard"
            )

            transactions.append({
                "transaction_id": (
                    f"{customer_id}_T{transaction_number:03d}"
                ),
                "customer_id": customer_id,
                "occurred_on": purchase_date.strftime("%Y-%m-%d"),
                "merchant_id": merchant_id,
                "merchant_name": merchant["name"],
                "category": merchant["category"],
                "amount_eur": amount,
                "merchant_esg": merchant["esg"],
                "payment_method": payment_method,
            })

    transactions_df = pd.DataFrame(transactions)

    metadata_df = pd.DataFrame(customer_metadata)

    # --------------------------------------------------
    # 5. SAVE DATASETS
    # --------------------------------------------------

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    transactions_path = OUTPUT_DIR / "synthetic_transactions.csv"
    metadata_path = OUTPUT_DIR / "synthetic_customer_metadata.csv"

    transactions_df.to_csv(
        transactions_path,
        index=False,
    )

    metadata_df.to_csv(
        metadata_path,
        index=False,
    )

    # --------------------------------------------------
    # 6. DISPLAY SUMMARY
    # --------------------------------------------------

    print("\n" + "=" * 50)
    print("TERRAFI SYNTHETIC DATA GENERATION")
    print("=" * 50)

    print(f"\nCustomers generated: {len(metadata_df):,}")
    print(f"Transactions generated: {len(transactions_df):,}")

    print("\nCustomer persona distribution:")
    print(metadata_df["persona"].value_counts())

    print("\nMerchant transaction distribution:")
    print(transactions_df["merchant_name"].value_counts())

    print("\nTransaction amount statistics:")
    print(transactions_df["amount_eur"].describe().round(2))

    print("\nDataset files saved:")
    print(transactions_path)
    print(metadata_path)

    print("\nGeneration completed successfully!")


if __name__ == "__main__":
    generate_data()
