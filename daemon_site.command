#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
open 'http://127.0.0.1:8080/' || true
exec "$ROOT/run.sh"
