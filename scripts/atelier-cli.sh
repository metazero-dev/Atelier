#!/usr/bin/env bash
set -euo pipefail

SCRIPT_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
ROOT_DIR="$(cd "$(dirname "$SCRIPT_PATH")/.." && pwd)"
CMD="${1:-start}"

stop_atelier() {
  pkill -f "uvicorn app.main:app" 2>/dev/null || true
  pkill -f "next-server" 2>/dev/null || true
  pkill -f "llama-server.*8081" 2>/dev/null || true
  pkill -f "avahi-publish.*atelier.local" 2>/dev/null || true
}

show_status() {
  echo "Atelier Status:"
  curl -sf http://127.0.0.1:8000/api/health >/dev/null 2>&1 \
    && echo "  Backend    : UP (http://127.0.0.1:8000)" \
    || echo "  Backend    : DOWN"
  curl -sf http://127.0.0.1:3000 >/dev/null 2>&1 \
    && echo "  Frontend   : UP (http://127.0.0.1:3000)" \
    || echo "  Frontend   : DOWN"
  curl -sf http://127.0.0.1:8081/v1/models >/dev/null 2>&1 \
    && echo "  llama.cpp  : UP (http://127.0.0.1:8081)" \
    || echo "  llama.cpp  : DOWN"
  curl -sf http://127.0.0.1:8188/system_stats >/dev/null 2>&1 \
    && echo "  ComfyUI    : UP (http://127.0.0.1:8188)" \
    || echo "  ComfyUI    : DOWN"
  curl -sf http://atelier.local >/dev/null 2>&1 \
    && echo "  LAN URL    : UP (http://atelier.local)" \
    || echo "  LAN URL    : DOWN"
}

case "$CMD" in
  start|restart)
    stop_atelier
    sleep 0.5
    exec "$ROOT_DIR/scripts/start-atelier.sh"
    ;;
  stop)
    stop_atelier
    echo "Atelier stopped."
    ;;
  status)
    show_status
    ;;
  build)
    npm --prefix "$ROOT_DIR/frontend" run build
    ;;
  *)
    echo "Usage: atelier [start|stop|restart|status|build]"
    exit 1
    ;;
esac
