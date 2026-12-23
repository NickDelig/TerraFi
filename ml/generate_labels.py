
"""
Terrafi Synthetic Acceptance Label Generator.

Generates binary acceptance labels for each customer-swap pair.

Hidden customer characteristics influence the simulated
decision but are NEVER included as model input features.

All labels are synthetic, not historical customer decisions.
"""

from pathlib import Path

import numpy as np
import pandas as pd


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path(__file__).parent / "data"

RANDOM_SEED = 101

TARGET_ACCEPTANCE_RATE = 0.29
LABEL_NOISE_RATE = 0.03


# --------------------------------------------------
# 2. LOGISTIC FUNCTION
# --------------------------------------------------

def sigmoid(x):
    """Convert a numerical score into a probability."""
    return 1.0 / (1.0 + np.exp(-x))


# --------------------------------------------------
# 3. CALIBRATE ACCEPTANCE RATE
# --------------------------------------------------

def find_intercept(scores, target_rate):
    """
    Find an intercept that gives the desired average
    acceptance probability across the synthetic dataset.
    """

    low = -10.0
    high = 10.0

    for _ in range(100):

        middle = (low + high) / 2

        current_rate = sigmoid(scores + middle).mean()

        if current_rate < target_rate:
            low = middle
        else:
            high = middle

    return (low + high) / 2


# --------------------------------------------------
# 4. GENERATE LABELS
# --------------------------------------------------

def generate_labels():

    rng = np.random.default_rng(RANDOM_SEED)

    # Load observable customer-swap features.
    features = pd.read_csv(
        DATA_DIR / "synthetic_swap_features.csv"
    )

    # Load hidden synthetic customer characteristics.
    metadata = pd.read_csv(
        DATA_DIR / "synthetic_customer_metadata.csv"
    )

    # Join hidden characteristics temporarily
    # to simulate the customer decision process.
    df = features.merge(
        metadata,
        on="customer_id",
        how="left",
        validate="many_to_one",
    )

    # --------------------------------------------------
    # Behavioural variables
    # --------------------------------------------------

    green_affinity = df["green_affinity"].to_numpy()

    price_sensitivity = df["price_sensitivity"].to_numpy()

    customer_effect = df["customer_effect"].to_numpy()

    high_esg_share = df["high_esg_spend_share"].to_numpy()

    category_share = df["category_spend_share"].to_numpy()

    # Normalize purchase relevance.
    from_relevance = (
        np.log1p(df["from_merchant_tx_count"].to_numpy())
        / np.log1p(10)
    ).clip(0, 1)

    alternative_experience = (
        np.log1p(df["to_merchant_tx_count"].to_numpy())
        / np.log1p(5)
    ).clip(0, 1)

    # The price difference is relative to the Fashion swap's 20% premium.
    price_burden = (
        df["price_delta_pct"].to_numpy() / 0.20
    )

    snappies_delta = df["snappies_delta"].to_numpy()

    # --------------------------------------------------
    # Behavioural acceptance score
    # --------------------------------------------------

    scores = (
        1.7 * (green_affinity - 0.5)
        + 1.1 * (high_esg_share - 0.5)
        + 0.45 * category_share
        + 0.55 * from_relevance
        + 0.25 * alternative_experience
        - 0.75 * price_burden
        - 0.70 * price_sensitivity * price_burden
        + 0.10 * (snappies_delta - 5)
        + customer_effect
        + rng.normal(0, 0.55, len(df))
    )

    # --------------------------------------------------
    # Calculate acceptance probabilities
    # --------------------------------------------------

    intercept = find_intercept(
        scores,
        TARGET_ACCEPTANCE_RATE,
    )

    probabilities = sigmoid(scores + intercept)

    # --------------------------------------------------
    # Randomly generate binary decisions
    # --------------------------------------------------

    labels = rng.binomial(
        n=1,
        p=probabilities,
    )

    # Introduce 3% random label noise.
    flip_mask = rng.random(len(df)) < LABEL_NOISE_RATE

    labels[flip_mask] = 1 - labels[flip_mask]

    # --------------------------------------------------
    # Save training dataset
    # --------------------------------------------------

    # Only observable features and target are saved here.
    training_data = features.copy()

    training_data["accepted_swap"] = labels

    training_path = DATA_DIR / "synthetic_swap_dataset.csv"

    training_data.to_csv(
        training_path,
        index=False,
    )

    # --------------------------------------------------
    # Save hidden label-generation metadata separately
    # --------------------------------------------------

    label_metadata = pd.DataFrame({
        "customer_id": df["customer_id"],
        "swap_id": df["swap_id"],
        "persona": df["persona"],
        "green_affinity": green_affinity,
        "price_sensitivity": price_sensitivity,
        "acceptance_probability": probabilities,
        "customer_effect": customer_effect,
        "label_flipped": flip_mask,
    })

    metadata_path = DATA_DIR / "synthetic_acceptance_metadata.csv"

    label_metadata.to_csv(
        metadata_path,
        index=False,
    )

    # --------------------------------------------------
    # Display results
    # --------------------------------------------------

    print("\nSYNTHETIC ACCEPTANCE GENERATION")
    print("=" * 55)

    print("Total records:", len(training_data))

    print("\nAcceptance distribution:")

    print(
        training_data["accepted_swap"]
        .value_counts()
        .sort_index()
    )

    print("\nOverall acceptance rate:")

    print(
        f"{training_data['accepted_swap'].mean() * 100:.2f}%"
    )

    print("\nAcceptance rate by Smart Swap:")

    print(
        training_data.groupby("swap_id")[
            "accepted_swap"
        ].mean().mul(100).round(2)
    )

    print("\nAverage acceptance probabilities by persona:")

    print(
        label_metadata.groupby("persona")[
            "acceptance_probability"
        ].mean().mul(100).round(2)
    )

    print("\nRandom labels flipped:", int(flip_mask.sum()))

    print("\nGenerated files:")
    print(training_path)
    print(metadata_path)

    print("\nLabel generation completed successfully!")


if __name__ == "__main__":
    generate_labels()
