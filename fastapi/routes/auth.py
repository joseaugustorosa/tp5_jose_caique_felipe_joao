from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session

from config import LOGIN_RATE_LIMIT
from db import get_session
from models.auth import Token
from models.errors import LOGIN_UNAUTHORIZED, RATE_LIMITED
from security.auth import authenticate_user, create_access_token
from security.rate_limit import limiter

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/token",
    response_model=Token,
    summary="Autentica o usuário e emite um JWT",
    responses={**LOGIN_UNAUTHORIZED, **RATE_LIMITED},
)
@limiter.limit(LOGIN_RATE_LIMIT)  # anti brute force: 10 requisicoes por minuto por cliente
def login(
    request: Request,  # exigido pelo SlowAPI para identificar o cliente; precisa se chamar "request"
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
) -> Token:
    """Recebe `username` e `password` como formulário (`application/x-www-form-urlencoded`, padrão OAuth2
    password flow) e devolve um JWT HS256 válido por 30 minutos.

    - **Autenticação:** pública.
    - **Rate limit:** 10 requisições por minuto por IP, contando tentativas certas e erradas. Acima disso
      a resposta é `429` com `Retry-After`.
    - Usuário inexistente e senha errada respondem igual (`401`), para não revelar quais usuários existem.
    """
    # Resposta com token nao deve ficar em cache de navegador ou proxy (RFC 6749, secao 5.1).
    response.headers["Cache-Control"] = "no-store"

    user = authenticate_user(session, form_data.username, form_data.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token, expires_in = create_access_token(user.username)
    return Token(access_token=access_token, expires_in=expires_in)
