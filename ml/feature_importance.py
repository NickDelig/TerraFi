from pathlib import Path

import joblib
import pandas as pd

from sklearn.inspection import permutation_importance
from sklearn.metrics import f1_score


DATA_DIR = Path(__file__).parent / "data"
MODEL_DIR = Path(__file__).parent / "models"

THRESHOLD = 0.40

# Load model and validation dataset.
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

# --------------------------------------------------
# 1. RANDOM FOREST FEATURE IMPORTANCE
# --------------------------------------------------

preprocessor = model.named_steps["preprocessor"]
classifier = model.named_steps["classifier"]

feature_names = preprocessor.get_feature_names_out()

importance_values = classifier.feature_importances_

importance_df = pd.DataFrame({
    "feature": feature_names,
    "importance": importance_values,
})

importance_df = importance_df.sort_values(
    "importance",
    ascending=False,
)

print("=" * 70)
print("TERRAFI FEATURE IMPORTANCE ANALYSIS")
print("=" * 70)

print("\nRANDOM FOREST FEATURE IMPORTANCE")
print("-" * 70)

print(
    importance_df.head(15).round(5).to_string(index=False)
)

# --------------------------------------------------
# 2. PERMUTATION IMPORTANCE
# --------------------------------------------------

def f1_at_threshold(estimator, X, y):
    probabilities = estimator.predict_proba(X)[:, 1]

    predictions = (
        probabilities >= THRESHOLD
    ).astype(int)

    return f1_score(
        y,
        predictions,
        zero_division=0,
    )


print("\nCalculating permutation importance...")
print("This tests how much F1 changes when each feature is shuffled.")

permutation_result = permutation_importance(
    model,
    X_validation,
    y_validation,
    scoring=f1_at_threshold,
    n_repeats=3,
    random_state=42,
    n_jobs=1,
)

permutation_df = pd.DataFrame({
    "feature": X_validation.columns,
    "importance_mean": permutation_result.importances_mean,
    "importance_std": permutation_result.importances_std,
})

permutation_df = permutation_df.sort_values(
    "importance_mean",
    ascending=False,
)

print("\nPERMUTATION IMPORTANCE")
print("-" * 70)

print(
    permutation_df.head(15).round(5).to_string(index=False)
)

# --------------------------------------------------
# 3. SAVE RESULTS
# --------------------------------------------------

importance_df.to_csv(
    DATA_DIR / "random_forest_importance.csv",
    index=False,
)

permutation_df.to_csv(
    DATA_DIR / "permutation_importance.csv",
    index=False,
)

print("\nSaved:")
print("ml/data/random_forest_importance.csv")
print("ml/data/permutation_importance.csv")

print("\nFEATURE IMPORTANCE ANALYSIS COMPLETED!")