#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
LOG="$ROOT/site.log"
if [ ! -x "$ROOT/.venv/bin/python" ]; then
  "$ROOT/setup.sh" >> "$LOG" 2>&1
fi
[ -f "$ROOT/.env" ] && set -a && . "$ROOT/.env" && set +a
if lsof -nP -iTCP:8080 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "端口 8080 已被进程占用，可能仍是旧代码。请先停止该进程，再运行此脚本。"
  lsof -nP -iTCP:8080 -sTCP:LISTEN || true
  exit 1
else
  nohup "$ROOT/.venv/bin/python" "$ROOT/backend/gateway.py" >> "$LOG" 2>&1 &
  echo $! > "$ROOT/site.pid"
  for i in $(seq 1 30); do
    curl -fsS http://127.0.0.1:8080/api/gateway/health >/dev/null 2>&1 && break
    sleep 1
  done
fi
if ! curl -fsS http://127.0.0.1:8080/api/gateway/health >/dev/null 2>&1; then
  echo "网站启动失败，请查看 $LOG"
  exit 1
fi
open 'http://127.0.0.1:8080/'
