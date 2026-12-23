from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    average_precision_score,
)


DATA_DIR = Path(__file__).parent / "data"
MODEL_DIR = Path(__file__).parent / "models"

# Load the selected model and validation dataset.
model = joblib.load(
    MODEL_DIR / "best_random_forest.joblib"
)

validation_df = pd.read_csv(
    DATA_DIR / "validation.csv"
)

EXCLUDED_COLUMNS = [
    "customer_id",
    "as_of_date",
    "accepted_swap",
]

X_validation = validation_df.drop(
    columns=EXCLUDED_COLUMNS
)

y_validation = validation_df["accepted_swap"]

# Obtain predicted probabilities.
probabilities = model.predict_proba(
    X_validation
)[:, 1]

print("=" * 65)
print("TERRAFI VALIDATION ANALYSIS")
print("=" * 65)

# --------------------------------------------------
# 1. CONFUSION MATRIX AT DEFAULT THRESHOLD
# --------------------------------------------------

default_predictions = (
    probabilities >= 0.50
).astype(int)

matrix = confusion_matrix(
    y_validation,
    default_predictions,
    labels=[0, 1],
)

tn, fp, fn, tp = matrix.ravel()

print("\nCONFUSION MATRIX - THRESHOLD 0.50")
print("-" * 45)

print(f"True Negatives:  {tn}")
print(f"False Positives: {fp}")
print(f"False Negatives: {fn}")
print(f"True Positives:  {tp}")

# --------------------------------------------------
# 2. PRECISION-RECALL METRICS
# --------------------------------------------------

print("\nPRECISION-RECALL ANALYSIS")
print("-" * 45)

print(
    "Average Precision (PR-AUC):",
    round(
        average_precision_score(
            y_validation,
            probabilities,
        ),
        4,
    ),
)

# --------------------------------------------------
# 3. THRESHOLD COMPARISON
# --------------------------------------------------

results = []

for threshold in np.arange(0.10, 0.91, 0.05):

    predictions = (
        probabilities >= threshold
    ).astype(int)

    results.append({
        "threshold": round(threshold, 2),
        "accuracy": accuracy_score(
            y_validation,
            predictions,
        ),
        "precision": precision_score(
            y_validation,
            predictions,
            zero_division=0,
        ),
        "recall": recall_score(
            y_validation,
            predictions,
            zero_division=0,
        ),
        "f1": f1_score(
            y_validation,
            predictions,
            zero_division=0,
        ),
    })

results_df = pd.DataFrame(results)

print("\nTHRESHOLD COMPARISON")
print("-" * 65)

print(
    results_df.round(4).to_string(index=False)
)

best_threshold_row = results_df.loc[
    results_df["f1"].idxmax()
]

print("\nBEST VALIDATION THRESHOLD")
print("-" * 45)

print(
    "Threshold:",
    best_threshold_row["threshold"],
)

print(
    "F1-score:",
    round(best_threshold_row["f1"], 4),
)

# --------------------------------------------------
# 4. PERFORMANCE BY SMART SWAP
# --------------------------------------------------

print("\nPERFORMANCE BY SMART SWAP")
print("-" * 65)

for swap in ["fashion", "energy"]:

    mask = validation_df["swap_id"] == swap

    actual = y_validation[mask]
    predicted = default_predictions[mask]

    print(f"\n{swap.upper()}")

    print(
        "Acceptance rate:",
        round(actual.mean() * 100, 2),
        "%",
    )

    print(
        "Precision:",
        round(
            precision_score(
                actual,
                predicted,
                zero_division=0,
            ),
            4,
        ),
    )

    print(
        "Recall:",
        round(
            recall_score(
                actual,
                predicted,
                zero_division=0,
            ),
            4,
        ),
    )

    print(
        "F1:",
        round(
            f1_score(
                actual,
                predicted,
                zero_division=0,
            ),
            4,
        ),
    )

print("\nVALIDATION ANALYSIS COMPLETED!")