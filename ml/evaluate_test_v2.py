from pathlib import Path
import json

import joblib
import pandas as pd

from sklearn.dummy import DummyClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
)


# --------------------------------------------------
# PATHS
# --------------------------------------------------

DATA_DIR = Path(__file__).parent / "data" / "v2"
MODEL_DIR = Path(__file__).parent / "models" / "v2"

# --------------------------------------------------
# LOAD SELECTED MODEL AND METADATA
# --------------------------------------------------

model = joblib.load(
    MODEL_DIR / "best_model_v2.joblib"
)

with open(
    MODEL_DIR / "model_metadata_v2.json",
    "r",
    encoding="utf-8",
) as file:
    model_metadata = json.load(file)

selected_threshold = float(
    model_metadata["selected_f1_threshold"]
)

# --------------------------------------------------
# LOAD DATASETS
# --------------------------------------------------

train_df = pd.read_csv(DATA_DIR / "train_v2.csv")
validation_df = pd.read_csv(DATA_DIR / "validation_v2.csv")
test_df = pd.read_csv(DATA_DIR / "test_v2.csv")

# Verify customer separation.
train_customers = set(train_df["customer_id"])
validation_customers = set(validation_df["customer_id"])
test_customers = set(test_df["customer_id"])

assert train_customers.isdisjoint(validation_customers)
assert train_customers.isdisjoint(test_customers)
assert validation_customers.isdisjoint(test_customers)

assert len(test_df) == 1500
assert test_df["customer_id"].nunique() == 750
assert set(test_df["accepted_swap"].unique()) == {0, 1}

# --------------------------------------------------
# PREPARE TEST FEATURES
# --------------------------------------------------

EXCLUDED_COLUMNS = [
    "customer_id",
    "as_of_date",
    "accepted_swap",
]

X_test = test_df.drop(
    columns=EXCLUDED_COLUMNS
)

y_test = test_df["accepted_swap"]

# --------------------------------------------------
# GENERATE PREDICTIONS
# --------------------------------------------------

probabilities = model.predict_proba(
    X_test
)[:, 1]

predictions = (
    probabilities >= selected_threshold
).astype(int)

# --------------------------------------------------
# EVALUATE MODEL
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

# --------------------------------------------------
# DUMMY BASELINE
# --------------------------------------------------

dummy = DummyClassifier(
    strategy="most_frequent"
)

train_X = train_df.drop(
    columns=EXCLUDED_COLUMNS
)

train_y = train_df["accepted_swap"]

dummy.fit(train_X, train_y)

dummy_predictions = dummy.predict(X_test)

dummy_accuracy = accuracy_score(
    y_test,
    dummy_predictions,
)

# --------------------------------------------------
# CONFUSION MATRIX
# --------------------------------------------------

tn, fp, fn, tp = confusion_matrix(
    y_test,
    predictions,
    labels=[0, 1],
).ravel()

# --------------------------------------------------
# PRINT RESULTS
# --------------------------------------------------

print("=" * 70)
print("TERRAFI VERSION 2 - FINAL TEST EVALUATION")
print("=" * 70)

print("\nSELECTED MODEL")
print("-" * 50)

print("Algorithm:", model_metadata["selected_model"])
print("Selection criterion:", model_metadata["selection_metric"])
print("Selected threshold:", selected_threshold)

print("\nTEST DATASET")
print("-" * 50)

print("Records:", len(test_df))
print("Customers:", test_df["customer_id"].nunique())

print(
    "Actual acceptance rate:",
    f"{y_test.mean() * 100:.2f}%",
)

print("Customer overlap: NONE")

print("\nFINAL TEST PERFORMANCE")
print("-" * 50)

print(f"Accuracy:  {accuracy:.4f}")
print(f"Precision: {precision:.4f}")
print(f"Recall:    {recall:.4f}")
print(f"F1-score:  {f1:.4f}")
print(f"ROC-AUC:   {roc_auc:.4f}")
print(f"PR-AUC:    {pr_auc:.4f}")

print("\nDUMMY BASELINE")
print("-" * 50)

print(f"Dummy accuracy: {dummy_accuracy:.4f}")
print(f"Model accuracy: {accuracy:.4f}")

print(
    "Accuracy improvement:",
    f"{(accuracy - dummy_accuracy) * 100:.2f}",
    "percentage points",
)

print("\nCONFUSION MATRIX")
print("-" * 50)

print("True Negatives:", tn)
print("False Positives:", fp)
print("False Negatives:", fn)
print("True Positives:", tp)

# --------------------------------------------------
# PERFORMANCE BY SMART SWAP
# --------------------------------------------------

print("\nPERFORMANCE BY SMART SWAP")
print("-" * 60)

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
    DATA_DIR / "test_predictions_v2.csv",
    index=False,
)

print("\nSaved:")
print(DATA_DIR / "test_predictions_v2.csv")

print("\nVERSION 2 TEST EVALUATION COMPLETED!")