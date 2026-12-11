from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded

from config import ALLOWED_ORIGINS, API_TITLE, API_VERSION, DATABASE_PATH, MODEL_NAME
from routes import api_router
from security.headers import SecurityHeadersMiddleware
from security.rate_limit import limiter, rate_limit_exceeded_handler
from services.classificador import load_classifier

API_DESCRIPTION = """
API de classificação de intenção de tickets de suporte ao cliente.

## Autenticação

As rotas com cadeado exigem um JWT no header `Authorization: Bearer <token>`.

1. Clique em **Authorize**, informe usuário e senha e confirme. O Swagger chama `POST /auth/token` e guarda
   o token apenas nesta aba.
2. Chame as rotas protegidas normalmente. Sem token, ou com token inválido ou expirado, a resposta é `401`.

O token vale 30 minutos.

## Controles de segurança

| Controle | Comportamento |
|---|---|
| Rate limiting | `POST /auth/token` aceita 10 requisições por minuto por IP. Acima disso: `429` com `Retry-After`. |
| Isolamento por dono (anti-BOLA) | Cada usuário só acessa as próprias predictions. Id de outro usuário responde `404`. |
| Validação de entrada | Texto fora de 3 a 2000 caracteres ou campo não declarado no corpo: `422`. |
| Headers | HSTS, CSP, X-Frame-Options e X-Content-Type-Options em todas as respostas. |
"""

OPENAPI_TAGS = [
    {"name": "health", "description": "Monitoramento. Rota pública."},
    {
        "name": "auth",
        "description": "Login no padrão OAuth2 password flow. Devolve o JWT usado nas rotas protegidas.",
    },
    {
        "name": "predict",
        "description": "Classificação de intenção e histórico de predictions. Todas exigem Bearer JWT.",
    },
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # create_engine criaria um arquivo vazio se ele nao existisse; falhar aqui da uma mensagem clara.
    if not DATABASE_PATH.exists():
        raise RuntimeError(
            f"Banco nao encontrado em {DATABASE_PATH}. Rode 'python sqlite_database.py' dentro de fastapi/."
        )

    app.state.classifier = load_classifier(MODEL_NAME)

    yield


app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description=API_DESCRIPTION,
    openapi_tags=OPENAPI_TAGS,
    lifespan=lifespan,
    # ZAP TP3 (Medium) "CSP: script-src/style-src unsafe-inline" e "Sub Resource Integrity Attribute
    # Missing": as paginas padrao do FastAPI foram desligadas. /docs agora e servido por routes/docs.py,
    # sem script inline e com SRI. /redoc e /docs/oauth2-redirect nao sao usados pelo fluxo password
    # e ficam desativados para reduzir a superficie de ataque.
    docs_url=None,
    redoc_url=None,
    swagger_ui_oauth2_redirect_url=None,
)

# Rate limiting (SlowAPI): o limiter precisa estar em app.state e o 429 tem handler proprio.
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Ordem dos middlewares: o ultimo adicionado e o mais externo. Os cabecalhos de seguranca ficam por fora
# do CORS para tambem cobrirem respostas de preflight e respostas de erro (401, 422, 429).
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,  # allowlist explicita, sem "*"
    allow_credentials=False,  # a autenticacao e por header Authorization (Bearer), nao por cookie
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)
app.add_middleware(SecurityHeadersMiddleware)

app.include_router(api_router)
