from pathlib import Path

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


# --------------------------------------------------
# PATHS AND CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path(__file__).parent / "data"
MODEL_DIR = Path(__file__).parent / "models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42
TARGET = "accepted_swap"

# These columns must never be model predictors.
EXCLUDED_COLUMNS = [
    "customer_id",
    "as_of_date",
    TARGET,
]

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

train_df = pd.read_csv(DATA_DIR / "train.csv")
validation_df = pd.read_csv(DATA_DIR / "validation.csv")

X_train = train_df.drop(columns=EXCLUDED_COLUMNS)
y_train = train_df[TARGET]

X_validation = validation_df.drop(columns=EXCLUDED_COLUMNS)
y_validation = validation_df[TARGET]

# --------------------------------------------------
# FEATURE CONFIGURATION
# --------------------------------------------------

categorical_features = ["swap_id"]

numeric_features = [
    column
    for column in X_train.columns
    if column not in categorical_features
]

# Check that the input datasets have matching columns.
assert list(X_train.columns) == list(X_validation.columns)

# Check that only the intended categorical feature is present.
assert X_train[categorical_features].notnull().all().all()

print("=" * 60)
print("TERRAFI MACHINE LEARNING MODEL TRAINING")
print("=" * 60)

print("\nTraining records:", len(X_train))
print("Validation records:", len(X_validation))
print("Numeric features:", len(numeric_features))
print("Categorical features:", len(categorical_features))
print("Total model features:", len(X_train.columns))

print("\nFeatures used:")
for feature in X_train.columns:
    print("-", feature)

# --------------------------------------------------
# PREPROCESSING
# --------------------------------------------------

preprocessor = ColumnTransformer(
    transformers=[
        ("numeric", "passthrough", numeric_features),
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            categorical_features,
        ),
    ]
)

# --------------------------------------------------
# EVALUATION FUNCTION
# --------------------------------------------------

def evaluate_model(name, model):
    model.fit(X_train, y_train)

    predictions = model.predict(X_validation)
    probabilities = model.predict_proba(X_validation)[:, 1]

    results = {
        "model": name,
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
        "roc_auc": roc_auc_score(
            y_validation,
            probabilities,
        ),
    }

    return results, model


# --------------------------------------------------
# MODEL 1: DUMMY BASELINE
# --------------------------------------------------

baseline = DummyClassifier(
    strategy="most_frequent"
)

baseline_results, _ = evaluate_model(
    "Dummy Classifier",
    baseline,
)

# --------------------------------------------------
# MODEL 2: RANDOM FOREST
# --------------------------------------------------

random_forest = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        (
            "classifier",
            RandomForestClassifier(
                n_estimators=300,
                max_depth=None,
                min_samples_split=5,
                min_samples_leaf=2,
                max_features="sqrt",
                class_weight=None,
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
        ),
    ]
)

rf_results, rf_model = evaluate_model(
    "Random Forest",
    random_forest,
)

# --------------------------------------------------
# MODEL 3: RANDOM FOREST WITH BALANCED CLASSES
# --------------------------------------------------

balanced_forest = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        (
            "classifier",
            RandomForestClassifier(
                n_estimators=300,
                max_depth=None,
                min_samples_split=5,
                min_samples_leaf=2,
                max_features="sqrt",
                class_weight="balanced",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
        ),
    ]
)

balanced_results, balanced_model = evaluate_model(
    "Random Forest Balanced",
    balanced_forest,
)

# --------------------------------------------------
# COMPARE MODELS
# --------------------------------------------------

results = pd.DataFrame(
    [
        baseline_results,
        rf_results,
        balanced_results,
    ]
)

print("\n\nVALIDATION RESULTS")
print("=" * 80)

print(
    results.set_index("model").round(4).to_string()
)

# --------------------------------------------------
# SELECT BEST RANDOM FOREST
# --------------------------------------------------

# Select by F1-score, excluding the Dummy baseline.
forest_results = [
    (rf_results, rf_model),
    (balanced_results, balanced_model),
]

best_results, best_model = max(
    forest_results,
    key=lambda item: item[0]["f1"],
)

print("\nBEST RANDOM FOREST MODEL")
print("=" * 60)
print("Selected:", best_results["model"])
print(f"F1-score: {best_results['f1']:.4f}")
print(f"ROC-AUC: {best_results['roc_auc']:.4f}")

# --------------------------------------------------
# SAVE SELECTED MODEL
# --------------------------------------------------

model_path = MODEL_DIR / "best_random_forest.joblib"

joblib.dump(best_model, model_path)

print("\nModel saved to:")
print(model_path)

print("\nMODEL TRAINING COMPLETED SUCCESSFULLY!")