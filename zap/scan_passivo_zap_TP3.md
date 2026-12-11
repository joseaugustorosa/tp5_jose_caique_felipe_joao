# Scan passivo OWASP ZAP (TP3)

Auditoria final de segurança da API FastAPI com o OWASP ZAP em modo passivo.

## Como o scan foi executado

| Item | Valor |
|---|---|
| Ferramenta | OWASP ZAP 2.17.0 (imagem Docker `zaproxy/zap-stable`), Automation Framework |
| Tipo | Somente scan passivo. Nenhuma regra ativa foi executada |
| Alvo | API em execução com `uvicorn main:app` dentro de um container `python:3.13-slim`, na mesma rede Docker do ZAP |
| Cobertura | Importação do `/openapi.json` (6 operações), requisições explícitas a `/docs`, `/redoc`, `/docs/oauth2-redirect`, `/health`, login válido em `/auth/token`, `/predict`, `/predictions` e `/predictions/1`, e spider a partir de `/docs` |
| Autenticação | Um JWT válido do usuário `analista` foi injetado em todas as requisições, para que as respostas autenticadas também fossem analisadas |
| Plano e script | [`zap_plan.yaml`](zap_plan.yaml) e [`run_zap_scan.sh`](run_zap_scan.sh) |

Para reproduzir, com o Docker em execução, na raiz do repositório:

```bash
bash zap/run_zap_scan.sh                                 # código atual -> zap/relatorio_zap_TP3.*
bash zap/run_zap_scan.sh <copia_da_api_do_TP2> zap/antes # linha de base -> zap/antes/
```

A linha de base ("antes") foi gerada contra uma cópia da pasta `fastapi/` do commit `a330af9` (entrega do TP2).

## Resultado

| Severidade | Antes (código do TP2) | Depois (TP3) |
|---|---|---|
| High | 0 | 0 |
| Medium | 4 | **0** |
| Low | 1 | 0 |
| Informational | 2 | 2 |

Relatórios exportados pelo ZAP:

- Final: [`relatorio_zap_TP3.html`](relatorio_zap_TP3.html), [`relatorio_zap_TP3.md`](relatorio_zap_TP3.md) e [`relatorio_zap_TP3.json`](relatorio_zap_TP3.json).
- Antes das correções: [`antes/relatorio_zap_TP3.html`](antes/relatorio_zap_TP3.html) e demais formatos na mesma pasta.

Todos os findings Medium vinham das páginas de documentação (`/docs`, `/redoc` e `/docs/oauth2-redirect`). As respostas JSON da API já tinham uma CSP restritiva desde o TP2 e não geraram alertas Medium ou High.

## Findings Medium e High

No código-fonte, cada correção está marcada com um comentário que começa por `ZAP TP3`.

### 1. CSP: script-src unsafe-inline

| Item | Detalhe |
|---|---|
| Severidade | Medium (confiança High). Regra 10055, CWE-693 |
| Onde | `GET /docs`, `GET /docs/oauth2-redirect`, `GET /redoc` |
| Evidência antes | `script-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'` |

**Risco.** Com `'unsafe-inline'`, a CSP deixa de bloquear XSS: qualquer `<script>` injetado na página é executado. Depois do *Authorize*, o Swagger UI guarda o JWT do usuário em memória e faz chamadas autenticadas à API. Um script injetado poderia roubar o token ou chamar `/predict` e `/predictions` em nome da vítima.

**Correção.** A página padrão do FastAPI tinha um `<script>` inline obrigatório. O `/docs` passou a ser servido por [`routes/docs.py`](../fastapi/routes/docs.py), sem nenhum script inline: a inicialização do Swagger UI foi para `/docs/swagger-init.js`, um arquivo servido pela própria API e coberto por `'self'`. A CSP da página ([`security/headers.py`](../fastapi/security/headers.py), `DOCS_CSP`) perdeu o `'unsafe-inline'` e só aceita o arquivo exato do CDN, não o domínio inteiro. As páginas padrão foram desligadas em [`main.py`](../fastapi/main.py) (`docs_url=None`).

**Evidência.** CSP atual: `script-src 'self' https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.36.0/swagger-ui-bundle.js`. O alerta não aparece no relatório final. Testes `test_docs_esta_disponivel_e_sem_unsafe_inline` e `test_docs_nao_tem_script_nem_estilo_inline` em [`tests/test_docs_e_correcoes_zap.py`](../tests/test_docs_e_correcoes_zap.py). A página foi aberta em navegador headless com a nova política: renderizou normalmente e o console não registrou violação de CSP ([`evidencias/docs_csp_estrita.png`](evidencias/docs_csp_estrita.png)).

### 2. CSP: style-src unsafe-inline

| Item | Detalhe |
|---|---|
| Severidade | Medium (confiança High). Regra 10055, CWE-693 |
| Onde | `GET /docs`, `GET /docs/oauth2-redirect`, `GET /redoc` |
| Evidência antes | `style-src 'self' https://cdn.jsdelivr.net https://fonts.googleapis.com 'unsafe-inline'` |

**Risco.** Estilo inline liberado permite injeção de CSS. Com ele, um atacante consegue sobrepor elementos da interface (esconder avisos, simular campos do formulário de login) e vazar dados da página com seletores de atributo que carregam URLs externas.

**Correção.** O HTML do `/docs` não tem `<style>` nem atributo `style`. A diretiva virou `style-src https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.36.0/swagger-ui.css`, só o arquivo do Swagger UI. Os estilos que o Swagger UI aplica via JavaScript (CSSOM) não são afetados pela CSP, por isso a página continua funcional.

**Evidência.** Alerta ausente no relatório final. Testes `test_docs_esta_disponivel_e_sem_unsafe_inline` e `test_csp_da_docs_restringe_cdn_ao_arquivo_exato`.

### 3. CSP: Failure to Define Directive with No Fallback

| Item | Detalhe |
|---|---|
| Severidade | Medium (confiança High). Regra 10055, CWE-693 |
| Onde | `GET /docs`, `GET /docs/oauth2-redirect`, `GET /redoc` |
| Evidência antes | "The directive(s): form-action is/are among the directives that do not fallback to default-src." |

**Risco.** `form-action` e `base-uri` não herdam de `default-src`. Sem elas, um formulário injetado na página poderia enviar dados (por exemplo, usuário e senha digitados no *Authorize*) para um domínio externo, e uma tag `<base>` injetada poderia redirecionar caminhos relativos, como o script `/docs/swagger-init.js`, para um servidor do atacante.

**Correção.** `form-action 'self'` e `base-uri 'none'` na CSP do `/docs`. Nas respostas JSON da API, `form-action 'none'` e `base-uri 'none'`, para manter a mesma regra em todas as respostas ([`security/headers.py`](../fastapi/security/headers.py)).

**Evidência.** Alerta ausente no relatório final. Teste `test_csp_define_diretivas_sem_fallback`, que verifica `form-action`, `base-uri` e `frame-ancestors` em `/docs`, `/health` e `/openapi.json`.

### 4. Sub Resource Integrity Attribute Missing

| Item | Detalhe |
|---|---|
| Severidade | Medium (confiança High). Regra 90003, CWE-345 |
| Onde | `GET /docs` (`swagger-ui-bundle.js` e `swagger-ui.css`) e `GET /redoc` (`redoc.standalone.js` e CSS do Google Fonts) |
| Evidência antes | `<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>` |

**Risco.** A página executava JavaScript de um CDN de terceiros em versão flutuante (`@5`, `@next`). Se o CDN ou o pacote npm fosse comprometido (ataque de cadeia de suprimentos), ou se uma nova versão fosse publicada, o navegador executaria o que chegasse, com acesso ao token do usuário.

**Correção.** Versão fixa (`swagger-ui-dist@5.36.0`) e atributos `integrity` (hash SHA-384 do arquivo) e `crossorigin="anonymous"` em cada recurso externo ([`config.py`](../fastapi/config.py), `SWAGGER_UI_*`, e [`routes/docs.py`](../fastapi/routes/docs.py)). Se o conteúdo entregue pelo CDN mudar, o navegador recusa o arquivo. O `/redoc` foi desligado: ele dependia de CSS do Google Fonts, que é gerado dinamicamente e não aceita hash fixo.

**Evidência.** Alerta ausente no relatório final. Testes `test_recurso_do_cdn_tem_versao_fixa_e_integrity` e `test_todo_recurso_externo_da_docs_tem_integrity`. O navegador carregou os dois arquivos com os hashes configurados (a página renderizou; um hash errado bloquearia o carregamento).

## Findings Low e Informational

Não exigem correção pelo enunciado, mas foram analisados.

| Finding | Severidade | Situação |
|---|---|---|
| Cross-Domain JavaScript Source File Inclusion | Low | Deixou de aparecer. O script ainda vem do CDN, mas agora tem `integrity`: o navegador só o executa se o hash bater. O `/redoc`, que também incluía script externo, foi desligado |
| Authentication Request Identified | Informational | Esperado. O ZAP reconheceu `POST /auth/token` como requisição de login. Não é vulnerabilidade |
| Modern Web Application | Informational | Esperado. O `/docs` monta a interface com JavaScript (Swagger UI). O ZAP apenas sugere usar o spider AJAX |

## Alterações no código

| Arquivo | Alteração |
|---|---|
| `fastapi/routes/docs.py` (novo) | Página `/docs` sem script inline, com SRI, e rota `/docs/swagger-init.js` |
| `fastapi/security/headers.py` | CSP do `/docs` sem `'unsafe-inline'`, CDN restrito ao arquivo exato, `form-action` e `base-uri` nas duas políticas |
| `fastapi/config.py` | Versão fixa do Swagger UI e hashes SRI |
| `fastapi/main.py` | Páginas padrão do FastAPI desligadas (`docs_url`, `redoc_url`, `swagger_ui_oauth2_redirect_url`) |
| `tests/test_docs_e_correcoes_zap.py` (novo) | Testes de regressão das correções, executados no CI |

Uma alteração extra, fora dos findings: a resposta de `POST /auth/token` passou a enviar `Cache-Control: no-store`, para o token não ficar em cache de navegador ou proxy (RFC 6749, seção 5.1).
