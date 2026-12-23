from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import GroupKFold

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
)


DATA_DIR = Path(__file__).parent / "data" / "v2"

THRESHOLD = 0.37
RANDOM_STATE = 42

df = pd.read_csv(DATA_DIR / "train_v2.csv")

excluded = [
    "customer_id",
    "as_of_date",
    "accepted_swap",
]

X = df.drop(columns=excluded)
y = df["accepted_swap"]
groups = df["customer_id"]

categorical_features = ["swap_id"]
numeric_features = [
    column
    for column in X.columns
    if column not in categorical_features
]

cv = GroupKFold(n_splits=5)

results = []

print("=" * 65)
print("TERRAFI V2 - 5-FOLD CUSTOMER-GROUPED CROSS-VALIDATION")
print("=" * 65)

for fold, (train_idx, val_idx) in enumerate(
    cv.split(X, y, groups),
    start=1,
):

    X_train = X.iloc[train_idx]
    X_val = X.iloc[val_idx]

    y_train = y.iloc[train_idx]
    y_val = y.iloc[val_idx]

    train_groups = set(groups.iloc[train_idx])
    val_groups = set(groups.iloc[val_idx])

    assert train_groups.isdisjoint(val_groups)

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numeric",
                StandardScaler(),
                numeric_features,
            ),
            (
                "categorical",
                OneHotEncoder(
                    handle_unknown="ignore",
                    sparse_output=False,
                ),
                categorical_features,
            ),
        ]
    )

    model = Pipeline([
        ("preprocessor", preprocessor),
        (
            "classifier",
            LogisticRegression(
                C=1.0,
                max_iter=3000,
                random_state=RANDOM_STATE,
            ),
        ),
    ])

    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_val)[:, 1]

    predictions = (
        probabilities >= THRESHOLD
    ).astype(int)

    fold_results = {
        "fold": fold,
        "accuracy": accuracy_score(y_val, predictions),
        "precision": precision_score(
            y_val, predictions, zero_division=0
        ),
        "recall": recall_score(
            y_val, predictions, zero_division=0
        ),
        "f1": f1_score(
            y_val, predictions, zero_division=0
        ),
        "roc_auc": roc_auc_score(y_val, probabilities),
        "pr_auc": average_precision_score(y_val, probabilities),
    }

    results.append(fold_results)

    print(
        f"\nFold {fold}: "
        f"Accuracy={fold_results['accuracy']:.4f}, "
        f"F1={fold_results['f1']:.4f}, "
        f"ROC-AUC={fold_results['roc_auc']:.4f}"
    )

results_df = pd.DataFrame(results)

print("\nFIVE-FOLD RESULTS")
print("-" * 65)

print(
    results_df.round(4).to_string(index=False)
)

print("\nMEAN CROSS-VALIDATION PERFORMANCE")
print("-" * 65)

for metric in [
    "accuracy",
    "precision",
    "recall",
    "f1",
    "roc_auc",
    "pr_auc",
]:
    mean = results_df[metric].mean()
    std = results_df[metric].std()

    print(f"{metric:12s}: {mean:.4f} ± {std:.4f}")

# Majority-class baseline.
baseline = DummyClassifier(strategy="most_frequent")

baseline_results = []

for train_idx, val_idx in cv.split(X, y, groups):

    baseline.fit(X.iloc[train_idx], y.iloc[train_idx])

    predictions = baseline.predict(X.iloc[val_idx])

    baseline_results.append(
        accuracy_score(y.iloc[val_idx], predictions)
    )

print("\nDUMMY BASELINE")
print("-" * 65)

print(
    f"Mean accuracy: {np.mean(baseline_results):.4f}"
)

results_df.to_csv(
    DATA_DIR / "cross_validation_v2.csv",
    index=False,
)

print("\nSaved: cross_validation_v2.csv")
print("\nCROSS-VALIDATION COMPLETED!")