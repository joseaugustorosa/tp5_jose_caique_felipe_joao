"""Validacao de entrada: corpos, query params e path params invalidos sao rejeitados com 422."""

import pytest


def error_types(response) -> set[str]:
    return {error["type"] for error in response.json()["detail"]}


def test_campo_extra_no_corpo_e_rejeitado(client, admin_headers):
    response = client.post(
        "/predict", json={"text": "Where is my invoice?", "is_admin": True}, headers=admin_headers
    )

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["type"] == "extra_forbidden"
    assert error["loc"] == ["body", "is_admin"]


@pytest.mark.parametrize(
    "body, expected_type",
    [
        pytest.param({"text": "oi"}, "string_too_short", id="texto-curto"),
        pytest.param({"text": "   a   "}, "string_too_short", id="so-espacos"),
        pytest.param({"text": "x" * 2001}, "string_too_long", id="texto-longo"),
        pytest.param({"text": 123}, "string_type", id="tipo-errado"),
        pytest.param({"text": None}, "string_type", id="nulo"),
        pytest.param({}, "missing", id="campo-ausente"),
    ],
)
def test_corpo_invalido_do_predict_e_rejeitado(client, admin_headers, body, expected_type):
    response = client.post("/predict", json=body, headers=admin_headers)

    assert response.status_code == 422
    assert expected_type in error_types(response)


def test_json_malformado_e_rejeitado(client, admin_headers):
    response = client.post(
        "/predict",
        content=b'{"text": "sem fechar',
        headers={**admin_headers, "Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert "json_invalid" in error_types(response)


def test_entrada_rejeitada_nao_e_gravada(client, admin_headers):
    before = len(client.get("/predictions", headers=admin_headers).json())

    client.post("/predict", json={"text": "x" * 5000}, headers=admin_headers)
    client.post("/predict", json={"text": "ok texto", "owner_id": 2}, headers=admin_headers)

    after = len(client.get("/predictions", headers=admin_headers).json())
    assert after == before


@pytest.mark.parametrize("text", ["abc", "x" * 2000], ids=["limite-minimo", "limite-maximo"])
def test_limites_validos_sao_aceitos(client, admin_headers, text):
    response = client.post("/predict", json={"text": text}, headers=admin_headers)

    assert response.status_code == 200
    assert set(response.json()) == {"intent", "confidence", "model_version"}


@pytest.mark.parametrize(
    "path",
    ["/predictions?limit=0", "/predictions?limit=101", "/predictions?skip=-1", "/predictions?limit=abc"],
)
def test_query_params_fora_dos_limites_sao_rejeitados(client, admin_headers, path):
    response = client.get(path, headers=admin_headers)

    assert response.status_code == 422


@pytest.mark.parametrize("prediction_id", ["abc", "0", "-1", "1.5"])
def test_id_invalido_no_path_e_rejeitado(client, admin_headers, prediction_id):
    response = client.get(f"/predictions/{prediction_id}", headers=admin_headers)

    assert response.status_code == 422
