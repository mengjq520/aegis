#!/usr/bin/env bash
# UserPromptSubmit：raw trace + graphify 自动检索。
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/_lib.sh"

leaf="${1:-}"
[[ "$leaf" == *.sh ]] && leaf="${leaf%.sh}"
shift || true

if [[ -n "${CLAUDE_HOOK_INPUT:-}" ]]; then
  payload="${CLAUDE_HOOK_INPUT}"
elif [[ -z "$leaf" && ! -t 0 ]]; then
  payload="$(cat || true)"
  export CLAUDE_HOOK_INPUT="$payload"
else
  payload="${CLAUDE_HOOK_INPUT:-}"
fi

run_leaf() {
  local name="$1"
  shift || true
  local err rc=0 out
  err="$(mktemp "${TMPDIR:-/tmp}/aegis-hook-err.XXXXXX")"
  set +e
  out="$(printf '%s' "$payload" | bash "$0" "$name" "$@" 2>"$err")"
  rc=$?
  set -e
  if [[ -s "$err" ]]; then
    cat "$err" >&2
  fi
  rm -f "$err"
  if [[ "$rc" -eq 2 ]]; then
    exit 2
  fi
  [[ -n "$out" ]] || return 0
  if printf '%s' "$out" | grep -q '"permissionDecision":"deny"'; then
    printf '%s' "$out"
    exit 0
  fi
  if [[ "$out" == \{* ]]; then
    last_json="$out"
    return 0
  fi
  printf '%s\n' "$out"
}

last_json=""

case "$leaf" in

  user-prompt-trace-capture)
# UserPromptSubmit: append user prompts into immutable raw traces.


ROOT="${CLAUDE_PROJECT_DIR:-}"
if [[ -z "$ROOT" ]]; then
  ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
fi
FRAMEWORK_DIR="$(aegis_framework_dir "$ROOT")"
RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
TRACE_SCRIPT="$FRAMEWORK_DIR/workflows/scripts/aegis_trace.py"

[[ -f "$TRACE_SCRIPT" ]] || exit 0

python3 "$TRACE_SCRIPT" append-hook --runs-dir "$RUN_DIR" || true
exit 0
    ;;

  graphify-user-prompt)
# UserPromptSubmit: 每次用户提问时自动 graphify query，无需手动 /graphify


INPUT=$(cat)
PROMPT=$(echo "$INPUT" | json_get "prompt")
[[ -z "$PROMPT" ]] && exit 0

ROOT="${CLAUDE_PROJECT_DIR:-}"
if [[ -z "$ROOT" ]]; then
  ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
fi
cd "$ROOT" 2>/dev/null || true

aegis_load_graphify_env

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

BIN="$(aegis_graphify_bin || true)"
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
${QUERY_OUT:-（未命中，可试 graphify path \"A\" \"B\" 或 explain \"类名\"）}"

if [[ -n "$EXTRA" ]]; then
  MSG="${MSG}

--- graphify explain ---
${EXTRA}"
fi

json_context "$MSG" "UserPromptSubmit"
exit 0
    ;;

  "")
    run_leaf user-prompt-trace-capture
    run_leaf graphify-user-prompt
    if [[ -n "$last_json" ]]; then
      printf '%s' "$last_json"
    fi
    ;;
esac

