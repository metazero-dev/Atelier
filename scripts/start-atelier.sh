#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LLAMA_BIN="$(find "$ROOT_DIR/storage/llama-cpp" -maxdepth 3 -name llama-server -type f 2>/dev/null | head -n 1 || true)"

if [[ -n "$LLAMA_BIN" ]]; then
  LLAMA_DIR="$(dirname "$LLAMA_BIN")"
  echo "Starting llama-server (router mode) on 127.0.0.1:8081..."
  LD_LIBRARY_PATH="$LLAMA_DIR:${LD_LIBRARY_PATH:-}" "$LLAMA_BIN" \
    --host 127.0.0.1 \
    --port 8081 \
    --models-dir "$ROOT_DIR/storage/models" \
    --ctx-size 8192 \
    --jinja \
    --reasoning-budget 0 \
    > "$ROOT_DIR/storage/llama-server.log" 2>&1 &
  LLAMA_PID=$!
else
  echo "Warning: llama-server binary not found under storage/llama-cpp; orchestrator will run in fallback mode."
  LLAMA_PID=""
fi

echo "Starting Atelier FastAPI backend on 0.0.0.0:8000..."
PYTHONPATH="$ROOT_DIR/backend" "$ROOT_DIR/backend/.venv/bin/uvicorn" app.main:app \
  --host 0.0.0.0 --port 8000 \
  > "$ROOT_DIR/storage/backend.log" 2>&1 &
BACKEND_PID=$!

echo "Starting Atelier Next.js frontend on 0.0.0.0:3000..."
npm --prefix "$ROOT_DIR/frontend" run start \
  > "$ROOT_DIR/storage/frontend.log" 2>&1 &
FRONTEND_PID=$!

LAN_IP="$(hostname -I | awk '{print $1}')"
if command -v avahi-publish >/dev/null 2>&1 && [[ -n "$LAN_IP" ]]; then
  echo "Publishing atelier.local -> $LAN_IP via Avahi mDNS..."
  avahi-publish -a -R atelier.local "$LAN_IP" \
    > "$ROOT_DIR/storage/avahi.log" 2>&1 &
  AVAHI_PID=$!
else
  AVAHI_PID=""
fi

cleanup() {
  echo "Stopping Atelier..."
  kill $FRONTEND_PID $BACKEND_PID ${LLAMA_PID:+$LLAMA_PID} ${AVAHI_PID:+$AVAHI_PID} 2>/dev/null || true
}
trap cleanup INT TERM

echo "Atelier is running:"
echo "  Studio UI : http://127.0.0.1:3000 (or http://atelier.local via Caddy)"
echo "  Backend   : http://127.0.0.1:8000/api/health"
echo "  LLM Server: http://127.0.0.1:8081"
wait
