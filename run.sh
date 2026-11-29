#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
if [ ! -x "$ROOT/.venv/bin/python" ]; then
  echo "首次运行，自动安装依赖..."
  "$ROOT/setup.sh"
fi
[ -f "$ROOT/.env" ] && set -a && . "$ROOT/.env" && set +a
exec "$ROOT/.venv/bin/python" "$ROOT/backend/gateway.py"
