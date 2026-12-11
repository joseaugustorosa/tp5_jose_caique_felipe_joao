# Instalação

Requer **Python 3.13**, a mesma versão usada no CI. O `pydantic==2.10.4` fixado no projeto não tem wheel para versões mais novas do Python.

## Ambiente virtual

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

## Variaveis de ambiente
Variaveis de ambiente são nescessarias para a configuração do projeto fastapi e de testes. Para isso é nescessario popular os arquivos `/fastapi/.env` e `/tests/.env`. É possivel usar como base os arquivos `.env.example`encontrados no mesmo diretorio.

Alternativamente, é possivel exeutar os seguintes comandos (linux) para simplesmente clonar os arquivos `.env.example`:
```sh
cp fastapi/.env.example fastapi/.env
cp tests/.env.example tests/.env
```


## Dependências

| Arquivo | Conteúdo | Quando usar |
|---|---|---|
| `requirements.txt` (raiz) | API, testes e bibliotecas do notebook | Ambiente completo |
| `fastapi/requirements.txt` | API e testes | CI, scan do ZAP ou quem só vai rodar a API |

```bash
pip install -r requirements.txt
```

| Pacote | Uso |
|---|---|
| `fastapi`, `uvicorn[standard]` | Framework e servidor ASGI |
| `pydantic` | Validação dos schemas de entrada e saída |
| `PyJWT`, `bcrypt` | Emissão e verificação do JWT; verificação da senha contra o hash |
| `python-multipart` | Leitura do formulário do `OAuth2PasswordRequestForm` |
| `sqlmodel` | Tabelas e consultas ao SQLite |
| `slowapi` | Rate limiting do `/auth/token` |
| `pytest`, `httpx` | Testes em `tests/` (o `TestClient` do FastAPI usa o `httpx`) |
| `pandas`, `numpy`, `matplotlib`, `seaborn` | Análise e gráficos do notebook |
| `scipy` | Testes de hipótese (qui-quadrado, Kolmogorov-Smirnov, Mann-Whitney) e Q-Q plot |
| `scikit-learn` | Regressão linear, métricas e `CountVectorizer` |
| `ipykernel`, `nbconvert` | Execução do notebook |

O Docker só é necessário para repetir o scan do OWASP ZAP (`bash zap/run_zap_scan.sh`).

## Erro comum

Se `uvicorn` ou `pytest` não forem reconhecidos, o ambiente virtual não está ativo ou as dependências não foram instaladas nele. Ative o `.venv` e rode `pip install -r requirements.txt`.
