#!/usr/bin/env bash
# Sobe a API em um container e executa o scan passivo do OWASP ZAP contra ela.
#
# Uso (na raiz do repositorio, com o Docker em execucao):
#   bash zap/run_zap_scan.sh                       # escaneia fastapi/ e grava os relatorios em zap/
#   bash zap/run_zap_scan.sh <dir_api> <dir_saida> # escaneia outra copia da API (ex.: versao anterior)
#
# A API e o ZAP ficam na mesma rede Docker, entao nenhuma porta e exposta na maquina.
# O banco usado e uma copia de database.db dentro do container; o arquivo do repositorio nao muda.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API_DIR="$(cd "${1:-$ROOT/fastapi}" && pwd)"
OUT_DIR="${2:-$ROOT/zap}"
mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd)"

NET=tp3-zap-net
API=tp3-api
TARGET="http://$API:8000"

# No Git Bash (Windows) o Docker precisa de caminhos nativos e sem conversao automatica.
export MSYS_NO_PATHCONV=1
host_path() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else echo "$1"; fi; }

cleanup() { docker rm -f "$API" >/dev/null 2>&1 || true; }
trap cleanup EXIT

docker network create "$NET" >/dev/null 2>&1 || true
cleanup
docker run -d --name "$API" --network "$NET" \
  -v "$(host_path "$API_DIR"):/src:ro" \
  -e DATABASE_PATH=/tmp/database.db \
  python:3.13-slim sh -c "cp -r /src /app && cp /app/database.db /tmp/database.db && cd /app \
    && pip install -q --disable-pip-version-check --root-user-action=ignore -r requirements.txt \
    && uvicorn main:app --host 0.0.0.0 --port 8000" >/dev/null

echo "Aguardando a API subir..."
for _ in $(seq 1 90); do
  if docker exec "$API" python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" >/dev/null 2>&1; then
    break
  fi
  sleep 2
done
docker exec "$API" python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8000/health').read().decode())"

# Token do usuario analista, emitido pela propria API (mesma chave e algoritmo do login).
TOKEN="$(docker exec -w /app "$API" python -c "from security.auth import create_access_token; print(create_access_token('analista')[0])")"

docker run --rm --network "$NET" \
  -v "$(host_path "$ROOT/zap"):/zap/wrk:ro" \
  -v "$(host_path "$OUT_DIR"):/zap/out:rw" \
  -e ZAP_TARGET="$TARGET" \
  -e ZAP_AUTH_TOKEN="$TOKEN" \
  zaproxy/zap-stable zap.sh -cmd -autorun /zap/wrk/zap_plan.yaml

echo "Relatorios gravados em $OUT_DIR"
