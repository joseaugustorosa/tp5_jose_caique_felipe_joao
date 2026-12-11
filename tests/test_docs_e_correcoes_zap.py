"""Documentacao /docs e regressao das correcoes do scan OWASP ZAP (zap/scan_passivo_zap_TP3.md).

Se alguma correcao for desfeita, estes testes falham no CI antes de o problema voltar a aparecer no ZAP.
"""

import re

import pytest

from config import SWAGGER_UI_CSS_SRI, SWAGGER_UI_CSS_URL, SWAGGER_UI_JS_SRI, SWAGGER_UI_JS_URL

# Diretivas sem fallback para default-src que o ZAP exige (regra 10055).
NO_FALLBACK_DIRECTIVES = ("form-action", "base-uri", "frame-ancestors")


def csp_directives(csp: str) -> dict[str, str]:
    parts = (item.strip().split(" ", 1) for item in csp.split(";") if item.strip())
    return {name: (value[0] if value else "") for name, *value in parts}


# --- ZAP Medium: CSP script-src / style-src unsafe-inline ------------------------------------------


def test_docs_esta_disponivel_e_sem_unsafe_inline(client):
    response = client.get("/docs")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    directives = csp_directives(response.headers["content-security-policy"])
    assert "'unsafe-inline'" not in directives["script-src"]
    assert "'unsafe-inline'" not in directives["style-src"]
    assert "'unsafe-eval'" not in response.headers["content-security-policy"]


def test_docs_nao_tem_script_nem_estilo_inline(client):
    html = client.get("/docs").text

    scripts = re.findall(r"<script\b[^>]*>", html)
    assert scripts, "a pagina precisa carregar o Swagger UI"
    assert all("src=" in tag for tag in scripts)  # todo <script> vem de arquivo
    bodies = re.findall(r"<script\b[^>]*>(.*?)</script>", html, flags=re.DOTALL)
    assert all(body.strip() == "" for body in bodies)  # nenhum codigo entre <script> e </script>
    assert "<style" not in html
    assert "style=" not in html


def test_script_de_inicializacao_e_servido_pela_api(client):
    response = client.get("/docs/swagger-init.js")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/javascript")
    assert "SwaggerUIBundle" in response.text
    assert "/openapi.json" in response.text


# --- ZAP Medium: Sub Resource Integrity Attribute Missing ------------------------------------------


@pytest.mark.parametrize(
    "url, sri",
    [(SWAGGER_UI_JS_URL, SWAGGER_UI_JS_SRI), (SWAGGER_UI_CSS_URL, SWAGGER_UI_CSS_SRI)],
    ids=["swagger-ui-bundle.js", "swagger-ui.css"],
)
def test_recurso_do_cdn_tem_versao_fixa_e_integrity(client, url, sri):
    html = client.get("/docs").text

    tag = next(t for t in re.findall(r"<(?:script|link)\b[^>]*>", html) if url in t)
    assert f'integrity="{sri}"' in tag
    assert 'crossorigin="anonymous"' in tag
    assert re.search(r"swagger-ui-dist@\d+\.\d+\.\d+/", url)  # versao exata, nao "@5"


def test_todo_recurso_externo_da_docs_tem_integrity(client):
    html = client.get("/docs").text

    external = [t for t in re.findall(r"<(?:script|link)\b[^>]*>", html) if "https://" in t]
    assert external
    assert all("integrity=" in tag for tag in external)


# --- ZAP Medium: CSP Failure to Define Directive with No Fallback ----------------------------------


@pytest.mark.parametrize("path", ["/docs", "/health", "/openapi.json"])
def test_csp_define_diretivas_sem_fallback(client, path):
    directives = csp_directives(client.get(path).headers["content-security-policy"])

    for directive in NO_FALLBACK_DIRECTIVES:
        assert directive in directives


def test_csp_da_docs_restringe_cdn_ao_arquivo_exato(client):
    directives = csp_directives(client.get("/docs").headers["content-security-policy"])

    assert SWAGGER_UI_JS_URL in directives["script-src"]
    assert SWAGGER_UI_CSS_URL in directives["style-src"]
    assert "https://cdn.jsdelivr.net " not in directives["script-src"] + " "  # nao libera o dominio todo


# --- Paginas removidas da superficie --------------------------------------------------------------


@pytest.mark.parametrize("path", ["/redoc", "/docs/oauth2-redirect"])
def test_paginas_desnecessarias_foram_desligadas(client, path):
    response = client.get(path)

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/json")


# --- Documentacao OpenAPI usada pelo /docs ---------------------------------------------------------


@pytest.fixture(scope="module")
def openapi(client):
    return client.get("/openapi.json").json()


def test_openapi_declara_o_esquema_de_autenticacao(openapi):
    scheme = openapi["components"]["securitySchemes"]["OAuth2PasswordBearer"]

    assert scheme["type"] == "oauth2"
    assert scheme["flows"]["password"]["tokenUrl"] == "auth/token"
    assert scheme["description"]


@pytest.mark.parametrize(
    "method, path",
    [("post", "/predict"), ("get", "/predictions"), ("get", "/predictions/{prediction_id}")],
)
def test_rotas_protegidas_aparecem_com_cadeado_e_401(openapi, method, path):
    operation = openapi["paths"][path][method]

    assert operation["security"] == [{"OAuth2PasswordBearer": []}]
    assert "401" in operation["responses"]
    assert operation["summary"] and operation["description"]


def test_rotas_publicas_nao_exigem_token(openapi):
    assert "security" not in openapi["paths"]["/health"]["get"]
    assert "security" not in openapi["paths"]["/auth/token"]["post"]


def test_respostas_de_erro_documentadas(openapi):
    paths = openapi["paths"]

    assert {"200", "401", "422", "429"} <= set(paths["/auth/token"]["post"]["responses"])
    assert {"200", "401", "404", "422"} <= set(paths["/predictions/{prediction_id}"]["get"]["responses"])
    assert {"200", "401", "422"} <= set(paths["/predict"]["post"]["responses"])


def test_parametros_e_corpo_documentados(openapi):
    params = {p["name"]: p for p in openapi["paths"]["/predictions"]["get"]["parameters"]}
    assert params["limit"]["description"] and params["skip"]["description"]

    text_schema = openapi["components"]["schemas"]["PredictRequest"]["properties"]["text"]
    assert text_schema["minLength"] == 3
    assert text_schema["maxLength"] == 2000
    assert text_schema["examples"]
    assert openapi["components"]["schemas"]["PredictRequest"]["additionalProperties"] is False
