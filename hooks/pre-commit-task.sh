#!/bin/bash
set -euo pipefail

INPUT=$(cat)
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // empty')

if ! echo "$COMMAND" | grep -qE '^git commit'; then
  exit 0
fi

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
RUN_DIR="$ROOT/.aegis/runs"
shopt -s nullglob
records=("$RUN_DIR"/*.md)
shopt -u nullglob

if [[ ${#records[@]} -eq 0 ]]; then
  exit 0
fi

for record in "${records[@]}"; do
  if grep -qE '回填任务单 \| done|是否已回填：是' "$record"; then
    exit 0
  fi
done

echo '{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "当前任务运行记录显示任务单尚未回填。请先执行 update-task-info skill 完成任务单回填，并在 .aegis/runs/<task_id>.md 中标记后再提交代码。"
  }
}'
exit 0
