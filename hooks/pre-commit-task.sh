#!/usr/bin/env bash
# PreToolUse (Bash): block git commit until run-record gates + evidence are satisfied.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

INPUT=$(cat)
COMMAND=$(echo "$INPUT" | json_get "command")

if ! echo "$COMMAND" | grep -qE '(^git commit|git-commit\.sh)'; then
  exit 0
fi

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
if [[ -d "$ROOT/.claude/.aegis/runs" || -d "$ROOT/.claude/workflows" ]]; then
  FRAMEWORK_DIR="$ROOT/.claude"
elif [[ -d "$ROOT/.aegis" || -d "$ROOT/workflows" ]]; then
  FRAMEWORK_DIR="$ROOT"
elif [[ -d "$ROOT/.claude" ]]; then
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
  if grep -qE '\| in-progress|状态：in-progress|当前阶段[[:space:]]*\|[[:space:]]*in-progress' "$record" 2>/dev/null; then
    selected_record="$record"
    break
  fi
done

if [[ -z "$selected_record" ]]; then
  # shellcheck disable=SC2012
  selected_record="$(ls -t "$RUN_DIR"/*.md 2>/dev/null | head -1 || true)"
fi

[[ -z "$selected_record" ]] && exit 0

missing=()

grep -qE '用户确认计划 \| done|开发计划确认.*(已确认|确认)|问题确认.*(已确认|done)' "$selected_record" \
  || missing+=("计划确认")
grep -qE 'Pattern 选用确认 \| done|问题确认.*(已确认|done)' "$selected_record" \
  || missing+=("Pattern选用")
grep -qE '验证和 sensors \| done|验证结果 \| done|验证结果.*(通过|已完成|done)' "$selected_record" \
  || missing+=("验证结果")
grep -qE '专家审查 \| done|代码审查 \| done|审查结果.*(通过|已完成|done)' "$selected_record" \
  || missing+=("审查结果")
grep -qE '回填任务单 \| done|是否已回填：是|回填任务单 \| skipped.*无关联任务单' "$selected_record" \
  || missing+=("任务单回填")

# --- 验证证据：验证记录表有实操行，或 verification_skipped=yes 且有原因 ---
verify_evidence=false
verify_section=$(awk '/^## 验证记录/{p=1;next} /^## /{if(p) exit} p' "$selected_record" 2>/dev/null || true)
if echo "$verify_section" \
  | grep -vE '命令/方式|^[[:space:]]*$|^\|[[:space:]:|-]+\|' \
  | grep -qE '^\|[[:space:]]*[^|[:space:]][^|]*\|[[:space:]]*[^|[:space:]]'; then
  verify_evidence=true
fi

if grep -qE '\|[[:space:]]*verification_skipped[[:space:]]*\|[[:space:]]*yes[[:space:]]*\|' "$selected_record"; then
  if grep -qE '\|[[:space:]]*verification_skipped[[:space:]]*\|[[:space:]]*yes[[:space:]]*\|[[:space:]]*[^[:space:]|]' "$selected_record" \
    || grep -qE '验证跳过原因：[[:space:]]*\S' "$selected_record"; then
    verify_evidence=true
  else
    missing+=("验证跳过原因")
  fi
fi

if [[ "$verify_evidence" != true ]]; then
  if grep -qE '验证和 sensors \| done|验证结果 \| done|验证结果.*(通过|已完成|done)' "$selected_record"; then
    missing+=("验证证据")
  fi
fi

# --- P0：p0_count>0 必须有放行确认 ---
p0_count=0
p0_line=$(grep -E '\|[[:space:]]*p0_count[[:space:]]*\|' "$selected_record" 2>/dev/null | head -1 || true)
if [[ -n "$p0_line" ]]; then
  p0_count=$(echo "$p0_line" | awk -F'|' '{gsub(/[[:space:]]/,"",$3); print $3}' | grep -Eo '^[0-9]+' || echo 0)
fi
review_section=$(awk '/^## 审查记录/{p=1;next} /^## /{if(p) exit} p' "$selected_record" 2>/dev/null || true)
if echo "$review_section" \
  | grep -vE '等级|^[[:space:]]*$|^\|[[:space:]:|-]+\|' \
  | grep -qE '^\|[[:space:]]*P0[[:space:]]*\|[[:space:]]*[^|[:space:]]'; then
  if [[ "$p0_count" -eq 0 ]]; then
    p0_count=1
  fi
fi

if [[ "$p0_count" -gt 0 ]]; then
  grep -qE 'P0已确认放行 \| done|P0 已确认放行 \| done' "$selected_record" \
    || missing+=("P0放行确认")
fi

if [[ ${#missing[@]} -eq 0 ]]; then
  exit 0
fi

missing_text=$(printf '%s\n' "${missing[@]}" | awk 'NF && !seen[$0]++' | paste -sd'、' -)
record_name=$(basename "$selected_record")

json_deny "当前任务运行记录 ${record_name} 尚未完成以下提交闸门：${missing_text}。验证须有「验证记录」实操行，或 verification_skipped=yes 且填写原因；若 p0_count>0 须标记「P0已确认放行 | done」。"
exit 0
