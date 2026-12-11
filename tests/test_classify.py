from models.predict import Intent


def test_classify_entrada_valida(client, admin_headers):
    response = client.post(
        "/classify",
        json={"text": "My laptop stopped charging after the system update."},
        headers=admin_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"intent", "confidence", "model_version"}
    assert body["intent"] in {item.value for item in Intent}
    assert 0.0 <= body["confidence"] <= 1.0
    assert isinstance(body["model_version"], str) and len(body["model_version"]) > 0


def test_classify_entrada_invalida_retorna_422(client, admin_headers):
    response = client.post(
        "/classify",
        json={"text": "ab", "extra_field": 123},
        headers=admin_headers,
    )
    assert response.status_code == 422