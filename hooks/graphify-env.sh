#!/usr/bin/env bash
# 统一 graphify 输出目录为 .claude/graphify（去掉默认 graphify-out 命名）
set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

if [[ -f .claude/graphify.env ]]; then
  # shellcheck disable=SC1091
  set -a
  source .claude/graphify.env
  set +a
fi

export GRAPHIFY_OUT="${GRAPHIFY_OUT:-.claude/graphify}"
