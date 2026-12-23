from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
)


DATA_DIR = Path(__file__).parent / "data"
MODEL_DIR = Path(__file__).parent / "models"

THRESHOLD = 0.40

# --------------------------------------------------
# LOAD MODEL AND TEST DATA
# --------------------------------------------------

model = joblib.load(
    MODEL_DIR / "best_random_forest.joblib"
)

test_df = pd.read_csv(
    DATA_DIR / "test.csv"
)

EXCLUDED_COLUMNS = [
    "customer_id",
    "as_of_date",
    "accepted_swap",
]

X_test = test_df.drop(
    columns=EXCLUDED_COLUMNS
)

y_test = test_df["accepted_swap"]

assert len(test_df) == 1500
assert set(y_test.unique()) == {0, 1}

# --------------------------------------------------
# GENERATE PREDICTIONS
# --------------------------------------------------

probabilities = model.predict_proba(
    X_test
)[:, 1]

predictions = (
    probabilities >= THRESHOLD
).astype(int)

# --------------------------------------------------
# MODEL EVALUATION
# --------------------------------------------------

accuracy = accuracy_score(y_test, predictions)

precision = precision_score(
    y_test,
    predictions,
    zero_division=0,
)

recall = recall_score(
    y_test,
    predictions,
    zero_division=0,
)

f1 = f1_score(
    y_test,
    predictions,
    zero_division=0,
)

roc_auc = roc_auc_score(
    y_test,
    probabilities,
)

pr_auc = average_precision_score(
    y_test,
    probabilities,
)

# Dummy baseline: always predicts rejection.
dummy_predictions = [0] * len(y_test)

dummy_accuracy = accuracy_score(
    y_test,
    dummy_predictions,
)

# --------------------------------------------------
# RESULTS
# --------------------------------------------------

print("=" * 65)
print("TERRAFI FINAL TEST EVALUATION")
print("=" * 65)

print("\nTEST DATASET")
print("-" * 45)

print("Records:", len(test_df))
print("Customers:", test_df["customer_id"].nunique())

print(
    "Actual acceptance rate:",
    round(y_test.mean() * 100, 2),
    "%",
)

print("\nMODEL CONFIGURATION")
print("-" * 45)

print("Model: Random Forest with balanced classes")
print("Acceptance threshold:", THRESHOLD)

print("\nFINAL PERFORMANCE")
print("-" * 45)

print(f"Accuracy:  {accuracy:.4f}")
print(f"Precision: {precision:.4f}")
print(f"Recall:    {recall:.4f}")
print(f"F1-score:  {f1:.4f}")
print(f"ROC-AUC:   {roc_auc:.4f}")
print(f"PR-AUC:    {pr_auc:.4f}")

print("\nDUMMY BASELINE")
print("-" * 45)

print(f"Dummy accuracy: {dummy_accuracy:.4f}")
print(
    f"Model accuracy: {accuracy:.4f}"
)

print("\nCONFUSION MATRIX")
print("-" * 45)

tn, fp, fn, tp = confusion_matrix(
    y_test,
    predictions,
    labels=[0, 1],
).ravel()

print("True Negatives:", tn)
print("False Positives:", fp)
print("False Negatives:", fn)
print("True Positives:", tp)

# --------------------------------------------------
# PERFORMANCE BY SMART SWAP
# --------------------------------------------------

print("\nPERFORMANCE BY SMART SWAP")
print("-" * 65)

for swap in ["fashion", "energy"]:

    mask = test_df["swap_id"] == swap

    actual = y_test[mask]
    predicted = predictions[mask]

    print(f"\n{swap.upper()}")

    print(
        "Acceptance rate:",
        f"{actual.mean() * 100:.2f}%",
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
        "F1-score:",
        round(
            f1_score(
                actual,
                predicted,
                zero_division=0,
            ),
            4,
        ),
    )

# --------------------------------------------------
# SAVE TEST PREDICTIONS
# --------------------------------------------------

output_df = pd.DataFrame({
    "customer_id": test_df["customer_id"],
    "swap_id": test_df["swap_id"],
    "actual_acceptance": y_test,
    "acceptance_probability": probabilities,
    "predicted_acceptance": predictions,
})

output_df.to_csv(
    DATA_DIR / "test_predictions.csv",
    index=False,
)

print("\nPredictions saved to:")
print("ml/data/test_predictions.csv")

print("\nFINAL TEST EVALUATION COMPLETED!")