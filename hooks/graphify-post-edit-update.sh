#!/usr/bin/env bash
# PostToolUse (Write|Edit|MultiEdit): Java 业务代码改完后 debounce 触发 graphify 增量更新
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")
[[ -z "$FILE" ]] && exit 0

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

# shellcheck disable=SC1091
source "${SCRIPT_DIR}/graphify-env.sh"

case "$FILE" in
  */src/main/java/*.java) ;;
  *) exit 0 ;;
esac

[[ -f "${GRAPHIFY_OUT}/graph.json" ]] || exit 0

STAMP="${GRAPHIFY_OUT}/.last_update"
DEBOUNCE_SEC=45
NOW=$(date +%s)

if [[ -f "$STAMP" ]]; then
  LAST=$(cat "$STAMP" 2>/dev/null || echo 0)
  if (( NOW - LAST < DEBOUNCE_SEC )); then
    echo "[graphify] 图谱更新已排队（${DEBOUNCE_SEC}s 内合并），commit 后 git hook 也会同步。"
    exit 0
  fi
fi

BIN="${PWD}/.claude/bin/graphify"
[[ -x "$BIN" ]] || BIN="$(command -v graphify 2>/dev/null || true)"
[[ -n "$BIN" ]] || exit 0

# 后台增量更新，不阻塞当前工具
(
  export GRAPHIFY_SKIP_HOOK=1
  "$BIN" update . >/dev/null 2>&1 && date +%s >"$STAMP" || true
) &

echo "[graphify] 已在后台触发图谱增量更新（AST，无 API 费用）。下次 query/path 将反映本次改动。"
