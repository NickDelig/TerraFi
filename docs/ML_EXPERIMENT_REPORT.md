# TerraFi — Machine Learning Experiment Report

## 1. Project Overview

TerraFi is an ESG-oriented banking prototype that includes a Smart Swaps recommendation feature. Smart Swaps suggest alternative merchants that may provide better environmental impact scores and customer rewards.

This experiment investigates whether customer transaction behaviour can be used to predict acceptance of a Smart Swap recommendation.

The task is formulated as a binary classification problem:

- 1: Recommendation accepted.
- 0: Recommendation rejected.

The experiment uses synthetic data because the prototype does not have a real historical dataset of customer acceptance decisions.

The results therefore measure performance on simulated customer behaviour, not real-world customer decisions.

## 2. Dataset Generation

The synthetic transaction dataset contains:

- 5,000 synthetic customers.
- 347,732 transactions.
- Eight merchants.
- Two Smart Swap categories: Fashion and Energy.
- Approximately six months of transaction history per customer.

Each customer has two Smart Swap recommendation records, resulting in 10,000 recommendation records.

The original transaction dataset includes purchase dates, merchant information, transaction amounts, ESG scores and payment methods.

### Version 1

The first acceptance-generation mechanism used simulated customer characteristics, including hidden customer preferences and additional customer-specific effects.

Some of these characteristics were unavailable as model inputs. The resulting prediction task was deliberately challenging.

Version 1 was retained as the initial experimental baseline.

### Version 2

The second acceptance-generation mechanism was redesigned to depend on observable behavioural features.

The simulated acceptance probability incorporates:

- High-ESG spending share.
- Spending-weighted ESG score.
- Low-ESG spending share.
- Spending in the relevant merchant category.
- Recent spending behaviour.
- Category transaction frequency.
- Familiarity with the alternative merchant.
- Existing merchant purchase history.
- Additional Snappies rewards.
- Relative price increase.

The acceptance probability was generated using a logistic function and calibrated to an expected population acceptance rate of approximately 30%.

Binary acceptance labels were sampled from these probabilities using a fixed random seed.

The simulation mechanism and its intermediate probability values were kept separate from the model training dataset.

Importantly, this creates a deliberately learnable synthetic prediction task. High model performance does not establish equivalent performance on real customer data.

## 3. Feature Engineering

A total of 24 model input features were used.

The feature groups include:

### Customer transaction behaviour

- Number of transactions over six months.
- Total spending.
- Average transaction value.
- Spending-weighted ESG score.
- High-ESG and low-ESG spending shares.
- Pay-later spending share.
- Recent spending share.
- Number of distinct merchants.
- Snappies earned.

### Smart Swap-specific behaviour

- Spending in the relevant category.
- Number of category transactions.
- Spending at the current merchant.
- Transaction frequency at the current merchant.
- Transaction frequency at the alternative merchant.
- Days since the last relevant purchase.
- Whether the customer has purchased from the current merchant.

### Recommendation characteristics

- Current merchant ESG score.
- Alternative merchant ESG score.
- ESG improvement.
- Absolute price difference.
- Relative price difference.
- Additional Snappies rewards.

The customer identifier and reference date were excluded from model predictors.

The swap identifier was treated as a categorical feature.

## 4. Data Splitting and Leakage Prevention

The Version 2 dataset was separated into three subsets:

| Subset     | Customers | Records | Share |
| ---------- | --------: | ------: | ----: |
| Training   |     3,500 |   7,000 |   70% |
| Validation |       750 |   1,500 |   15% |
| Testing    |       750 |   1,500 |   15% |

A customer-grouped splitting strategy was implemented using GroupShuffleSplit.

Both recommendations belonging to a customer were always assigned to the same subset.

This prevents recommendations from the same customer appearing in both training and evaluation datasets.

The validation subset was used for algorithm selection and classification threshold selection.

The test subset remained untouched until final evaluation.

## 5. Algorithms Compared

Six classification algorithms were evaluated:

1. Logistic Regression.
2. Random Forest.
3. Random Forest with balanced class weights.
4. Extra Trees.
5. Gradient Boosting.
6. Histogram Gradient Boosting.

A Dummy Classifier using the majority class was included as a baseline.

The selected model was Logistic Regression, based on its highest validation ROC-AUC.

Numeric features were standardised, while the categorical Smart Swap identifier was one-hot encoded.

The selected classification threshold was 0.37, based on validation F1-score optimisation.

## 6. Algorithm Comparison

The following results were obtained on the validation dataset.

| Algorithm                   | Accuracy at 0.50 | F1 at 0.50 | ROC-AUC | Average Precision |
| --------------------------- | ---------------: | ---------: | ------: | ----------------: |
| Logistic Regression         |           85.20% |     0.7357 |  0.9061 |            0.8254 |
| Random Forest               |           85.80% |     0.7473 |  0.9040 |            0.8172 |
| Random Forest Balanced      |           84.87% |     0.7546 |  0.9032 |            0.8202 |
| Extra Trees                 |           84.93% |     0.7277 |  0.9027 |            0.8217 |
| Gradient Boosting           |           85.27% |     0.7372 |  0.9040 |            0.8265 |
| Histogram Gradient Boosting |           84.93% |     0.7303 |  0.9004 |            0.8221 |

Logistic Regression achieved the highest validation ROC-AUC and was selected for final evaluation.

## 7. Cross-Validation

Five-fold GroupKFold cross-validation was performed using the training partition only.

The same customer-grouping constraint was maintained in every fold.

Mean results:

| Metric            |   Mean | Standard deviation |
| ----------------- | -----: | -----------------: |
| Accuracy          | 85.54% |              0.83% |
| Precision         | 75.44% |              2.80% |
| Recall            | 78.83% |              2.28% |
| F1-score          | 0.7706 |             0.0182 |
| ROC-AUC           | 0.9193 |             0.0056 |
| Average Precision | 0.8509 |             0.0235 |

The relatively low variation in ROC-AUC across folds indicates consistent performance across the training customer groups.

## 8. Final Test Evaluation

The selected Logistic Regression model was evaluated on the held-out test dataset.

The test dataset contained 1,500 recommendations from 750 previously unseen customers.

The selected probability threshold was 0.37.

| Metric            | Test result |
| ----------------- | ----------: |
| Accuracy          |      85.60% |
| Precision         |      74.44% |
| Recall            |      76.50% |
| F1-score          |      0.7545 |
| ROC-AUC           |      0.9023 |
| Average Precision |      0.8153 |

### Confusion Matrix

|                   | Predicted rejected | Predicted accepted |
| ----------------- | -----------------: | -----------------: |
| Actually rejected |                952 |                114 |
| Actually accepted |                102 |                332 |

The Dummy Classifier achieved 71.07% test accuracy.

The selected model achieved an accuracy improvement of 14.53 percentage points over this baseline.

## 9. Performance by Smart Swap

### Fashion

- Acceptance rate: 30.27%.
- Precision: 78.48%.
- Recall: 81.94%.
- F1-score: 0.8017.

### Energy

- Acceptance rate: 27.60%.
- Precision: 69.86%.
- Recall: 70.53%.
- F1-score: 0.7019.

The results indicate differences in predictive performance between the two recommendation categories.

## 10. Probability Calibration

Probability calibration was evaluated using the held-out test predictions.

| Metric      | Logistic Regression | Constant-probability baseline |
| ----------- | ------------------: | ----------------------------: |
| Brier score |              0.1059 |                        0.2060 |
| Log loss    |              0.3449 |                        0.6024 |

Lower values indicate better probabilistic predictions.

The calibration analysis showed that predicted acceptance probabilities were reasonably close to observed acceptance frequencies, although some deviations remained across probability ranges.

## 11. Feature Interpretation

The project includes analysis of Random Forest feature importance and permutation importance for Version 1, and logistic regression coefficients for Version 2.

These analyses help explain which behavioural characteristics are associated with the simulated acceptance outcome.

Feature relationships should not be interpreted as causal effects or as evidence of actual customer preferences.

## 12. Limitations

The main limitation is the use of synthetic data.

Acceptance labels were generated through a predefined simulation mechanism rather than collected from real customer interactions.

Consequently:

- The reported metrics do not establish real-world prediction performance.
- The acceptance-generation assumptions influence which patterns the model can learn.
- The two versions use different label-generation mechanisms and are not directly comparable as identical prediction tasks.
- Actual customer preferences may differ from the simulated behaviours.
- The model requires evaluation and recalibration using real, consented customer interaction data before production use.

## 13. Conclusion

The experiment demonstrates an end-to-end supervised learning workflow for an ESG banking recommendation prototype.

It includes synthetic data generation, feature engineering, grouped dataset splitting, algorithm comparison, cross-validation, threshold selection, independent testing, probability calibration and model interpretation.

The selected Version 2 Logistic Regression model achieved 85.60% accuracy and a ROC-AUC of 0.9023 on a held-out synthetic test dataset.

These results demonstrate the model's ability to learn the designed synthetic acceptance mechanism. Further research using real customer interaction data would be necessary to establish practical predictive value.
