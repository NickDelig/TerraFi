
"""
Terrafi Feature Engineering

Transforms individual synthetic transactions into
customer-swap records for supervised ML.

Customer metadata and hidden personas are NOT used.
No acceptance labels are created here.
"""

from pathlib import Path

import pandas as pd

from ml.merchant_config import (
    MERCHANTS,
    SWAP_OPTIONS,
    snappies_for,
)


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path(__file__).parent / "data"

AS_OF_DATE = pd.Timestamp("2026-10-01")
RECENT_WINDOW_START = AS_OF_DATE - pd.Timedelta(days=30)


# --------------------------------------------------
# 2. LOAD TRANSACTIONS
# --------------------------------------------------

def load_transactions():

    path = DATA_DIR / "synthetic_transactions.csv"

    df = pd.read_csv(path)

    df["occurred_on"] = pd.to_datetime(
        df["occurred_on"],
        errors="raise",
    )

    return df


# --------------------------------------------------
# 3. CUSTOMER-LEVEL FEATURES
# --------------------------------------------------

def calculate_customer_features(customer_df):

    total_spend = customer_df["amount_eur"].sum()
    transaction_count = len(customer_df)

    # Avoid division by zero.
    if total_spend <= 0 or transaction_count == 0:
        raise ValueError("Customer has no valid transactions.")

    weighted_esg = (
        customer_df["amount_eur"] * customer_df["merchant_esg"]
    ).sum() / total_spend

    high_esg_spend = customer_df.loc[
        customer_df["merchant_esg"] >= 70,
        "amount_eur",
    ].sum()

    low_esg_spend = customer_df.loc[
        customer_df["merchant_esg"] < 40,
        "amount_eur",
    ].sum()

    pay_later_spend = customer_df.loc[
        customer_df["payment_method"] == "Snappi Pay Later",
        "amount_eur",
    ].sum()

    recent_spend = customer_df.loc[
        customer_df["occurred_on"] >= RECENT_WINDOW_START,
        "amount_eur",
    ].sum()

    earned_snappies = sum(
        snappies_for(amount, esg)
        for amount, esg in zip(
            customer_df["amount_eur"],
            customer_df["merchant_esg"],
        )
    )

    return {
        "tx_count_6m": transaction_count,
        "total_spend_6m": total_spend,
        "avg_ticket_6m": total_spend / transaction_count,
        "spend_weighted_esg_6m": weighted_esg,
        "high_esg_spend_share": high_esg_spend / total_spend,
        "low_esg_spend_share": low_esg_spend / total_spend,
        "pay_later_spend_share": pay_later_spend / total_spend,
        "recent_spend_share_30d": recent_spend / total_spend,
        "distinct_merchants_6m": customer_df["merchant_id"].nunique(),
        "snappies_earned_6m": earned_snappies,
    }


# --------------------------------------------------
# 4. CUSTOMER-SWAP FEATURES
# --------------------------------------------------

def calculate_swap_features(customer_df, swap_id):

    swap = SWAP_OPTIONS[swap_id]

    from_id = swap["from_id"]
    to_id = swap["to_id"]

    from_merchant = MERCHANTS[from_id]
    to_merchant = MERCHANTS[to_id]

    relevant_category = from_merchant["category"]

    total_spend = customer_df["amount_eur"].sum()

    # Transactions in the relevant category.
    category_df = customer_df[
        customer_df["category"] == relevant_category
    ]

    category_spend = category_df["amount_eur"].sum()

    # Original merchant purchases.
    from_df = customer_df[
        customer_df["merchant_id"] == from_id
    ]

    # Alternative merchant purchases.
    to_df = customer_df[
        customer_df["merchant_id"] == to_id
    ]

    if from_df.empty:
        days_since_from_purchase = -1
        has_from_purchase = 0

    else:
        last_purchase = from_df["occurred_on"].max()

        days_since_from_purchase = (
            AS_OF_DATE - last_purchase
        ).days

        has_from_purchase = 1

    # Merchant ESG differences.
    esg_delta = (
        to_merchant["esg"] - from_merchant["esg"]
    )

    # Price differences.
    price_delta = (
        swap["to_price"] - swap["from_price"]
    )

    price_delta_pct = (
        price_delta / swap["from_price"]
    )

    # Reward differences using Terrafi's existing rules.
    from_snappies = snappies_for(
        swap["from_price"],
        from_merchant["esg"],
    )

    to_snappies = snappies_for(
        swap["to_price"],
        to_merchant["esg"],
    )

    return {
        "category_spend_share": category_spend / total_spend,
        "category_tx_count": len(category_df),

        "from_merchant_spend": from_df["amount_eur"].sum(),
        "from_merchant_tx_count": len(from_df),

        "to_merchant_tx_count": len(to_df),

        "days_since_from_purchase": days_since_from_purchase,
        "has_from_purchase": has_from_purchase,

        "from_esg": from_merchant["esg"],
        "to_esg": to_merchant["esg"],
        "esg_delta": esg_delta,

        "price_delta_eur": price_delta,
        "price_delta_pct": price_delta_pct,

        "snappies_delta": to_snappies - from_snappies,
    }


# --------------------------------------------------
# 5. BUILD COMPLETE FEATURE DATASET
# --------------------------------------------------

def build_features():

    transactions = load_transactions()

    records = []

    for customer_id, customer_df in transactions.groupby(
        "customer_id"
    ):

        customer_features = calculate_customer_features(
            customer_df
        )

        for swap_id in SWAP_OPTIONS:

            swap_features = calculate_swap_features(
                customer_df,
                swap_id,
            )

            record = {
                "customer_id": customer_id,
                "swap_id": swap_id,
                "as_of_date": AS_OF_DATE.strftime("%Y-%m-%d"),

                **customer_features,
                **swap_features,
            }

            records.append(record)

    features_df = pd.DataFrame(records)

    # Save the customer-swap feature dataset.
    output_path = DATA_DIR / "synthetic_swap_features.csv"

    features_df.to_csv(
        output_path,
        index=False,
    )

    print("\nFEATURE ENGINEERING COMPLETED")
    print("=" * 55)

    print("Customers:", features_df["customer_id"].nunique())
    print("Records:", len(features_df))

    print("\nRecords by swap:")
    print(features_df["swap_id"].value_counts())

    print("\nFeature columns:")
    print(features_df.columns.tolist())

    print("\nMissing values:")
    print(features_df.isnull().sum().sum())

    print("\nDataset saved to:")
    print(output_path)


if __name__ == "__main__":
    build_features()
