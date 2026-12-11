from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Intent(str, Enum):
    TECHNICAL_ISSUE = "Technical issue"
    BILLING_INQUIRY = "Billing inquiry"
    CANCELLATION_REQUEST = "Cancellation request"
    PRODUCT_INQUIRY = "Product inquiry"
    REFUND_REQUEST = "Refund request"


class PredictRequest(BaseModel):
    text: str = Field(
        min_length=3,
        max_length=2000,
        description="Texto do ticket de suporte (3 a 2000 caracteres; espaços nas pontas são removidos)",
        examples=["I was charged twice for the same subscription this month."],
    )

    # extra="forbid": qualquer campo nao declarado (ex.: owner_id) faz a requisicao falhar com 422.
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class PredictResponse(BaseModel):
    intent: Intent = Field(description="Intenção prevista")
    confidence: float = Field(ge=0.0, le=1.0, description="Confiança da previsão, entre 0 e 1")
    model_version: str = Field(description="Versão do modelo que gerou a resposta")


class PredictionRead(BaseModel):
    id: int = Field(description="Id da prediction")
    text: str = Field(description="Texto enviado")
    intent: Intent = Field(description="Intenção prevista")
    confidence: float = Field(ge=0.0, le=1.0, description="Confiança da previsão, entre 0 e 1")
    model_version: str = Field(description="Versão do modelo que gerou a resposta")
    created_at: datetime = Field(description="Data e hora da previsão (UTC)")

    model_config = ConfigDict(from_attributes=True)