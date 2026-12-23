from pathlib import Path

import numpy as np
import pandas as pd


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path(__file__).parent / "data"
V2_DIR = DATA_DIR / "v2"

V2_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 20261223
TARGET_ACCEPTANCE_RATE = 0.30

rng = np.random.default_rng(RANDOM_STATE)


# --------------------------------------------------
# LOAD EXISTING FEATURES
# --------------------------------------------------

features_path = DATA_DIR / "synthetic_swap_features.csv"

if not features_path.exists():
    raise FileNotFoundError(
        f"Feature dataset not found: {features_path}"
    )

df = pd.read_csv(features_path)

print("=" * 65)
print("TERRAFI VERSION 2 - SYNTHETIC ACCEPTANCE GENERATION")
print("=" * 65)

print("\nInput records:", len(df))
print("Unique customers:", df["customer_id"].nunique())


# --------------------------------------------------
# DATA VALIDATION
# --------------------------------------------------

required_columns = [
    "customer_id",
    "swap_id",
    "high_esg_spend_share",
    "spend_weighted_esg_6m",
    "low_esg_spend_share",
    "category_spend_share",
    "recent_spend_share_30d",
    "category_tx_count",
    "to_merchant_tx_count",
    "has_from_purchase",
    "snappies_delta",
    "price_delta_pct",
]

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required features: {missing_columns}"
    )

if len(df) != 10_000:
    raise ValueError("Expected 10,000 recommendation records.")

if df["customer_id"].nunique() != 5_000:
    raise ValueError("Expected 5,000 unique customers.")

if df.duplicated(
    subset=["customer_id", "swap_id"]
).any():
    raise ValueError("Duplicate customer-swap combinations found.")

# Hidden metadata must never be used to generate these labels.
forbidden_columns = [
    "persona",
    "green_affinity",
    "price_sensitivity",
    "customer_effect",
]

for column in forbidden_columns:
    if column in df.columns:
        raise ValueError(
            f"Hidden metadata must not be used: {column}"
        )

print("\nInput validation: PASSED")
print("Hidden customer metadata: NOT USED")


# --------------------------------------------------
# FEATURE STANDARDIZATION
# --------------------------------------------------

def zscore(series):
    """
    Standardize a feature for the synthetic
    acceptance-generation mechanism.
    """

    values = pd.to_numeric(
        series,
        errors="raise",
    ).astype(float)

    mean = values.mean()
    std = values.std(ddof=0)

    if std < 1e-12:
        return pd.Series(
            np.zeros(len(values)),
            index=values.index,
        )

    standardized = (values - mean) / std

    return standardized.clip(-2.5, 2.5)


# --------------------------------------------------
# OBSERVABLE CUSTOMER BEHAVIOUR
# --------------------------------------------------

high_esg = zscore(
    df["high_esg_spend_share"]
)

weighted_esg = zscore(
    df["spend_weighted_esg_6m"]
)

low_esg = zscore(
    df["low_esg_spend_share"]
)

category_spend = zscore(
    df["category_spend_share"]
)

recent_spend = zscore(
    df["recent_spend_share_30d"]
)

category_frequency = zscore(
    np.log1p(df["category_tx_count"])
)

alternative_familiarity = zscore(
    np.log1p(df["to_merchant_tx_count"])
)

source_relevance = zscore(
    df["has_from_purchase"]
)

snappies = zscore(
    df["snappies_delta"]
)

relative_price_increase = zscore(
    df["price_delta_pct"]
)


# --------------------------------------------------
# ACCEPTANCE PROPENSITY SCORE
# --------------------------------------------------

# Positive coefficients increase simulated
# acceptance propensity.
#
# Negative coefficients decrease simulated
# acceptance propensity.
#
# All inputs are observable model features.

acceptance_score = (
    1.35 * high_esg
    + 0.55 * weighted_esg
    - 0.45 * low_esg
    + 0.50 * category_spend
    + 0.30 * recent_spend
    + 0.25 * category_frequency
    + 0.25 * alternative_familiarity
    + 0.15 * source_relevance
    + 0.35 * snappies
    - 0.55 * relative_price_increase
)


# --------------------------------------------------
# CALIBRATE ACCEPTANCE PROBABILITY
# --------------------------------------------------

def sigmoid(values):
    values = np.clip(values, -30, 30)

    return 1 / (1 + np.exp(-values))


def find_intercept(scores, target_rate):
    """
    Find an intercept so that the mean simulated
    acceptance probability is approximately
    the requested population acceptance rate.
    """

    low = -20.0
    high = 20.0

    for _ in range(100):
        midpoint = (low + high) / 2

        probabilities = sigmoid(
            midpoint + scores
        )

        if probabilities.mean() < target_rate:
            low = midpoint
        else:
            high = midpoint

    return (low + high) / 2


intercept = find_intercept(
    acceptance_score.to_numpy(),
    TARGET_ACCEPTANCE_RATE,
)

probabilities = sigmoid(
    intercept + acceptance_score.to_numpy()
)


# --------------------------------------------------
# GENERATE STOCHASTIC ACCEPTANCE LABELS
# --------------------------------------------------

accepted = rng.binomial(
    n=1,
    p=probabilities,
)

df["accepted_swap"] = accepted


# --------------------------------------------------
# CREATE SEPARATE SIMULATION METADATA
# --------------------------------------------------

metadata = pd.DataFrame({
    "customer_id": df["customer_id"],
    "swap_id": df["swap_id"],
    "acceptance_probability": probabilities,
})

# The simulation score and probability are stored
# separately and must not enter model training.

simulation_metadata = pd.DataFrame({
    "customer_id": df["customer_id"],
    "swap_id": df["swap_id"],
    "acceptance_probability": probabilities,
    "simulation_score": acceptance_score,
})


# --------------------------------------------------
# SAVE VERSION 2 FILES
# --------------------------------------------------

# Preserve an independent copy of the input features.
features_path_v2 = (
    V2_DIR / "synthetic_swap_features_v2.csv"
)

features_original = pd.read_csv(features_path)

features_original.to_csv(
    features_path_v2,
    index=False,
)

# Training dataset: observable features plus target.
dataset_path = (
    V2_DIR / "synthetic_swap_dataset_v2.csv"
)

df.to_csv(
    dataset_path,
    index=False,
)

# Simulation metadata: separate from model inputs.
metadata_path = (
    V2_DIR / "synthetic_acceptance_metadata_v2.csv"
)

simulation_metadata.to_csv(
    metadata_path,
    index=False,
)


# --------------------------------------------------
# REPORT RESULTS
# --------------------------------------------------

print("\nACCEPTANCE DISTRIBUTION")
print("-" * 45)

print(
    df["accepted_swap"]
    .value_counts()
    .sort_index()
    .rename(index={
        0: "Rejected",
        1: "Accepted",
    })
)

actual_rate = df["accepted_swap"].mean()

print(
    f"\nActual acceptance rate: {actual_rate * 100:.2f}%"
)

print(
    f"Mean acceptance probability: "
    f"{probabilities.mean() * 100:.2f}%"
)

print("\nACCEPTANCE BY SMART SWAP")
print("-" * 45)

print(
    df.groupby("swap_id")["accepted_swap"]
    .mean()
    .mul(100)
    .round(2)
)

print("\nACCEPTANCE PROBABILITY DISTRIBUTION")
print("-" * 45)

print(
    pd.Series(probabilities)
    .describe()
    .round(4)
)

print("\nGENERATED FILES")
print("-" * 45)

print(features_path_v2)
print(dataset_path)
print(metadata_path)

print("\nVERSION 2 LABEL GENERATION COMPLETED!")