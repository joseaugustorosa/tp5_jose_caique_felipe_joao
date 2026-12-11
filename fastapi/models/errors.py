"""Formato dos erros da API e respostas reutilizadas na documentacao OpenAPI (/docs)."""

from typing import Any

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    detail: str = Field(description="Mensagem do erro")


def _error(description: str, detail: str, headers: dict[str, Any] | None = None) -> dict[str, Any]:
    response: dict[str, Any] = {
        "model": ErrorResponse,
        "description": description,
        "content": {"application/json": {"example": {"detail": detail}}},
    }
    if headers:
        response["headers"] = headers
    return response


UNAUTHORIZED = {
    401: _error(
        "Token ausente, malformado, expirado ou com assinatura inválida",
        "Credenciais invalidas ou expiradas",
        {"WWW-Authenticate": {"description": "Esquema exigido: Bearer", "schema": {"type": "string"}}},
    )
}

LOGIN_UNAUTHORIZED = {
    401: _error(
        "Usuário ou senha incorretos (a mesma mensagem para os dois casos)",
        "Usuario ou senha incorretos",
    )
}

RATE_LIMITED = {
    429: _error(
        "Limite de requisições excedido para este IP",
        "Muitas requisicoes. Tente novamente em instantes.",
        {"Retry-After": {"description": "Segundos até a janela do limite renovar", "schema": {"type": "integer"}}},
    )
}

NOT_FOUND = {
    404: _error(
        "Prediction inexistente ou pertencente a outro usuário (as duas situações respondem igual)",
        "Prediction nao encontrada",
    )
}
