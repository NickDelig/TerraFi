# Terrafi - Machine Learning Data Specification

## 1. Project Objective

The objective is to develop a supervised Machine Learning model
that predicts whether a customer is likely to accept a sustainable
purchase recommendation.

The model will support Terrafi's existing Smart Swaps functionality.

This is a binary classification problem.

## 2. Prediction Target

Target variable: `accepted_swap`

- 1: Customer accepts/saves the proposed Smart Swap.
- 0: Customer rejects the proposed Smart Swap.

Important: Acceptance represents choosing a recommendation
in the application. It does not mean that the customer
has completed an actual purchase.

## 3. Existing Smart Swap Options

The model will initially work with two existing Terrafi swaps.

### Fashion

- Original merchant: Fast Fashion Store
- Original ESG score: 28
- Alternative merchant: EcoWear
- Alternative ESG score: 91
- Original price: €60
- Alternative price: €72
- Additional cost: €12
- ESG improvement: 63 points

### Energy

- Original merchant: Shell
- Original ESG score: 42
- Alternative merchant: GreenPower Grid
- Alternative ESG score: 87
- Original price: €70
- Alternative price: €76
- Additional cost: €6
- ESG improvement: 45 points

## 4. Dataset Design

We will generate approximately 5,000 synthetic customers.

Each customer will have two candidate recommendation records:
one for Fashion and one for Energy.

Expected dataset size: 10,000 rows.

Each row represents one customer considering one particular swap.

Each customer will have a synthetic transaction history
covering approximately six months.

The generated transactions will use Terrafi's existing
merchant categories and merchant ESG ratings.

## 5. Model Input Features

### Customer behaviour features

| Feature                | Description                                  |
| ---------------------- | -------------------------------------------- |
| total_spend_6m         | Total spending over six months               |
| transaction_count_6m   | Number of transactions                       |
| avg_transaction_amount | Average transaction amount                   |
| weighted_mean_esg_6m   | Spending-weighted merchant ESG score         |
| high_esg_spend_share   | Percentage of spending at high-ESG merchants |
| low_esg_spend_share    | Percentage of spending at low-ESG merchants  |

### Customer and swap interaction features

| Feature                       | Description                                    |
| ----------------------------- | ---------------------------------------------- |
| swap_id                       | Fashion or Energy                              |
| category_spend_share          | Spending share in the relevant category        |
| category_tx_count             | Number of transactions in that category        |
| from_merchant_spend           | Spending at the original merchant              |
| from_merchant_tx_count        | Purchases at the original merchant             |
| to_merchant_tx_count          | Purchases at the alternative merchant          |
| days_since_last_from_purchase | Days since the last original-merchant purchase |

### Swap characteristics

| Feature         | Description                             |
| --------------- | --------------------------------------- |
| from_esg        | Original merchant ESG score             |
| to_esg          | Alternative merchant ESG score          |
| esg_delta       | ESG improvement                         |
| price_delta_eur | Additional cost                         |
| price_delta_pct | Percentage increase in price            |
| snappies_delta  | Additional Snappies earned if purchased |

Categorical variables will be encoded before model training.

## 6. Synthetic Data Generation

The dataset will be generated using Python, NumPy and Pandas.

Each synthetic customer will have simulated purchasing behaviour
and hidden behavioural characteristics.

Examples include:

- Environmental preference.
- Price sensitivity.
- General customer preference.

These hidden characteristics will influence purchasing behaviour
and the probability of accepting a recommendation.

Acceptance labels will be generated probabilistically,
rather than using completely deterministic rules.

The model will only receive observable transaction-derived
features and swap characteristics.

Hidden customer characteristics will never be used as
model input features.

## 7. Data Leakage Prevention

- Customer IDs will not be model features.
- Hidden behavioural characteristics will not be model features.
- Future transactions will not be used to calculate features.
- Acceptance labels will not influence input features.
- Both records belonging to the same customer must remain
  in the same dataset split.

The dataset will be divided by customer:

- 70% Training
- 15% Validation
- 15% Testing

## 8. Model

Initial algorithm: Random Forest Classifier.

The model will estimate the probability of accepting a
particular Smart Swap.

The two candidate recommendations can then be ranked
using their predicted acceptance probabilities.

## 9. Evaluation

The model will be evaluated using:

- Accuracy
- Precision
- Recall
- F1-score
- Confusion Matrix
- ROC-AUC

The evaluation will use customers not included in training.

## 10. Limitations

All customers, transactions and acceptance labels are synthetic.

The model demonstrates a complete supervised Machine Learning
workflow but does not establish real-world customer behaviour
or actual banking customer acceptance rates.

The current Terrafi prototype does not store historical
customer recommendation acceptance data.
