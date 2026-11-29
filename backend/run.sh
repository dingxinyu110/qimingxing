#!/bin/bash
# 小老师 · 一键启动
# 用法：
#   export DEEPSEEK_API_KEY=sk-xxxx
#   ./run.sh
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
exec "$ROOT/run.sh"
