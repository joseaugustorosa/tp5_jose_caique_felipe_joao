from fastapi import APIRouter

from config import API_VERSION
from models.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Verifica se a API está ativa")
def health() -> HealthResponse:
    """Rota pública de monitoramento. Não acessa o banco e não expõe versões de dependências."""
    return HealthResponse(version=API_VERSION)
