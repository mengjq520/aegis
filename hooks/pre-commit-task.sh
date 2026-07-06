#!/bin/bash
set -euo pipefail

INPUT=$(cat)
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // empty')

if ! echo "$COMMAND" | grep -qE '(^git commit|git-commit\.sh)'; then
  exit 0
fi

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
if [[ -d "$ROOT/.claude" ]]; then
  FRAMEWORK_DIR="$ROOT/.claude"
else
  FRAMEWORK_DIR="$ROOT"
fi

RUN_DIR="$FRAMEWORK_DIR/.aegis/runs"
shopt -s nullglob
records=("$RUN_DIR"/*.md)
shopt -u nullglob

if [[ ${#records[@]} -eq 0 ]]; then
  exit 0
fi

selected_record=""
for record in "${records[@]}"; do
  if grep -qE '\| in-progress|状态：in-progress' "$record" 2>/dev/null; then
    selected_record="$record"
    break
  fi
done

if [[ -z "$selected_record" ]]; then
  selected_record="$(ls -t "$RUN_DIR"/*.md 2>/dev/null | head -1 || true)"
fi

[[ -z "$selected_record" ]] && exit 0

missing=()
grep -qE '用户确认计划 \| done|开发计划确认.*(已确认|确认)|问题确认.*(已确认|done)' "$selected_record" || missing+=("计划确认")
grep -qE '验证和 sensors \| done|验证结果 \| done|验证结果.*(通过|已完成|done)' "$selected_record" || missing+=("验证结果")
grep -qE '专家审查 \| done|代码审查 \| done|审查结果.*(通过|已完成|done)' "$selected_record" || missing+=("审查结果")
grep -qE '回填任务单 \| done|是否已回填：是|回填任务单 \| skipped.*无关联任务单' "$selected_record" || missing+=("任务单回填")

if [[ ${#missing[@]} -eq 0 ]]; then
  exit 0
fi

missing_text=$(IFS='、'; echo "${missing[*]}")
record_name=$(basename "$selected_record")

echo '{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "当前任务运行记录 '"$record_name"' 尚未完成以下提交闸门：'"$missing_text"'。请先完成验证、审查和 update-task-info 回填，并在 .aegis/runs/<task_id>.md 中标记后再提交代码。"
  }
}'
exit 0
