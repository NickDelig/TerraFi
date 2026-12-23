import json
import os
from pathlib import Path

import joblib
import pandas as pd

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from api.schemas import (
    PredictionRequest,
    PredictionResponse,
    HealthResponse,
    ModelInfoResponse,
)

from api.feature_engineering import (
    build_model_input,
    MODEL_FEATURES,
)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    ROOT_DIR
    / "ml"
    / "models"
    / "v2"
    / "best_model_v2.joblib"
)

METADATA_PATH = (
    ROOT_DIR
    / "ml"
    / "models"
    / "v2"
    / "model_metadata_v2.json"
)

DEMO_FIXTURE_PATH = (
    ROOT_DIR
    / "api"
    / "demo_transactions.json"
)

API_TITLE = "TerraFi ML Prediction API"

API_VERSION = "2.0.0"


# --------------------------------------------------
# LOAD TRAINED MODEL
# --------------------------------------------------

if not MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Trained model not found: {MODEL_PATH}"
    )

if not METADATA_PATH.exists():
    raise FileNotFoundError(
        f"Model metadata not found: {METADATA_PATH}"
    )

model = joblib.load(MODEL_PATH)

with open(
    METADATA_PATH,
    "r",
    encoding="utf-8",
) as file:
    model_metadata = json.load(file)

MODEL_NAME = model_metadata["selected_model"]

CLASSIFICATION_THRESHOLD = float(
    model_metadata["selected_f1_threshold"]
)


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title=API_TITLE,
    description=(
        "TerraFi Smart Swap acceptance prediction "
        "using a Logistic Regression model trained "
        "on synthetic customer transaction data."
    ),
    version=API_VERSION,
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

default_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://esg-banking.lovable.app",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]

environment_origins = os.getenv(
    "TERRAFI_ALLOWED_ORIGINS"
)

allowed_origins = (
    [
        origin.strip()
        for origin in environment_origins.split(",")
        if origin.strip()
    ]
    if environment_origins
    else default_origins
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# --------------------------------------------------
# ROOT ENDPOINT
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "application": API_TITLE,
        "version": API_VERSION,
        "status": "running",
        "documentation": "/docs",
    }


# --------------------------------------------------
# HEALTH ENDPOINT
# --------------------------------------------------

@app.get(
    "/health",
    response_model=HealthResponse,
)
def health():

    return HealthResponse(
        status="healthy",
        model_loaded=model is not None,
    )


# --------------------------------------------------
# MODEL INFORMATION ENDPOINT
# --------------------------------------------------

@app.get(
    "/model-info",
    response_model=ModelInfoResponse,
)
def model_info():

    return ModelInfoResponse(
        model_name="TerraFi Smart Swap Acceptance Predictor",
        algorithm=MODEL_NAME,
        model_version="2.0",
        classification_threshold=CLASSIFICATION_THRESHOLD,
        features_count=len(MODEL_FEATURES),
        dataset_type="Synthetic demonstration data",
    )

# --------------------------------------------------
# SYNTHETIC DEMO CUSTOMER ENDPOINT
# --------------------------------------------------

@app.get("/demo-transactions")
def demo_transactions():

    if not DEMO_FIXTURE_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Synthetic demo profile is unavailable.",
        )

    try:
        with open(
            DEMO_FIXTURE_PATH,
            "r",
            encoding="utf-8",
        ) as file:
            fixture = json.load(file)

        return fixture

    except (OSError, json.JSONDecodeError) as error:

        raise HTTPException(
            status_code=500,
            detail="Could not load synthetic demo profile.",
        ) from error

# --------------------------------------------------
# SMART SWAP PREDICTION ENDPOINT
# --------------------------------------------------

@app.post(
    "/predict",
    response_model=PredictionResponse,
)
def predict(request: PredictionRequest):

    try:

        # Convert validated transaction objects
        # to dictionaries for feature engineering.
        transactions = [
            transaction.model_dump()
            for transaction in request.transactions
        ]

        # Build the exact 24 model input features.
        features = build_model_input(
            transactions=transactions,
            swap_id=request.swap_id,
        )

        # Generate acceptance probability.
        probability = float(
            model.predict_proba(features)[0, 1]
        )

        # Apply the validation-selected threshold.
        predicted_acceptance = (
            probability >= CLASSIFICATION_THRESHOLD
        )

        recommendation_status = (
            "likely_to_accept"
            if predicted_acceptance
            else "less_likely_to_accept"
        )

        return PredictionResponse(
            swap_id=request.swap_id,
            acceptance_probability=round(probability, 4),
            predicted_acceptance=bool(predicted_acceptance),
            classification_threshold=CLASSIFICATION_THRESHOLD,
            model_name=MODEL_NAME,
            recommendation_status=recommendation_status,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail="Prediction could not be completed.",
        ) from error

# --------------------------------------------------
# PREDICT ALL SMART SWAPS FOR DEMO CUSTOMER
# --------------------------------------------------

@app.post("/predict-all")
def predict_all():

    if not DEMO_FIXTURE_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Synthetic demo profile is unavailable.",
        )

    try:
        with open(
            DEMO_FIXTURE_PATH,
            "r",
            encoding="utf-8",
        ) as file:
            fixture = json.load(file)

        transactions = [
    {
        "merchant_id": tx["merchantId"],
        "amount_eur": tx["amount"],
        "occurred_on": tx["occurredOn"],
        "payment_method": tx["method"],
    }
    for tx in fixture["transactions"]
]

        predictions = []

        for swap_id in ["fashion", "energy"]:

            features = build_model_input(
                transactions=transactions,
                swap_id=swap_id,
            )

            probability = float(
                model.predict_proba(features)[0, 1]
            )

            predicted_acceptance = (
                probability >= CLASSIFICATION_THRESHOLD
            )

            predictions.append({
                "swap_id": swap_id,
                "acceptance_probability": round(
                    probability, 4
                ),
                "predicted_acceptance": bool(
                    predicted_acceptance
                ),
                "classification_threshold": (
                    CLASSIFICATION_THRESHOLD
                ),
                "recommendation_status": (
                    "likely_to_accept"
                    if predicted_acceptance
                    else "less_likely_to_accept"
                ),
            })

        return {
            "customer_id": fixture["customerId"],
            "data_source": fixture["dataSource"],
            "transaction_count": len(transactions),
            "model_name": MODEL_NAME,
            "predictions": predictions,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Smart Swap predictions could not be generated.",
        ) from error