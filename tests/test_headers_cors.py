"""Headers de seguranca e CORS com allowlist explicita de origens."""

import pytest

from config import ALLOWED_ORIGINS, parse_allowed_origins

ALLOWED_ORIGIN = ALLOWED_ORIGINS[0]
EVIL_ORIGIN = "https://evil.example"
SECURITY_HEADERS = (
    "strict-transport-security",
    "x-frame-options",
    "x-content-type-options",
    "content-security-policy",
)


def test_headers_de_seguranca_na_resposta_da_api(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["strict-transport-security"].startswith("max-age=")
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-content-type-options"] == "nosniff"
    csp = response.headers["content-security-policy"]
    assert "default-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp


@pytest.mark.parametrize("path", ["/predictions", "/rota-inexistente"])
def test_headers_de_seguranca_tambem_em_respostas_de_erro(client, path):
    response = client.get(path)

    assert response.status_code in (401, 404)
    for header in SECURITY_HEADERS:
        assert header in response.headers


def test_cors_libera_origem_da_allowlist(client):
    response = client.get("/health", headers={"Origin": ALLOWED_ORIGIN})

    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN


def test_cors_nao_libera_origem_fora_da_lista(client):
    response = client.get("/health", headers={"Origin": EVIL_ORIGIN})

    assert "access-control-allow-origin" not in response.headers


def test_preflight_de_origem_permitida(client):
    response = client.options(
        "/predict",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert "POST" in response.headers["access-control-allow-methods"]
    assert "access-control-allow-credentials" not in response.headers


def test_preflight_de_origem_nao_permitida_e_recusado(client):
    response = client.options(
        "/predict",
        headers={"Origin": EVIL_ORIGIN, "Access-Control-Request-Method": "POST"},
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_curinga_e_recusado_na_configuracao():
    with pytest.raises(ValueError):
        parse_allowed_origins("*")
    with pytest.raises(ValueError):
        parse_allowed_origins("https://app.example,*")


def test_parse_de_origens_remove_espacos_e_barra_final():
    assert parse_allowed_origins(" https://a.example/ , https://b.example ") == [
        "https://a.example",
        "https://b.example",
    ]
