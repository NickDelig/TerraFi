from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

from sklearn.metrics import (
    brier_score_loss,
    log_loss,
)
from sklearn.calibration import calibration_curve


DATA_DIR = Path(__file__).parent / "data" / "v2"
FIGURES_DIR = DATA_DIR / "figures"

FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

train_df = pd.read_csv(
    DATA_DIR / "train_v2.csv"
)

predictions = pd.read_csv(
    DATA_DIR / "test_predictions_v2.csv"
)

y_true = predictions["actual_acceptance"]
y_prob = predictions["acceptance_probability"]

# Baseline probability from training data.
baseline_probability = train_df["accepted_swap"].mean()

baseline_probabilities = [
    baseline_probability
] * len(y_true)

# --------------------------------------------------
# CALCULATE METRICS
# --------------------------------------------------

model_brier = brier_score_loss(
    y_true,
    y_prob,
)

baseline_brier = brier_score_loss(
    y_true,
    baseline_probabilities,
)

model_log_loss = log_loss(
    y_true,
    y_prob,
)

baseline_log_loss = log_loss(
    y_true,
    baseline_probabilities,
)

print("=" * 65)
print("TERRAFI V2 - PROBABILITY CALIBRATION ANALYSIS")
print("=" * 65)

print("\nMODEL")
print("-" * 45)

print(f"Brier score: {model_brier:.4f}")
print(f"Log loss:    {model_log_loss:.4f}")

print("\nBASELINE")
print("-" * 45)

print(f"Brier score: {baseline_brier:.4f}")
print(f"Log loss:    {baseline_log_loss:.4f}")

print("\nLOWER VALUES INDICATE BETTER PERFORMANCE.")

# --------------------------------------------------
# CALIBRATION CURVE
# --------------------------------------------------

fraction_positive, mean_predicted = calibration_curve(
    y_true,
    y_prob,
    n_bins=10,
    strategy="quantile",
)

calibration_df = pd.DataFrame({
    "mean_predicted_probability": mean_predicted,
    "actual_acceptance_rate": fraction_positive,
})

calibration_df.to_csv(
    DATA_DIR / "calibration_bins_v2.csv",
    index=False,
)

print("\nCALIBRATION BINS")
print("-" * 65)

print(
    calibration_df.round(4).to_string(index=False)
)

# --------------------------------------------------
# PLOT
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(8, 7))

ax.plot(
    mean_predicted,
    fraction_positive,
    marker="o",
    label="Logistic Regression",
)

ax.plot(
    [0, 1],
    [0, 1],
    linestyle="--",
    label="Perfect calibration",
)

ax.set_title("TerraFi V2 - Probability Calibration")
ax.set_xlabel("Mean predicted probability")
ax.set_ylabel("Observed acceptance frequency")

ax.set_xlim(0, 1)
ax.set_ylim(0, 1)

ax.legend()
ax.grid(alpha=0.3)

fig.tight_layout()

fig.savefig(
    FIGURES_DIR / "calibration_v2.png",
    dpi=300,
)

plt.close(fig)

# --------------------------------------------------
# COMPLETION
# --------------------------------------------------

print("\nSaved:")
print("ml/data/v2/calibration_bins_v2.csv")
print("ml/data/v2/figures/calibration_v2.png")

print("\nCALIBRATION ANALYSIS COMPLETED!")