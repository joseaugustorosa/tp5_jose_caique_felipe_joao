"""Autenticacao: comportamento do POST /auth/token para credenciais validas e invalidas."""

import jwt

from config import ACCESS_TOKEN_EXPIRE_MINUTES, ALGORITHM, SECRET_KEY

WRONG_CREDENTIALS = {"detail": "Usuario ou senha incorretos"}


def test_credenciais_validas_emitem_jwt(login):
    response = login("admin", "Infnet@2025")

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == ACCESS_TOKEN_EXPIRE_MINUTES * 60
    claims = jwt.decode(body["access_token"], SECRET_KEY, algorithms=[ALGORITHM])
    assert claims["sub"] == "admin"
    assert claims["exp"] > claims["iat"]


def test_resposta_com_token_nao_pode_ir_para_cache(login):
    response = login("analista", "Analista@2025")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"


def test_senha_errada_retorna_401_sem_token(login):
    response = login("admin", "senha-errada")

    assert response.status_code == 401
    assert response.json() == WRONG_CREDENTIALS
    assert response.headers["www-authenticate"] == "Bearer"
    assert "access_token" not in response.json()


def test_usuario_inexistente_responde_igual_a_senha_errada(login):
    unknown_user = login("usuario-que-nao-existe", "qualquer")
    wrong_password = login("admin", "senha-errada")

    # Mesma resposta nos dois casos: a API nao revela quais usuarios existem.
    assert unknown_user.status_code == wrong_password.status_code == 401
    assert unknown_user.json() == wrong_password.json() == WRONG_CREDENTIALS


def test_senha_de_outro_usuario_nao_autentica(login):
    response = login("admin", "Analista@2025")

    assert response.status_code == 401


def test_login_sem_campos_obrigatorios_retorna_422(client):
    response = client.post("/auth/token", data={"username": "admin"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "password"]


def test_token_emitido_da_acesso_a_rota_protegida(client, admin_headers):
    response = client.get("/predictions", headers=admin_headers)

    assert response.status_code == 200
