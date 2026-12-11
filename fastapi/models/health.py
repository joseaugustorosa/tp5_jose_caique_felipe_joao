from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok"] = Field(default="ok", description="Sempre 'ok' quando a API responde")
    version: str = Field(description="Versão da API")
