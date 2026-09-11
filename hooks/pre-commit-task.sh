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

RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
if [[ ! -d "$RUN_DIR" ]]; then
  exit 0
fi

selected_record=""
if ! selected_record="$(aegis_select_run_record "$RUN_DIR")"; then
  shopt -s nullglob
  record_names=$(printf '%s\n' "$RUN_DIR"/*.md | xargs -n1 basename 2>/dev/null | paste -sd'、' -)
  shopt -u nullglob
  if [[ -n "${AEGIS_TASK_ID:-}" ]]; then
    json_deny "AEGIS_TASK_ID=${AEGIS_TASK_ID} 在 .claude/.aegis/runs/ 下找不到对应运行记录。"
    exit 0
  fi
  json_deny "检测到多条运行记录（${record_names}），且 .active-task 未绑定有效任务。请继续当前任务（会自动写入 .active-task）后再提交，或 export AEGIS_TASK_ID=<任务编号>。"
  exit 0
fi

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

# --- hotfix 必须有变更契约 ---
record_base=$(basename "$selected_record")
if [[ "$record_base" == hotfix-* ]] && ! grep -qE '^## 变更契约' "$selected_record"; then
  missing+=("hotfix变更契约")
fi

# --- AC 覆盖：变更契约中的 AC-n 须出现在计划步骤、验证记录和 AC 覆盖审查 ---
if grep -qE '^## 变更契约' "$selected_record"; then
  contract_section=$(awk '/^## 变更契约/{p=1;next} /^## /{if(p) exit} p' "$selected_record" 2>/dev/null || true)
  ac_ids=$(printf '%s\n' "$contract_section" | grep -oE 'AC-[0-9]+' | sort -u || true)
  docs_section=$(awk '/^## 长期文档回写/{p=1;next} /^## /{if(p) exit} p' "$selected_record" 2>/dev/null || true)
  docs_ok=false
  if printf '%s\n' "$docs_section" | grep -qE '是[[:space:]]*/[[:space:]]*否'; then
    docs_ok=false
  elif printf '%s\n' "$docs_section" | grep -qE '影响长期事实[：:][[:space:]]*否'; then
    docs_ok=true
  elif printf '%s\n' "$docs_section" | grep -qE '影响长期事实[：:][[:space:]]*是' \
    && printf '%s\n' "$docs_section" | grep -qE '已更新文件[：:][[:space:]]*[^[:space:]|/]'; then
    docs_ok=true
  elif printf '%s\n' "$docs_section" | grep -qE '(^|[[:space:]-])*跳过原因：[[:space:]]*[^[:space:]]' \
    && ! printf '%s\n' "$docs_section" | grep -qE 'AC 跳过原因'; then
    docs_ok=true
  fi
  if [[ "$docs_ok" != true ]]; then
    missing+=("长期文档回写")
  fi

  fb_out=""
  if ! fb_out=$(aegis_feedback_lint "$selected_record" "$FRAMEWORK_DIR" 2>&1); then
    fb_flat=$(printf '%s' "$fb_out" | tr '\n' '；')
    missing+=("反馈回写：${fb_flat}")
  fi

  lint_out=""
  if ! lint_out=$(aegis_ac_lint "$selected_record" "$FRAMEWORK_DIR" 2>&1); then
    lint_flat=$(printf '%s' "$lint_out" | tr '\n' '；')
    missing+=("验收条款歧义：${lint_flat}")
  fi

  if grep -qE 'AC 跳过原因：[[:space:]]*\S' "$selected_record"; then
    :
  elif [[ -z "$ac_ids" ]]; then
    missing+=("验收条款或AC跳过原因")
  else
    plan_section=$(awk '/^## 计划步骤/{p=1;next} /^## /{if(p) exit} p' "$selected_record" 2>/dev/null || true)
    verify_skipped_yes=false
    if grep -qE '\|[[:space:]]*verification_skipped[[:space:]]*\|[[:space:]]*yes[[:space:]]*\|' "$selected_record"; then
      verify_skipped_yes=true
    fi
    while IFS= read -r ac; do
      [[ -z "$ac" ]] && continue
      if ! printf '%s\n' "$plan_section" | grep -q "$ac"; then
        missing+=("计划未覆盖${ac}")
      fi
      if [[ "$verify_skipped_yes" != true ]] && ! printf '%s\n' "$verify_section" | grep -q "$ac"; then
        missing+=("验证未覆盖${ac}")
      fi
      review_line=$(printf '%s\n' "$review_section" | grep -E "$ac"'[[:space:]]*\|[[:space:]]*(覆盖|偏离|未验证|未涉及)' | head -1 || true)
      if [[ -z "$review_line" ]]; then
        missing+=("审查未覆盖${ac}")
      else
        if echo "$review_line" | grep -qE '偏离' && ! echo "$review_line" | grep -qE '已修复|已放行|已确认'; then
          missing+=("${ac}偏离未处理")
        fi
        if echo "$review_line" | grep -qE '未验证' && [[ "$verify_skipped_yes" != true ]]; then
          missing+=("${ac}审查为未验证")
        fi
      fi
    done <<< "$ac_ids"

    if printf '%s\n' "$contract_section" | grep -vE 'standard[[:space:]]*/[[:space:]]*tdd' | grep -qiE '验证 Profile[^|]*\|[[:space:]]*tdd' \
      || printf '%s\n' "$contract_section" | grep -qE '\|[[:space:]]*AC-[0-9]+[[:space:]]*\|[^|]*\|[[:space:]]*TDD'; then
      if [[ "$verify_skipped_yes" != true ]]; then
        if ! printf '%s\n' "$verify_section" | grep -qiE '红|失败|fail'; then
          missing+=("TDD缺少红证据")
        fi
        if ! printf '%s\n' "$verify_section" | grep -qiE '绿|通过|pass'; then
          missing+=("TDD缺少绿证据")
        fi
      fi
    fi
  fi
fi

if [[ ${#missing[@]} -eq 0 ]]; then
  exit 0
fi

missing_text=$(printf '%s\n' "${missing[@]}" | awk 'NF && !seen[$0]++' | paste -sd'、' -)
record_name=$(basename "$selected_record")

json_deny "当前任务运行记录 ${record_name} 尚未完成以下提交闸门：${missing_text}。验证须有「验证记录」实操行，或 verification_skipped=yes 且填写原因；若 p0_count>0 须标记「P0已确认放行 | done」；若有变更契约，每个 AC 须出现在计划步骤、验证记录和 AC 覆盖审查，并填写长期文档回写与反馈回写；hotfix 记录必须有变更契约，反馈来源不能为无。"
exit 0
