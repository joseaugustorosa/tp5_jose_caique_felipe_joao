from pydantic import BaseModel, Field


class Token(BaseModel):
    access_token: str = Field(description="JWT assinado com HS256. Envie como 'Authorization: Bearer <token>'")
    token_type: str = Field(default="bearer", description="Sempre 'bearer'")
    expires_in: int = Field(description="Validade do token em segundos", examples=[1800])


class TokenPayload(BaseModel):
    sub: str
    exp: int


class User(BaseModel):
    id: int
    username: str
    role: str
