"""Middleware que adiciona os cabecalhos de seguranca HTTP a todas as respostas da API."""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from config import HSTS_MAX_AGE_SECONDS, SWAGGER_UI_CSS_URL, SWAGGER_UI_JS_URL

# A API so devolve JSON: nenhuma origem de script, estilo, imagem ou frame e necessaria.
# ZAP TP3 (Medium) "CSP: Failure to Define Directive with No Fallback": form-action e base-uri nao herdam
# de default-src, entao precisam ser declaradas explicitamente.
API_CSP = "default-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'"

# CSP da pagina /docs (Swagger UI, servida por routes/docs.py).
# ZAP TP3 (Medium) "CSP: script-src unsafe-inline" e "CSP: style-src unsafe-inline": a versao do TP2
# liberava 'unsafe-inline' porque a pagina padrao do FastAPI tem um <script> inline. A pagina agora
# carrega o script de inicializacao de um arquivo da propria API (/docs/swagger-init.js), entao
# 'unsafe-inline' saiu das duas diretivas. Script e estilo do CDN ficam restritos ao arquivo exato
# (URL completa com versao fixa), nao ao dominio inteiro.
# ZAP TP3 (Medium) "CSP: Failure to Define Directive with No Fallback": form-action e base-uri declaradas.
DOCS_CSP = (
    "default-src 'none'; "
    f"script-src 'self' {SWAGGER_UI_JS_URL}; "
    f"style-src {SWAGGER_UI_CSS_URL}; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "form-action 'self'; "
    "base-uri 'none'; "
    "frame-ancestors 'none'"
)
# ZAP TP3: /redoc e /docs/oauth2-redirect foram desligados em main.py (tambem tinham 'unsafe-inline' e
# scripts de CDN sem SRI). So /docs recebe a politica acima.
DOCS_PATHS = {"/docs"}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["Strict-Transport-Security"] = f"max-age={HSTS_MAX_AGE_SECONDS}; includeSubDomains"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = DOCS_CSP if request.url.path in DOCS_PATHS else API_CSP
        return response
