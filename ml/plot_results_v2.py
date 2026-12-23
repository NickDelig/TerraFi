from pathlib import Path

import joblib
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.metrics import (
    confusion_matrix,
    ConfusionMatrixDisplay,
    roc_curve,
    roc_auc_score,
    precision_recall_curve,
    average_precision_score,
)


# --------------------------------------------------
# PATHS
# --------------------------------------------------

DATA_DIR = Path(__file__).parent / "data" / "v2"
MODEL_DIR = Path(__file__).parent / "models" / "v2"

FIGURES_DIR = DATA_DIR / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# LOAD RESULTS
# --------------------------------------------------

predictions = pd.read_csv(
    DATA_DIR / "test_predictions_v2.csv"
)

test_df = pd.read_csv(
    DATA_DIR / "test_v2.csv"
)

comparison = pd.read_csv(
    DATA_DIR / "model_comparison_v2.csv"
)

model = joblib.load(
    MODEL_DIR / "best_model_v2.joblib"
)

y_true = predictions["actual_acceptance"]
y_pred = predictions["predicted_acceptance"]
y_prob = predictions["acceptance_probability"]


# --------------------------------------------------
# 1. CONFUSION MATRIX
# --------------------------------------------------

cm = confusion_matrix(y_true, y_pred)

fig, ax = plt.subplots(figsize=(7, 6))

display = ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=["Rejected", "Accepted"],
)

display.plot(
    ax=ax,
    values_format="d",
    colorbar=False,
)

ax.set_title("TerraFi V2 - Test Confusion Matrix")

fig.tight_layout()
fig.savefig(FIGURES_DIR / "confusion_matrix_v2.png", dpi=300)
plt.close(fig)


# --------------------------------------------------
# 2. ROC CURVE
# --------------------------------------------------

fpr, tpr, _ = roc_curve(y_true, y_prob)
auc = roc_auc_score(y_true, y_prob)

fig, ax = plt.subplots(figsize=(7, 6))

ax.plot(
    fpr,
    tpr,
    label=f"Logistic Regression (AUC = {auc:.3f})",
)

ax.plot(
    [0, 1],
    [0, 1],
    linestyle="--",
    label="Random classifier",
)

ax.set_title("TerraFi V2 - ROC Curve")
ax.set_xlabel("False Positive Rate")
ax.set_ylabel("True Positive Rate")
ax.legend()
ax.grid(alpha=0.3)

fig.tight_layout()
fig.savefig(FIGURES_DIR / "roc_curve_v2.png", dpi=300)
plt.close(fig)


# --------------------------------------------------
# 3. PRECISION-RECALL CURVE
# --------------------------------------------------

precision, recall, _ = precision_recall_curve(
    y_true,
    y_prob,
)

ap = average_precision_score(y_true, y_prob)
prevalence = y_true.mean()

fig, ax = plt.subplots(figsize=(7, 6))

ax.plot(
    recall,
    precision,
    label=f"Logistic Regression (AP = {ap:.3f})",
)

ax.axhline(
    prevalence,
    linestyle="--",
    label=f"Positive prevalence = {prevalence:.3f}",
)

ax.set_title("TerraFi V2 - Precision-Recall Curve")
ax.set_xlabel("Recall")
ax.set_ylabel("Precision")
ax.legend()
ax.grid(alpha=0.3)

fig.tight_layout()
fig.savefig(
    FIGURES_DIR / "precision_recall_curve_v2.png",
    dpi=300,
)
plt.close(fig)


# --------------------------------------------------
# 4. LOGISTIC REGRESSION COEFFICIENTS
# --------------------------------------------------

preprocessor = model.named_steps["preprocessor"]
classifier = model.named_steps["classifier"]

feature_names = preprocessor.get_feature_names_out()
coefficients = classifier.coef_[0]

coefficient_df = pd.DataFrame({
    "feature": feature_names,
    "coefficient": coefficients,
})

coefficient_df["absolute_coefficient"] = (
    coefficient_df["coefficient"].abs()
)

coefficient_df = coefficient_df.sort_values(
    "absolute_coefficient",
    ascending=False,
)

coefficient_df.to_csv(
    DATA_DIR / "coefficients_v2.csv",
    index=False,
)

top_coefficients = coefficient_df.head(15).sort_values(
    "coefficient"
)

fig, ax = plt.subplots(figsize=(10, 7))

ax.barh(
    top_coefficients["feature"],
    top_coefficients["coefficient"],
)

ax.set_title("TerraFi V2 - Logistic Regression Coefficients")
ax.set_xlabel("Coefficient (standardised numeric features)")
ax.set_ylabel("Feature")
ax.axvline(0, linewidth=0.8)
ax.grid(axis="x", alpha=0.3)

fig.tight_layout()
fig.savefig(
    FIGURES_DIR / "feature_coefficients_v2.png",
    dpi=300,
)
plt.close(fig)


# --------------------------------------------------
# 5. ACTUAL VS PREDICTED ACCEPTANCE BY SWAP
# --------------------------------------------------

swap_comparison = predictions.groupby("swap_id").agg(
    actual_acceptance=("actual_acceptance", "mean"),
    predicted_acceptance=("predicted_acceptance", "mean"),
) * 100

fig, ax = plt.subplots(figsize=(8, 6))

swap_comparison.plot(
    kind="bar",
    ax=ax,
)

ax.set_title("TerraFi V2 - Actual vs Predicted Acceptance")
ax.set_xlabel("Smart Swap")
ax.set_ylabel("Acceptance rate (%)")
ax.legend(["Actual", "Predicted"])
ax.tick_params(axis="x", rotation=0)
ax.grid(axis="y", alpha=0.3)

fig.tight_layout()
fig.savefig(
    FIGURES_DIR / "swap_acceptance_v2.png",
    dpi=300,
)
plt.close(fig)


# --------------------------------------------------
# COMPLETION
# --------------------------------------------------

print("=" * 60)
print("TERRAFI VERSION 2 - VISUALISATIONS")
print("=" * 60)

for file in sorted(FIGURES_DIR.glob("*.png")):
    print(file.name)

print("\nCoefficient data saved:")
print("coefficients_v2.csv")

print("\nAll visualisations generated successfully!")