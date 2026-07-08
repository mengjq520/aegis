#!/usr/bin/env bash
# PreToolUse (Write|Edit): 改业务代码前自动注入 graphify 图谱上下文
set -euo pipefail

INPUT=$(cat)
FILE=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')
[[ -z "$FILE" ]] && exit 0

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

# shellcheck disable=SC1091
source .claude/hooks/graphify-env.sh

# 仅 Java 业务源码
case "$FILE" in
  */src/main/java/*.java) ;;
  *) exit 0 ;;
esac

[[ -f "${GRAPHIFY_OUT}/graph.json" ]] || exit 0

CLASS="$(basename "$FILE" .java)"
BIN="${PWD}/.claude/bin/graphify"
[[ -x "$BIN" ]] || BIN="$(command -v graphify 2>/dev/null || true)"
[[ -n "$BIN" ]] || exit 0

# explain 超时 12s，避免阻塞编辑
GRAPH_CTX=""
if command -v timeout >/dev/null 2>&1; then
  GRAPH_CTX=$(timeout 12 "$BIN" explain "$CLASS" 2>/dev/null | head -60) || true
else
  GRAPH_CTX=$("$BIN" explain "$CLASS" 2>/dev/null | head -60) || true
fi

[[ -n "$GRAPH_CTX" ]] || exit 0

MSG="[graphify 自动上下文] 即将修改 ${CLASS}.java。修改前先参考图谱：

${GRAPH_CTX}

规则：若还需查调用链，用 .claude/bin/graphify query/path；改完后图谱会自动增量更新。"

jq -n --arg ctx "$MSG" '{
  hookSpecificOutput: {
    hookEventName: "PreToolUse",
    additionalContext: $ctx
  }
}'
exit 0
