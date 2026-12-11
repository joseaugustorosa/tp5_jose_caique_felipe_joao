# Sistema de Atendimento ao Cliente com IA | TP3

## Objetivo

Classificar a intenção de mensagens de atendimento ao cliente (`Billing inquiry`, `Cancellation request`, `Product inquiry`, `Refund request` e `Technical issue`) e expor essa classificação por uma API FastAPI segura.

O TP3 fecha a primeira fase do projeto e prepara a segunda:

- **Consolidação:** EDA completo em um único notebook, regressão linear com análise de resíduos e formalização do problema de classificação.
- **API blindada:** suíte de testes de segurança com pytest, CI no GitHub Actions e auditoria final com OWASP ZAP.
- **Planejamento:** modelo candidato, representação do texto com `CountVectorizer` e alvo do teste adversarial.

## Autores

- Caique Sanderson de Sá Borges
- Filipe Vasconcelos Vilarino
- João Victor Cicero de Miranda Teixeira Ramos
- José Augusto Nascimento Rosa Santos

## Instalação

Requer **Python 3.13** (mesma versão do CI; o `pydantic==2.10.4` não tem wheel para versões mais novas). O Docker só é necessário para repetir o scan do OWASP ZAP.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt      # API, testes e notebook
```

***LEMBRE-SE DE INICIALIZAR AS VARIAVEIS DE AMBIENTE em `/fastapi/.env` e `/tests/.env`.** Arquivos `.env.example` podem ser encontrados nos diretorios para servir como base.


Para instalar só a API e os testes: `pip install -r fastapi/requirements.txt`.

## Banco de dados

O banco SQLite fica em `fastapi/database.db` e já vem populado no repositório. Para criar ou recriar, de dentro de `fastapi/`:

```bash
cd fastapi
python sqlite_database.py            # cria o schema e faz a população inicial (pode rodar mais de uma vez)
python sqlite_database.py --reset    # apaga o arquivo e recria tudo do zero
python sqlite_populate.py            # só popula: insere usuários e predictions que ainda não existem
```

| Arquivo | Responsabilidade |
|---|---|
| `fastapi/sqlite_database.py` | Schema (`users`, `predictions`) e população inicial, usando `sqlite3` |
| `fastapi/sqlite_populate.py` | Dados de exemplo e funções que populam o banco |

Dados de exemplo: dois usuários e cinco predictions de donos diferentes.

| Usuário | Senha | Papel | Predictions |
|---|---|---|---|
| `admin` | `Infnet@2025` | `admin` | ids 1 e 2 |
| `analista` | `Analista@2025` | `user` | ids 3, 4 e 5 |

As senhas ficam no banco só como hash bcrypt. São credenciais de desenvolvimento.

## Execução da API

O `main.py` fica dentro de `fastapi/`, então o servidor sobe de dentro dessa pasta:

```bash
cd fastapi
uvicorn main:app --reload
```

- API: `http://127.0.0.1:8000`
- Documentação interativa: `http://127.0.0.1:8000/docs`. Clique em **Authorize**, informe usuário e senha e teste as rotas protegidas.

| Método | Rota | Autenticação | Descrição |
|---|---|---|---|
| `GET` | `/health` | pública | Verifica se a API está ativa |
| `POST` | `/auth/token` | pública, 10 req/min por IP | Login (OAuth2 password flow); devolve um JWT de 30 minutos |
| `POST` | `/predict` | Bearer JWT | Classifica a intenção do texto e grava a prediction no nome do usuário |
| `GET` | `/predictions` | Bearer JWT | Lista as predictions do próprio usuário |
| `GET` | `/predictions/{id}` | Bearer JWT | Detalha uma prediction do próprio usuário; id de outro usuário responde `404` |

## Testes

Na raiz do repositório:

```bash
pytest tests/ -v
```

A suíte tem 85 testes e usa o `TestClient` do FastAPI. Cada execução cria um banco novo em pasta temporária; o `fastapi/database.db` não é alterado.

| Arquivo | Aspecto de segurança | O que verifica |
|---|---|---|
| `tests/test_autenticacao.py` | Autenticação | Credenciais válidas geram JWT (`200`); senha errada e usuário inexistente respondem `401` com a mesma mensagem; resposta com token tem `Cache-Control: no-store` |
| `tests/test_autorizacao_bola.py` | Autorização / BOLA | Usuário lê as próprias predictions (`200`) e recebe `404` nas de outro usuário, sem vazar dados; listagem filtrada por dono; `owner_id` no corpo é rejeitado |
| `tests/test_validacao_entrada.py` | Validação de entrada | Campo extra (`extra="forbid"`), texto curto, longo, nulo ou com tipo errado, JSON malformado e query/path params inválidos respondem `422`; entrada rejeitada não é gravada |
| `tests/test_rate_limit.py` | Rate limiting | A 11ª requisição em 1 minuto ao `/auth/token` responde `429` com `Retry-After`; senha correta também é bloqueada; o limite é por IP |
| `tests/test_rota_protegida.py` | Rota protegida | Sem token, token malformado, expirado, com assinatura inválida, `alg: none` ou de usuário inexistente: `401` nas três rotas protegidas |
| `tests/test_headers_cors.py` | Headers e CORS | HSTS, CSP, X-Frame-Options e X-Content-Type-Options em respostas normais e de erro; CORS só para origens da allowlist |
| `tests/test_docs_e_correcoes_zap.py` | Correções do ZAP e `/docs` | CSP sem `unsafe-inline`, SRI nos arquivos do CDN, diretivas sem fallback, páginas desligadas e documentação OpenAPI completa |

## Integração contínua (GitHub Actions)

O workflow [`.github/workflows/tests.yml`](.github/workflows/tests.yml) roda a cada push, em qualquer branch, e em pull requests, lendo os segredos configurados no repositório:

1. obtém o código (`actions/checkout`);
2. configura o Python 3.13 (`actions/setup-python`);
3. instala as dependências de `fastapi/requirements.txt`;
4. Inicializa as variaveis de ambiente
5. executa `pytest tests/ -v`.

Se qualquer teste falhar, o pytest termina com código diferente de zero e o job falha. O resultado de cada execução fica na aba **Actions** do repositório.

## Auditoria OWASP ZAP

Scan passivo da API em execução, antes e depois das correções. Análise completa em [`zap/scan_passivo_zap_TP3.md`](zap/scan_passivo_zap_TP3.md).

| Severidade | Antes (TP2) | Depois (TP3) |
|---|---|---|
| High | 0 | 0 |
| Medium | 4 | 0 |
| Low | 1 | 0 |
| Informational | 2 | 2 |

Relatório final do ZAP: [`zap/relatorio_zap_TP3.html`](zap/relatorio_zap_TP3.html) (também em `.md` e `.json`). Para repetir o scan, com o Docker ativo: `bash zap/run_zap_scan.sh`.

## Notebook

```bash
jupyter nbconvert --to notebook --execute --inplace eda/eda_tp3.ipynb
```

O comando executa todas as células e salva as saídas no próprio arquivo. Outra opção é abrir o notebook no VS Code, escolher o kernel do `.venv` e usar **Run All**. O notebook só lê o CSV e não grava nada em disco.

| Parte | Conteúdo |
|---|---|
| 1. EDA (TP1 e TP2) | Compreensão do problema, inspeção, qualidade, limpeza, análise univariada e multivariada, testes de hipótese, outliers, hipóteses sobre as intenções e conclusões |
| 2. Regressão linear (TP3) | Alvo `text_word_count`, entradas estruturais do texto e metadados, R² e RMSE contra baseline, coeficientes, residual plot, Q-Q plot e limitações |
| 3. Classificação (TP3) | Pergunta, X, y, as 5 classes, distribuição (tabela, gráfico e teste) e por que classificação e não regressão |
| 4. Conclusões do TP3 | Síntese e próximos passos |

## Estrutura de pastas

```
.
├── .github/workflows/tests.yml    CI: pytest tests/ -v a cada push
├── data/
│   └── customer_support_tickets.csv
├── docs/                          documentação complementar (API, dataset, segurança)
├── eda/
│   └── eda_tp3.ipynb              EDA completo (TP1, TP2 e TP3)
├── fastapi/
│   ├── main.py                    app, middlewares e descrição da documentação
│   ├── config.py                  JWT, CORS, rate limit e versão fixa do Swagger UI
│   ├── db.py                      engine e sessão SQLModel
│   ├── database.db                banco SQLite com dados de exemplo
│   ├── sqlite_database.py         criação do schema e população inicial
│   ├── sqlite_populate.py         dados de exemplo e população
│   ├── requirements.txt           dependências da API e dos testes
│   ├── models/                    schemas Pydantic, erros documentados e tabelas SQLModel
│   ├── routes/                    health, auth, predict e docs (/docs)
│   └── security/                  JWT, headers de segurança e rate limit
├── others/
│   ├── planejamento_tp3.md        planejamento do modelo e do teste adversarial
│   ├── planejamento.md            mesmo conteúdo, com o nome da estrutura do enunciado
│   ├── dfd.png, dfd.mmd           diagrama de fluxo de dados
├── tests/                         testes de segurança (pytest + TestClient)
├── zap/
│   ├── scan_passivo_zap_TP3.md    análise dos findings Medium e High
│   ├── relatorio_zap_TP3.*        relatório final exportado pelo ZAP (html, md, json)
│   ├── antes/                     relatório do scan antes das correções
│   ├── evidencias/                captura do /docs funcionando com a CSP nova
│   ├── zap_plan.yaml              plano do scan (Automation Framework)
│   └── run_zap_scan.sh            sobe a API em container e roda o scan
├── pytest.ini
├── requirements.txt               ambiente completo (API, testes e notebook)
└── README.md
```

## Alterações na API no TP3

| Alteração | Motivo |
|---|---|
| `/docs` servido por `routes/docs.py`, sem script inline e com SRI; CSP sem `'unsafe-inline'` e com `form-action` e `base-uri` | Correção dos 4 findings Medium do ZAP |
| `/redoc` e `/docs/oauth2-redirect` desligados | Também tinham os findings e não são usados pelo fluxo password |
| Descrições, exemplos, respostas de erro (`401`, `404`, `429`) e esquema de autenticação documentados no OpenAPI | Documentação interativa completa em `/docs` |
| `Cache-Control: no-store` na resposta de `/auth/token` | O token não deve ficar em cache (RFC 6749) |
| `prediction_id` com `ge=1` | Ids menores que 1 respondem `422` em vez de consultar o banco |
| Testes movidos para `tests/` na raiz, com banco temporário criado a cada execução | Estrutura pedida e testes independentes do `database.db` |
| `sqlite_database.py` dividido em criação (`sqlite_database.py`) e população (`sqlite_populate.py`) | Estrutura pedida |

Os controles de segurança do TP2 (JWT, BOLA, validação, rate limit, CORS e headers) já funcionavam e não precisaram de mudança para os testes passarem. O único teste que falhava (limite por cliente) usava um parâmetro do `TestClient` inexistente na versão do Starlette do projeto e foi reescrito.

## Onde cada requisito do TP3 está atendido

| Requisito | Onde |
|---|---|
| Regressão linear: alvo, entradas e treinamento | Notebook, seções 2.1 e 2.2 |
| R², RMSE, residual plot, Q-Q plot, interpretação e limitações | Notebook, seções 2.2 a 2.6 |
| Por que a regressão não representa a classificação de intenções | Notebook, seção 2.6 |
| Pergunta de classificação, X, y e as 5 classes | Notebook, seção 3.1 |
| Distribuição das classes (quantidade, percentual, gráfico e teste) | Notebook, seção 3.2 |
| Por que classificação e não regressão linear | Notebook, seção 3.3 |
| 5+ testes de segurança com `TestClient` (autenticação, BOLA, validação, rate limit, rota protegida) | [`tests/`](tests/), tabela da seção Testes |
| Workflow do GitHub Actions | [`.github/workflows/tests.yml`](.github/workflows/tests.yml) |
| Auditoria ZAP com findings Medium/High, risco, correção e evidência | [`zap/scan_passivo_zap_TP3.md`](zap/scan_passivo_zap_TP3.md) e comentários `ZAP TP3` no código |
| `/docs` funcional e documentado | `http://127.0.0.1:8000/docs` e [`fastapi/routes/docs.py`](fastapi/routes/docs.py) |
| Relatório final do ZAP | [`zap/relatorio_zap_TP3.html`](zap/relatorio_zap_TP3.html) |
| Modelo candidato e `CountVectorizer` | [`others/planejamento_tp3.md`](others/planejamento_tp3.md), seções 1 e 2 |
| Alvo do teste adversarial | [`others/planejamento_tp3.md`](others/planejamento_tp3.md), seção 3 (endereço a preencher após o deploy) |

## TP5 — Agente com ferramenta adicional e pentest adversarial

O TP5 adiciona, em cima da mesma API: uma ferramenta nova para o agente de atendimento, demonstrações de
`tool_use_behavior`/`tool_choice` e de memória persistente com `SQLiteSession`, e um pentest adversarial.

| Entrega | Onde |
|---|---|
| Ferramenta `buscar_prediction` (Pydantic, chama `GET /predictions/{id}` via `requests`/`httpx`) | [`fastapi/agent.py`](fastapi/agent.py) |
| Comparação `run_llm_again` (padrão) vs. `tool_use_behavior="stop_on_first_tool"` vs. `tool_choice` forçado | [`fastapi/demo_tp5.py`](fastapi/demo_tp5.py), evidência em [`pentest/evidencias_agente/demo_comportamento.txt`](pentest/evidencias_agente/demo_comportamento.txt) |
| Memória persistente com `SQLiteSession` entre reinícios do processo | [`fastapi/demo_tp5.py`](fastapi/demo_tp5.py) (`python demo_tp5.py sessao "..."`), evidência em [`pentest/evidencias_agente/demo_sessao_persistente.txt`](pentest/evidencias_agente/demo_sessao_persistente.txt) |
| Ferramenta chamada de fato no ciclo de raciocínio (sucesso e caso anti-BOLA) | [`pentest/evidencias_agente/demo_buscar_prediction.txt`](pentest/evidencias_agente/demo_buscar_prediction.txt) |
| Pentest adversarial completo (SQLi, NoSQL/GraphQL, XSS, mass assignment, evasão de rate limit) | [`pentest/relatorio-final.md`](pentest/relatorio-final.md) |
| Análise do relatório do colega sobre esta API | **Pendente** — não recebemos o relatório do grupo adversário a tempo desta entrega; será incorporado assim que disponível. |

Execução local do agente: as demos usam a chave de API configurada em `fastapi/.env` (`OPENAI_API_KEY`,
`AGENT_MODEL`) apontando para um provedor compatível com a API de chat da OpenAI (neste caso, DeepSeek,
via `base_url` customizado em `agent.py`); troque pela sua própria chave para reproduzir.

## Limitações conhecidas

- **A rota `/predict` ainda é um stub.** Devolve sempre `Technical issue` com `model_version: stub-0.0.0`. O modelo entra no TP4.
- **O dataset é sintético e os rótulos parecem independentes do texto.** Os testes da seção 1.8 do notebook não encontram associação entre `Ticket Type` e qualquer outra variável. É possível que o classificador não supere a baseline de 20,7%.
- **Decisões de ambiente local.** `SECRET_KEY` tem valor padrão em `config.py` (em produção deve vir da variável de ambiente), o token não tem revogação e as senhas de exemplo estão documentadas. Detalhes em [`docs/seguranca.md`](docs/seguranca.md).
