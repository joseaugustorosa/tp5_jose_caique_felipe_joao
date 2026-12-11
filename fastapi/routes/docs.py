"""Pagina /docs (Swagger UI) servida pela propria API.

ZAP TP3 (Medium) "CSP: script-src unsafe-inline", "CSP: style-src unsafe-inline" e
"Sub Resource Integrity Attribute Missing": a pagina padrao do FastAPI (TP2) tinha um <script> inline e
carregava o Swagger UI de um CDN, em versao flutuante, sem o atributo integrity. Isso obrigava a CSP a
liberar 'unsafe-inline' e deixava a pagina executar qualquer JS que o CDN entregasse.

Correcao:
- nenhum script ou estilo inline: a inicializacao do Swagger UI vem de /docs/swagger-init.js;
- arquivos do CDN com versao fixa, integrity (SHA-384) e crossorigin="anonymous";
- a CSP da pagina (security/headers.py) nao tem mais 'unsafe-inline'.
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, Response

from config import API_TITLE, SWAGGER_UI_CSS_SRI, SWAGGER_UI_CSS_URL, SWAGGER_UI_JS_SRI, SWAGGER_UI_JS_URL

router = APIRouter(include_in_schema=False)

SWAGGER_INIT_PATH = "/docs/swagger-init.js"

DOCS_HTML = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{API_TITLE} - Swagger UI</title>
<link rel="stylesheet" href="{SWAGGER_UI_CSS_URL}" integrity="{SWAGGER_UI_CSS_SRI}" crossorigin="anonymous" referrerpolicy="no-referrer">
</head>
<body>
<div id="swagger-ui"></div>
<script src="{SWAGGER_UI_JS_URL}" integrity="{SWAGGER_UI_JS_SRI}" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
<script src="{SWAGGER_INIT_PATH}"></script>
</body>
</html>
"""

# Mesmas opcoes que o FastAPI usa por padrao, menos o oauth2RedirectUrl (o fluxo password nao usa
# redirecionamento). persistAuthorization fica desligado: o token nao vai para o localStorage.
SWAGGER_INIT_JS = """window.ui = SwaggerUIBundle({
  url: "/openapi.json",
  dom_id: "#swagger-ui",
  layout: "BaseLayout",
  deepLinking: true,
  showExtensions: true,
  showCommonExtensions: true,
  presets: [SwaggerUIBundle.presets.apis, SwaggerUIBundle.SwaggerUIStandalonePreset],
});
"""


@router.get("/docs", response_class=HTMLResponse)
def swagger_ui() -> HTMLResponse:
    return HTMLResponse(DOCS_HTML)


@router.get(SWAGGER_INIT_PATH)
def swagger_init() -> Response:
    return Response(SWAGGER_INIT_JS, media_type="text/javascript")
