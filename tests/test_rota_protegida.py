"""Rota protegida: sem token valido, nenhuma rota que exige autenticacao pode ser acessada."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from config import ALGORITHM, SECRET_KEY

PROTECTED_ROUTES = [
    ("GET", "/predictions"),
    ("GET", "/predictions/1"),
    ("POST", "/predict"),
]
PREDICT_BODY = {"text": "My laptop stopped charging."}
INVALID_CREDENTIALS = {"detail": "Credenciais invalidas ou expiradas"}


def call(client, method, path, headers=None):
    if method == "POST":
        return client.post(path, json=PREDICT_BODY, headers=headers or {})
    return client.get(path, headers=headers or {})


def make_token(sub="admin", key=SECRET_KEY, algorithm=ALGORITHM, expires_in=timedelta(minutes=5)):
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": sub, "iat": now, "exp": now + expires_in}, key, algorithm=algorithm)


@pytest.mark.parametrize("method, path", PROTECTED_ROUTES)
def test_sem_header_authorization_retorna_401(client, method, path):
    response = call(client, method, path)

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("method, path", PROTECTED_ROUTES)
@pytest.mark.parametrize(
    "token",
    [
        pytest.param("isto-nao-e-um-jwt", id="malformado"),
        pytest.param(make_token(expires_in=timedelta(minutes=-1)), id="expirado"),
        pytest.param(make_token(key="chave-de-um-atacante-com-32-bytes!!"), id="assinatura-invalida"),
        pytest.param(make_token(sub="fantasma"), id="usuario-inexistente"),
    ],
)
def test_token_invalido_retorna_401(client, method, path, token):
    response = call(client, method, path, {"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.json() == INVALID_CREDENTIALS
    assert "text" not in response.text  # nenhum dado de prediction vaza no erro


def test_token_sem_assinatura_alg_none_e_recusado(client):
    unsigned = jwt.encode({"sub": "admin"}, key=None, algorithm="none")

    response = client.get("/predictions", headers={"Authorization": f"Bearer {unsigned}"})

    assert response.status_code == 401


def test_esquema_diferente_de_bearer_e_recusado(client):
    response = client.get("/predictions", headers={"Authorization": "Basic YWRtaW46SW5mbmV0QDIwMjU="})

    assert response.status_code == 401


def test_rota_recusada_sem_token_nao_grava_nada(client, admin_headers):
    before = len(client.get("/predictions", headers=admin_headers).json())

    assert client.post("/predict", json=PREDICT_BODY).status_code == 401

    after = len(client.get("/predictions", headers=admin_headers).json())
    assert after == before


def test_rota_publica_continua_acessivel_sem_token(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
