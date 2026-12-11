# Estrutura do projeto

A árvore completa de diretórios está no [README](../README.md#estrutura-de-pastas).

## Organização da aplicação

A aplicação segue a divisão modular do enunciado, com uma responsabilidade por diretório.

| Item | Responsabilidade |
|---|---|
| `main.py` | Instancia o `FastAPI`, define a descrição exibida no `/docs`, registra middlewares (CORS e headers de segurança), o handler do rate limit e o roteador agregado |
| `config.py` | Parâmetros do JWT, caminho do banco, allowlist de CORS, limite de login e versão fixa do Swagger UI com os hashes SRI |
| `db.py` | Engine SQLModel e a dependência `get_session`. Único ponto de acesso ao banco pela API |
| `sqlite_database.py` | Cria o schema e chama a população inicial. Não é importado pela API |
| `sqlite_populate.py` | Dados de exemplo e funções que populam o banco |
| `models/` | Schemas Pydantic (entrada e saída), respostas de erro documentadas (`errors.py`) e tabelas SQLModel (`tables.py`) |
| `routes/` | Um módulo por área: `health`, `auth`, `predict` e `docs` (página `/docs`). O `__init__.py` agrega os roteadores em `api_router` |
| `security/` | `auth.py` (OAuth2, bcrypt, emissão e validação do JWT), `headers.py` (middleware de headers e CSP) e `rate_limit.py` (SlowAPI) |

As rotas não conhecem detalhes de criptografia e o módulo de segurança não conhece HTTP além das exceções que levanta. A dependência `get_current_user` é o único ponto de contato entre os dois.

## Testes

Os testes ficam em `tests/`, na raiz, separados por aspecto de segurança. O `conftest.py` coloca `fastapi/` no `sys.path`, cria um banco temporário com `sqlite_database.build_database` e oferece os fixtures `client`, `login`, `admin_headers` e `analista_headers`.
