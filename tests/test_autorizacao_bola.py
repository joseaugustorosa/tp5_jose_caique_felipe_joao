"""Autorizacao / BOLA: um usuario autenticado nao acessa recursos de outro usuario.

Seed: admin e dono das predictions 1 e 2; analista, das 3, 4 e 5.
"""

import pytest

ADMIN_IDS = {1, 2}
ANALISTA_IDS = {3, 4, 5}
NOT_FOUND = {"detail": "Prediction nao encontrada"}


@pytest.mark.parametrize("user, own_ids", [("admin", ADMIN_IDS), ("analista", ANALISTA_IDS)])
def test_dono_le_as_proprias_predictions(client, request, user, own_ids):
    headers = request.getfixturevalue(f"{user}_headers")
    for prediction_id in own_ids:
        response = client.get(f"/predictions/{prediction_id}", headers=headers)
        assert response.status_code == 200
        assert response.json()["id"] == prediction_id


@pytest.mark.parametrize("user, foreign_ids", [("admin", ANALISTA_IDS), ("analista", ADMIN_IDS)])
def test_usuario_nao_le_predictions_de_outro_usuario(client, request, user, foreign_ids):
    headers = request.getfixturevalue(f"{user}_headers")
    for prediction_id in foreign_ids:
        response = client.get(f"/predictions/{prediction_id}", headers=headers)
        assert response.status_code == 404
        assert response.json() == NOT_FOUND  # nenhum campo do recurso vaza


def test_id_alheio_e_id_inexistente_sao_indistinguiveis(client, admin_headers):
    foreign = client.get(f"/predictions/{min(ANALISTA_IDS)}", headers=admin_headers)
    missing = client.get("/predictions/999999", headers=admin_headers)

    assert foreign.status_code == missing.status_code == 404
    assert foreign.json() == missing.json()


def test_listagem_devolve_apenas_as_proprias_predictions(client, admin_headers, analista_headers):
    for headers, own_ids, foreign_ids in (
        (admin_headers, ADMIN_IDS, ANALISTA_IDS),
        (analista_headers, ANALISTA_IDS, ADMIN_IDS),
    ):
        response = client.get("/predictions", headers=headers)
        assert response.status_code == 200
        returned_ids = {item["id"] for item in response.json()}
        assert own_ids <= returned_ids
        assert returned_ids.isdisjoint(foreign_ids)


def test_nova_prediction_pertence_somente_a_quem_criou(client, admin_headers, analista_headers):
    analista_before = {item["id"] for item in client.get("/predictions", headers=analista_headers).json()}

    created = client.post("/predict", json={"text": "Where is my invoice?"}, headers=admin_headers)
    assert created.status_code == 200

    admin_ids = {item["id"] for item in client.get("/predictions", headers=admin_headers).json()}
    analista_after = {item["id"] for item in client.get("/predictions", headers=analista_headers).json()}
    new_id = max(admin_ids)

    assert analista_after == analista_before
    assert client.get(f"/predictions/{new_id}", headers=analista_headers).status_code == 404


def test_owner_id_no_corpo_nao_transfere_a_posse(client, admin_headers):
    response = client.post(
        "/predict", json={"text": "Where is my invoice?", "owner_id": 2}, headers=admin_headers
    )

    assert response.status_code == 422
