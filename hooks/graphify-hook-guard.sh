#!/usr/bin/env bash
# PreToolUse: graphify 优先 — Read/Glob/Grep/Bash 搜索前注入强制提示
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

# shellcheck disable=SC1091
source "${SCRIPT_DIR}/graphify-env.sh"

MODE="${1:-read}"
INPUT="$(cat)"

[[ -f "${GRAPHIFY_OUT}/graph.json" ]] || exit 0

NUDGE_READ='MANDATORY: .claude/graphify/graph.json 已存在。禁止直接 Read/Glob 探索代码库。必须先执行 `.claude/bin/graphify query "<问题>"`（或 explain/path）。图谱已 orient 后，才允许 Read 具体行号。子 agent 同样遵守。'

NUDGE_SEARCH='MANDATORY: .claude/graphify/graph.json 已存在。禁止直接 Grep/rg/find。必须先执行 `.claude/bin/graphify query "<问题>"`。仅在图谱不足时再用 Grep 验证具体行。'

emit_nudge() {
  local text="$1"
  local event="${2:-PreToolUse}"
  json_context "$text" "$event"
}

case "$MODE" in
  read)
    FP=$(echo "$INPUT" | json_get "file_path")
    [[ -z "$FP" ]] && FP=$(echo "$INPUT" | json_get "path")
    PAT=$(echo "$INPUT" | json_get "pattern")
    TARGET="${FP}${PAT}"
    TARGET_LOWER=$(echo "$TARGET" | tr '[:upper:]' '[:lower:]')
    # 跳过图谱目录自身
    if echo "$TARGET_LOWER" | grep -qE '(^|/)\.claude/graphify/|graphify-out/'; then
      exit 0
    fi
    # 源码扩展名才拦截
    if echo "$TARGET_LOWER" | grep -qE '\.(java|kt|scala|xml|gradle|properties|yml|yaml|sql)$'; then
      emit_nudge "$NUDGE_READ"
      exit 0
    fi
    ;;
  grep)
    emit_nudge "$NUDGE_SEARCH"
    exit 0
    ;;
  search)
    CMD=$(echo "$INPUT" | json_get "command")
    if echo "$CMD" | grep -qE '(grep|ripgrep|rg |find |fd |ack |ag )'; then
      emit_nudge "$NUDGE_SEARCH"
    fi
    ;;
esac

exit 0
