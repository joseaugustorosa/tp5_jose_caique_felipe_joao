"""Rate limiting: apos o limite configurado, POST /auth/token responde 429."""

from fastapi.testclient import TestClient

from config import LOGIN_RATE_LIMIT
from main import app

LIMIT = int(LOGIN_RATE_LIMIT.split("/")[0])  # 10
BLOCKED = {"detail": "Muitas requisicoes. Tente novamente em instantes."}
SECURITY_HEADERS = (
    "strict-transport-security",
    "x-frame-options",
    "x-content-type-options",
    "content-security-policy",
)


def bad_login(client):
    return client.post("/auth/token", data={"username": "admin", "password": "senha-errada"})


def app_with_client_ip(ip: str):
    """Envolve a app e troca o IP de origem da conexao, para simular um segundo cliente."""

    async def asgi(scope, receive, send):
        if scope["type"] == "http":
            scope = {**scope, "client": (ip, 50000)}
        await app(scope, receive, send)

    return asgi


def test_requisicao_acima_do_limite_retorna_429(client):
    for _ in range(LIMIT):
        assert bad_login(client).status_code == 401

    blocked = bad_login(client)

    assert blocked.status_code == 429
    assert blocked.json() == BLOCKED
    assert blocked.headers["retry-after"] == "60"
    for header in SECURITY_HEADERS:  # o 429 tambem recebe os headers de seguranca
        assert header in blocked.headers


def test_senha_correta_tambem_e_bloqueada_apos_o_limite(client, login):
    for _ in range(LIMIT):
        bad_login(client)

    response = login("admin", "Infnet@2025")

    assert response.status_code == 429
    assert "access_token" not in response.json()


def test_limite_e_por_cliente(client):
    for _ in range(LIMIT + 1):
        bad_login(client)
    assert bad_login(client).status_code == 429

    other_client = TestClient(app_with_client_ip("203.0.113.7"))
    assert bad_login(other_client).status_code == 401


def test_outras_rotas_nao_sao_limitadas(client):
    for _ in range(LIMIT + 5):
        assert client.get("/health").status_code == 200
