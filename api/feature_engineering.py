from datetime import date
from typing import Any

import pandas as pd

from ml.merchant_config import (
    MERCHANTS,
    SWAP_OPTIONS,
    snappies_for,
)


# This matches the fixed reference date used during training.
AS_OF_DATE = pd.Timestamp("2026-10-01")

RECENT_WINDOW_START = AS_OF_DATE - pd.Timedelta(days=30)
HISTORY_WINDOW_START = AS_OF_DATE - pd.DateOffset(months=6)


# Exact feature order used by the trained Version 2 model.
MODEL_FEATURES = [
    "swap_id",
    "tx_count_6m",
    "total_spend_6m",
    "avg_ticket_6m",
    "spend_weighted_esg_6m",
    "high_esg_spend_share",
    "low_esg_spend_share",
    "pay_later_spend_share",
    "recent_spend_share_30d",
    "distinct_merchants_6m",
    "snappies_earned_6m",
    "category_spend_share",
    "category_tx_count",
    "from_merchant_spend",
    "from_merchant_tx_count",
    "to_merchant_tx_count",
    "days_since_from_purchase",
    "has_from_purchase",
    "from_esg",
    "to_esg",
    "esg_delta",
    "price_delta_eur",
    "price_delta_pct",
    "snappies_delta",
]


def build_model_input(
    transactions: list[dict[str, Any]],
    swap_id: str,
) -> pd.DataFrame:
    """
    Convert transaction history into the exact model
    features used during Version 2 training.

    Expected transaction fields:
        merchant_id
        amount_eur
        occurred_on
        payment_method

    Returns a single-row DataFrame containing
    the 24 model input features.
    """

    # --------------------------------------------------
    # VALIDATE SMART SWAP
    # --------------------------------------------------

    if swap_id not in SWAP_OPTIONS:
        raise ValueError(
            f"Unknown Smart Swap: {swap_id}"
        )

    if not transactions:
        raise ValueError(
            "At least one transaction is required."
        )

    # --------------------------------------------------
    # NORMALISE TRANSACTION DATA
    # --------------------------------------------------

    records = []

    for transaction in transactions:

        merchant_id = transaction["merchant_id"]

        if merchant_id not in MERCHANTS:
            raise ValueError(
                f"Unknown merchant: {merchant_id}"
            )

        amount = float(transaction["amount_eur"])

        if not pd.notna(amount) or amount <= 0:
            raise ValueError(
                "Transaction amounts must be positive."
            )

        occurred_on = pd.to_datetime(
            transaction["occurred_on"],
            errors="raise",
        )

        if pd.isna(occurred_on):
            raise ValueError(
                "Invalid transaction date."
            )

        merchant = MERCHANTS[merchant_id]

        records.append({
            "merchant_id": merchant_id,
            "amount_eur": amount,
            "occurred_on": occurred_on,
            "payment_method": transaction["payment_method"],
            "category": merchant["category"],
            "merchant_esg": merchant["esg"],
        })

    df = pd.DataFrame(records)

    # --------------------------------------------------
    # APPLY SIX-MONTH REFERENCE WINDOW
    # --------------------------------------------------

    df = df[
        (df["occurred_on"] > HISTORY_WINDOW_START)
        & (df["occurred_on"] <= AS_OF_DATE)
    ].copy()

    if df.empty:
        raise ValueError(
            "No valid transactions within the six-month "
            "reference window ending 2026-10-01."
        )

    # --------------------------------------------------
    # CUSTOMER-LEVEL FEATURES
    # --------------------------------------------------

    total_spend = df["amount_eur"].sum()
    transaction_count = len(df)

    if total_spend <= 0:
        raise ValueError(
            "Customer spending must be positive."
        )

    weighted_esg = (
        df["amount_eur"] * df["merchant_esg"]
    ).sum() / total_spend

    high_esg_spend = df.loc[
        df["merchant_esg"] >= 70,
        "amount_eur",
    ].sum()

    low_esg_spend = df.loc[
        df["merchant_esg"] < 40,
        "amount_eur",
    ].sum()

    pay_later_spend = df.loc[
        df["payment_method"] == "Snappi Pay Later",
        "amount_eur",
    ].sum()

    recent_spend = df.loc[
        df["occurred_on"] >= RECENT_WINDOW_START,
        "amount_eur",
    ].sum()

    earned_snappies = sum(
        snappies_for(amount, esg)
        for amount, esg in zip(
            df["amount_eur"],
            df["merchant_esg"],
        )
    )

    customer_features = {
        "tx_count_6m": transaction_count,
        "total_spend_6m": total_spend,
        "avg_ticket_6m": total_spend / transaction_count,
        "spend_weighted_esg_6m": weighted_esg,
        "high_esg_spend_share": high_esg_spend / total_spend,
        "low_esg_spend_share": low_esg_spend / total_spend,
        "pay_later_spend_share": pay_later_spend / total_spend,
        "recent_spend_share_30d": recent_spend / total_spend,
        "distinct_merchants_6m": df["merchant_id"].nunique(),
        "snappies_earned_6m": earned_snappies,
    }

    # --------------------------------------------------
    # SMART SWAP-SPECIFIC FEATURES
    # --------------------------------------------------

    swap = SWAP_OPTIONS[swap_id]

    from_id = swap["from_id"]
    to_id = swap["to_id"]

    from_merchant = MERCHANTS[from_id]
    to_merchant = MERCHANTS[to_id]

    relevant_category = from_merchant["category"]

    category_df = df[
        df["category"] == relevant_category
    ]

    category_spend = category_df["amount_eur"].sum()

    from_df = df[
        df["merchant_id"] == from_id
    ]

    to_df = df[
        df["merchant_id"] == to_id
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

    esg_delta = (
        to_merchant["esg"] - from_merchant["esg"]
    )

    price_delta = (
        swap["to_price"] - swap["from_price"]
    )

    price_delta_pct = (
        price_delta / swap["from_price"]
    )

    from_snappies = snappies_for(
        swap["from_price"],
        from_merchant["esg"],
    )

    to_snappies = snappies_for(
        swap["to_price"],
        to_merchant["esg"],
    )

    swap_features = {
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
    # BUILD MODEL INPUT
    # --------------------------------------------------

    result = {
        "swap_id": swap_id,
        **customer_features,
        **swap_features,
    }

    feature_df = pd.DataFrame(
        [result],
        columns=MODEL_FEATURES,
    )

    if feature_df.isnull().any().any():
        raise ValueError(
            "Feature engineering generated missing values."
        )

    return feature_df