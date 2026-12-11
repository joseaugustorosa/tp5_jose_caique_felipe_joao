# Execução

> **LEMBRE-SE DE INICIALIZAR AS VARIAVEIS DE AMBIENTE em `/fastapi/.env` e `/tests/.env`. Arquivos `.env.example` podem ser encontrados nos diretorios para servir como base.**

## Banco de dados

De dentro de `fastapi/`:

```bash
python sqlite_database.py            # cria o schema e faz a população inicial; pode rodar mais de uma vez
python sqlite_database.py --reset    # apaga e recria o banco do zero
python sqlite_populate.py            # só popula: insere o que ainda não existe
```

Se `database.db` não existir, a API recusa a subida com uma mensagem indicando o comando acima.

## API

O `main.py` fica na raiz de `fastapi/`, então o servidor sobe **de dentro dessa pasta**:

```bash
cd fastapi
uvicorn main:app --reload
```

- Aplicação: `http://127.0.0.1:8000`
- Documentação interativa (Swagger UI): `http://127.0.0.1:8000/docs`

Não execute `uvicorn fastapi.main:app` a partir da raiz do projeto: o diretório `fastapi/` tem o mesmo nome da biblioteca e o Python tentaria importar a pasta no lugar do pacote.

## Testes

Na raiz do repositório:

```bash
pytest tests/ -v
```

Cada execução cria um banco novo em pasta temporária com o mesmo seed do `database.db`, que não é alterado. Os mesmos testes rodam no GitHub Actions a cada push (`.github/workflows/tests.yml`).

## Scan do OWASP ZAP

Com o Docker em execução, na raiz do repositório:

```bash
bash zap/run_zap_scan.sh
```

O script sobe a API em um container, roda o scan passivo e grava os relatórios em `zap/`. Detalhes em [`zap/scan_passivo_zap_TP3.md`](../zap/scan_passivo_zap_TP3.md).

## Notebook

```bash
jupyter nbconvert --to notebook --execute --inplace eda/eda_tp3.ipynb
```

Ou abra no VS Code, escolha o kernel do `.venv` e execute **Run All**. O notebook faz uma única operação de I/O (a leitura do CSV) e nunca escreve em disco. A limpeza opera sobre uma cópia em memória, então o CSV original não muda.

## Agente Openai
Antes de executar o agente, garanta que a API está rodando. Então, em um novo terminal, execute:
```sh
cd fastapi
python agent.py
```