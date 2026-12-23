from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline

from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import (
    RandomForestClassifier,
    ExtraTreesClassifier,
    GradientBoostingClassifier,
    HistGradientBoostingClassifier,
)

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path(__file__).parent / "data" / "v2"
MODEL_DIR = Path(__file__).parent / "models" / "v2"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42
TARGET = "accepted_swap"

EXCLUDED_COLUMNS = [
    "customer_id",
    "as_of_date",
    TARGET,
]


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

train_df = pd.read_csv(DATA_DIR / "train_v2.csv")
validation_df = pd.read_csv(DATA_DIR / "validation_v2.csv")

X_train = train_df.drop(columns=EXCLUDED_COLUMNS)
y_train = train_df[TARGET]

X_validation = validation_df.drop(columns=EXCLUDED_COLUMNS)
y_validation = validation_df[TARGET]

assert list(X_train.columns) == list(X_validation.columns)
assert set(y_train.unique()) == {0, 1}
assert set(y_validation.unique()) == {0, 1}

categorical_features = ["swap_id"]

numeric_features = [
    column
    for column in X_train.columns
    if column not in categorical_features
]


# --------------------------------------------------
# PREPROCESSING
# --------------------------------------------------

def create_preprocessor(scale_numeric=False):

    numeric_transformer = (
        StandardScaler() if scale_numeric else "passthrough"
    )

    return ColumnTransformer(
        transformers=[
            (
                "numeric",
                numeric_transformer,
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


# --------------------------------------------------
# DEFINE MODELS
# --------------------------------------------------

models = {

    "Logistic Regression": Pipeline([
        (
            "preprocessor",
            create_preprocessor(scale_numeric=True),
        ),
        (
            "classifier",
            LogisticRegression(
                C=1.0,
                max_iter=3000,
                random_state=RANDOM_STATE,
            ),
        ),
    ]),

    "Random Forest": Pipeline([
        (
            "preprocessor",
            create_preprocessor(),
        ),
        (
            "classifier",
            RandomForestClassifier(
                n_estimators=400,
                max_depth=None,
                min_samples_split=5,
                min_samples_leaf=2,
                max_features="sqrt",
                class_weight=None,
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
        ),
    ]),

    "Random Forest Balanced": Pipeline([
        (
            "preprocessor",
            create_preprocessor(),
        ),
        (
            "classifier",
            RandomForestClassifier(
                n_estimators=400,
                min_samples_split=5,
                min_samples_leaf=2,
                max_features="sqrt",
                class_weight="balanced",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
        ),
    ]),

    "Extra Trees": Pipeline([
        (
            "preprocessor",
            create_preprocessor(),
        ),
        (
            "classifier",
            ExtraTreesClassifier(
                n_estimators=400,
                min_samples_split=5,
                min_samples_leaf=2,
                max_features="sqrt",
                class_weight=None,
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
        ),
    ]),

    "Gradient Boosting": Pipeline([
        (
            "preprocessor",
            create_preprocessor(),
        ),
        (
            "classifier",
            GradientBoostingClassifier(
                n_estimators=200,
                learning_rate=0.05,
                max_depth=2,
                min_samples_leaf=5,
                random_state=RANDOM_STATE,
            ),
        ),
    ]),

    "Histogram Gradient Boosting": Pipeline([
        (
            "preprocessor",
            create_preprocessor(),
        ),
        (
            "classifier",
            HistGradientBoostingClassifier(
                max_iter=200,
                learning_rate=0.05,
                max_leaf_nodes=15,
                l2_regularization=1.0,
                random_state=RANDOM_STATE,
            ),
        ),
    ]),
}


# --------------------------------------------------
# BASELINE
# --------------------------------------------------

baseline = DummyClassifier(
    strategy="most_frequent"
)

baseline.fit(X_train, y_train)

baseline_predictions = baseline.predict(X_validation)

baseline_accuracy = accuracy_score(
    y_validation,
    baseline_predictions,
)

baseline_probabilities = baseline.predict_proba(
    X_validation
)[:, 1]

baseline_auc = roc_auc_score(
    y_validation,
    baseline_probabilities,
)

print("=" * 75)
print("TERRAFI VERSION 2 - ALGORITHM COMPARISON")
print("=" * 75)

print("\nDATASET INFORMATION")
print("-" * 50)
print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Features:", len(X_train.columns))
print("Training acceptance rate:", f"{y_train.mean() * 100:.2f}%")
print("Validation acceptance rate:", f"{y_validation.mean() * 100:.2f}%")

print("\nDUMMY BASELINE")
print("-" * 50)
print(f"Accuracy: {baseline_accuracy:.4f}")
print(f"ROC-AUC: {baseline_auc:.4f}")


# --------------------------------------------------
# EVALUATE MODELS
# --------------------------------------------------

results = []
fitted_models = {}

thresholds = np.arange(0.05, 0.951, 0.01)

for name, model in models.items():

    print(f"\nTraining: {name}")

    model.fit(X_train, y_train)

    probabilities = model.predict_proba(
        X_validation
    )[:, 1]

    # Standard classification threshold.
    predictions_05 = (
        probabilities >= 0.50
    ).astype(int)

    # Evaluate different validation thresholds.
    threshold_results = []

    for threshold in thresholds:

        predictions = (
            probabilities >= threshold
        ).astype(int)

        threshold_results.append({
            "threshold": threshold,
            "accuracy": accuracy_score(
                y_validation,
                predictions,
            ),
            "f1": f1_score(
                y_validation,
                predictions,
                zero_division=0,
            ),
        })

    threshold_df = pd.DataFrame(threshold_results)

    best_f1_row = threshold_df.loc[
        threshold_df["f1"].idxmax()
    ]

    best_accuracy_row = threshold_df.loc[
        threshold_df["accuracy"].idxmax()
    ]

    result = {
        "model": name,

        "accuracy_05": accuracy_score(
            y_validation,
            predictions_05,
        ),

        "precision_05": precision_score(
            y_validation,
            predictions_05,
            zero_division=0,
        ),

        "recall_05": recall_score(
            y_validation,
            predictions_05,
            zero_division=0,
        ),

        "f1_05": f1_score(
            y_validation,
            predictions_05,
            zero_division=0,
        ),

        "roc_auc": roc_auc_score(
            y_validation,
            probabilities,
        ),

        "pr_auc": average_precision_score(
            y_validation,
            probabilities,
        ),

        "best_f1_threshold": best_f1_row["threshold"],
        "best_f1": best_f1_row["f1"],

        "best_accuracy_threshold": best_accuracy_row["threshold"],
        "best_accuracy": best_accuracy_row["accuracy"],
    }

    results.append(result)
    fitted_models[name] = model

    print(
        f"Validation ROC-AUC: {result['roc_auc']:.4f} | "
        f"F1 at 0.50: {result['f1_05']:.4f}"
    )


# --------------------------------------------------
# COMPARE RESULTS
# --------------------------------------------------

results_df = pd.DataFrame(results)

results_df = results_df.sort_values(
    "roc_auc",
    ascending=False,
)

print("\n\nMODEL COMPARISON")
print("=" * 110)

print(
    results_df.round(4).to_string(index=False)
)

print("\nBASELINE ACCURACY:", f"{baseline_accuracy:.4f}")


# --------------------------------------------------
# SELECT MODEL BY VALIDATION ROC-AUC
# --------------------------------------------------

best_result = results_df.iloc[0]

best_name = best_result["model"]
best_model = fitted_models[best_name]

selected_threshold = float(
    best_result["best_f1_threshold"]
)

print("\nSELECTED MODEL")
print("=" * 60)

print("Algorithm:", best_name)
print(f"Validation ROC-AUC: {best_result['roc_auc']:.4f}")
print(f"Validation PR-AUC: {best_result['pr_auc']:.4f}")
print(f"Selected F1 threshold: {selected_threshold:.2f}")
print(f"Best validation F1: {best_result['best_f1']:.4f}")
print(
    f"Best validation accuracy: "
    f"{best_result['best_accuracy']:.4f}"
)

# --------------------------------------------------
# SAVE RESULTS AND MODEL
# --------------------------------------------------

results_path = DATA_DIR / "model_comparison_v2.csv"

results_df.to_csv(
    results_path,
    index=False,
)

model_path = MODEL_DIR / "best_model_v2.joblib"

joblib.dump(
    best_model,
    model_path,
)

metadata = {
    "selected_model": best_name,
    "selection_metric": "ROC-AUC",
    "validation_roc_auc": float(best_result["roc_auc"]),
    "validation_pr_auc": float(best_result["pr_auc"]),
    "selected_f1_threshold": selected_threshold,
    "validation_f1": float(best_result["best_f1"]),
    "validation_accuracy_at_best_f1_threshold": float(
        best_result["best_accuracy"]
    ),
    "random_state": RANDOM_STATE,
    "test_data_used_for_selection": False,
}

metadata_path = MODEL_DIR / "model_metadata_v2.json"

with open(metadata_path, "w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=4)

print("\nSAVED FILES")
print("-" * 50)
print(results_path)
print(model_path)
print(metadata_path)

print("\nVERSION 2 MODEL COMPARISON COMPLETED!")