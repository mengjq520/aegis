#!/usr/bin/env bash
# UserPromptSubmit: 每次用户提问时自动 graphify query，无需手动 /graphify
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

INPUT=$(cat)
PROMPT=$(echo "$INPUT" | json_get "prompt")
[[ -z "$PROMPT" ]] && exit 0

ROOT="${CLAUDE_PROJECT_DIR:-}"
if [[ -z "$ROOT" ]]; then
  ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
fi
cd "$ROOT" 2>/dev/null || true

# shellcheck disable=SC1091
source "${SCRIPT_DIR}/graphify-env.sh"

[[ -f "${GRAPHIFY_OUT}/graph.json" ]] || exit 0

# Slash 命令走各自 workflow，不自动 query（避免干扰 /do-task 等）
if [[ "$PROMPT" =~ ^/[A-Za-z] ]]; then
  exit 0
fi

# 跳过极短确认语
TRIMMED="$(echo "$PROMPT" | tr -d '[:space:]')"
if [[ ${#TRIMMED} -lt 6 ]]; then
  exit 0
fi
if echo "$TRIMMED" | grep -qiE '^(ok|yes|y|go|确认|同意|继续|好的|可以|行)$'; then
  exit 0
fi

BIN="${PWD}/.claude/bin/graphify"
[[ -x "$BIN" ]] || BIN="$(command -v graphify 2>/dev/null || true)"
[[ -n "$BIN" ]] || exit 0

# 自动检索（超时 18s，控制 UserPromptSubmit 总时长）
QUERY_OUT=""
if command -v timeout >/dev/null 2>&1; then
  QUERY_OUT=$(timeout 18 "$BIN" query "$PROMPT" --budget 2000 2>/dev/null) || true
else
  QUERY_OUT=$("$BIN" query "$PROMPT" --budget 2000 2>/dev/null) || true
fi

# 从问题中提取 PascalCase 类名，补充 explain
EXTRA=""
if echo "$PROMPT" | grep -qE '[A-Z][a-zA-Z0-9]{2,}'; then
  CLASS=$(echo "$PROMPT" | grep -oE '[A-Z][a-zA-Z0-9]{2,}' | head -1)
  if [[ -n "$CLASS" ]]; then
    if command -v timeout >/dev/null 2>&1; then
      EXTRA=$(timeout 8 "$BIN" explain "$CLASS" 2>/dev/null | head -25) || true
    else
      EXTRA=$("$BIN" explain "$CLASS" 2>/dev/null | head -25) || true
    fi
  fi
fi

MSG="[graphify 自动检索 — 已执行，无需 /graphify]

**硬规则**：回答本问题前必须基于下方图谱结果。禁止跳过图谱直接 Grep/Read 全库。
仅当需要改具体行号时，才 Read 单个文件。

用户问题: ${PROMPT}

--- graphify query ---
${QUERY_OUT:-（未命中，可试 .claude/bin/graphify path \"A\" \"B\" 或 explain \"类名\"）}"

if [[ -n "$EXTRA" ]]; then
  MSG="${MSG}

--- graphify explain ---
${EXTRA}"
fi

json_context "$MSG" "UserPromptSubmit"
exit 0
