#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
VENV_DIR="$BACKEND_DIR/.venv"

API_PORT="${API_PORT:-8000}"
WEB_PORT="${WEB_PORT:-5173}"

echo "=== NexoVecinal AI — Arranque Local ==="

check_port() {
  local port="$1"
  if command -v lsof >/dev/null 2>&1; then
    local pid
    pid=$(lsof -t -i:"$port" -sTCP:LISTEN 2>/dev/null | head -n 1 || true)
    if [ -n "$pid" ]; then
      echo "ERROR: El puerto $port ya está ocupado por PID $pid (kill -9 $pid)." >&2
      exit 1
    fi
  fi
}

check_port "$API_PORT"
check_port "$WEB_PORT"

PYTHON_BIN="python3"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

if [ ! -d "$VENV_DIR" ]; then
  echo "[1/4] Creando entorno virtual en backend/.venv..."
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

if [ -f "$VENV_DIR/bin/python" ]; then
  VENV_PY="$VENV_DIR/bin/python"
else
  VENV_PY="$VENV_DIR/Scripts/python.exe"
fi

echo "[2/4] Verificando dependencias Python..."
if ! "$VENV_PY" -c "import fastapi, uvicorn, sklearn, pandas, joblib" >/dev/null 2>&1; then
  "$VENV_PY" -m pip install -r "$BACKEND_DIR/requirements-ml-local.txt"
fi

if [ ! -f "$BACKEND_DIR/ml/modelo_comunitario.joblib" ]; then
  echo "[3/4] Entrenando modelo predictivo local (2.500 registros)..."
  "$VENV_PY" "$BACKEND_DIR/ml/train_local_model.py"
else
  echo "[3/4] Modelo ML encontrado en backend/ml/modelo_comunitario.joblib."
fi

if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  echo "[4/4] Instalando dependencias del frontend..."
  (cd "$FRONTEND_DIR" && npm install)
else
  echo "[4/4] Dependencias del frontend listas."
fi

cleanup() {
  echo ""
  echo "Deteniendo servidores locales..."
  kill "${BACKEND_PID:-}" "${FRONTEND_PID:-}" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Levantando FastAPI en http://localhost:$API_PORT ..."
(cd "$BACKEND_DIR" && "$VENV_PY" -m uvicorn main:app --host 0.0.0.0 --port "$API_PORT") &
BACKEND_PID=$!

echo "Levantando Vite Frontend en http://localhost:$WEB_PORT ..."
(cd "$FRONTEND_DIR" && VITE_API_URL="http://localhost:$API_PORT" npm run dev -- --port "$WEB_PORT" --host) &
FRONTEND_PID=$!

echo "NexoVecinal AI activo:"
echo "  - Frontend: http://localhost:$WEB_PORT"
echo "  - Backend:  http://localhost:$API_PORT/docs"
wait
