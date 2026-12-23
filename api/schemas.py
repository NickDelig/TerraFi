from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


MerchantId = Literal[
    "public",
    "ab",
    "ecowear",
    "greenbean",
    "greenpower",
    "shell",
    "generic",
    "fastfashion",
]


class TransactionInput(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
    )

    merchant_id: MerchantId = Field(alias="merchantId")

    amount_eur: float = Field(
        alias="amount",
        gt=0,
        allow_inf_nan=False,
    )

    occurred_on: date = Field(alias="occurredOn")

    payment_method: str = Field(
        alias="method",
        min_length=1,
        max_length=100,
    )


class PredictionRequest(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
    )

    swap_id: Literal["fashion", "energy"] = Field(
        alias="swapId"
    )

    transactions: list[TransactionInput] = Field(
        min_length=20,
        max_length=120,
    )


class PredictionResponse(BaseModel):
    swap_id: str
    acceptance_probability: float
    predicted_acceptance: bool
    classification_threshold: float
    model_name: str
    recommendation_status: str


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool


class ModelInfoResponse(BaseModel):
    model_name: str
    algorithm: str
    model_version: str
    classification_threshold: float
    features_count: int
    dataset_type: str