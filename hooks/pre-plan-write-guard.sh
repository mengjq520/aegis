#!/usr/bin/env bash
# PreToolUse (Write|Edit|MultiEdit): enforce risk-level controls, plan/pattern gates, and path constraints.
# Risk policy reference:   workflows/policies/risk.yml
# Pattern path constraint: .claude/.aegis/runs/<task_id>.md > 当前模式约束
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")
[[ -z "$FILE" ]] && exit 0

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
# Prefer deployed .claude when it has runs/workflows; else source-repo layout at root.
if [[ -d "$ROOT/.claude/.aegis/runs" || -d "$ROOT/.claude/workflows" ]]; then
  FRAMEWORK_DIR="$ROOT/.claude"
elif [[ -d "$ROOT/.aegis" || -d "$ROOT/workflows" || -d "$ROOT/hooks" ]]; then
  FRAMEWORK_DIR="$ROOT"
elif [[ -d "$ROOT/.claude" ]]; then
  FRAMEWORK_DIR="$ROOT/.claude"
else
  FRAMEWORK_DIR="$ROOT"
fi

# === LOW RISK: 框架资产 + 文档 → 直接放行 ===
# 源仓根与 .claude 部署副本都算框架路径，避免源仓同步后把 workflows/hooks 误判为业务文件。
case "$FILE" in
  "$FRAMEWORK_DIR"/agents/*|"$FRAMEWORK_DIR"/skills/*|"$FRAMEWORK_DIR"/hooks/*|\
  "$FRAMEWORK_DIR"/workflows/*|"$FRAMEWORK_DIR"/rules/*|"$FRAMEWORK_DIR"/commands/*|\
  "$FRAMEWORK_DIR"/.aegis/*|\
  "$FRAMEWORK_DIR"/guides/*|"$FRAMEWORK_DIR"/.cursor/*|\
  "$ROOT"/agents/*|"$ROOT"/skills/*|"$ROOT"/hooks/*|"$ROOT"/workflows/*|\
  "$ROOT"/rules/*|"$ROOT"/commands/*|\
  "$ROOT"/.aegis/*|"$ROOT"/guides/*|"$ROOT"/docs/*)
    exit 0 ;;
  "$FRAMEWORK_DIR"/CLAUDE.md|"$FRAMEWORK_DIR"/CLAUDE.local.md|\
  "$FRAMEWORK_DIR"/AEGIS.md|"$FRAMEWORK_DIR"/.mcp.json|\
  "$FRAMEWORK_DIR"/settings.json|"$FRAMEWORK_DIR"/statusline|"$FRAMEWORK_DIR"/.gitlab-ci.yml|\
  "$ROOT"/CLAUDE.md|"$ROOT"/CLAUDE.local.md|"$ROOT"/AGENTS.md|\
  "$ROOT"/AEGIS.md|"$ROOT"/settings.json)
    exit 0 ;;
esac

# === HIGH RISK: 高风险文件拦截 ===
HIGH_RISK=false
HIGH_RISK_REASON=""
case "$FILE" in
  *.sql|*migration*|*/db/migration/*|*/flyway/*|*/liquibase/*)
    HIGH_RISK=true; HIGH_RISK_REASON="数据库迁移/SQL 文件" ;;
  */.env|*/.env.*|*/application-prod*|*/application-production*)
    HIGH_RISK=true; HIGH_RISK_REASON="生产环境配置" ;;
  */security/*|*/auth/*|*/permission/*)
    HIGH_RISK=true; HIGH_RISK_REASON="安全/鉴权模块" ;;
esac

# === 读取运行记录：唯一确定当前任务，禁止用「最近修改时间」猜测 ===
RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
shopt -s nullglob
run_md_files=("$RUN_DIR"/*.md)
shopt -u nullglob
if [[ ! -d "$RUN_DIR" ]] || [[ ${#run_md_files[@]} -eq 0 ]]; then
  json_deny "检测到业务文件修改，但 .claude/.aegis/runs/ 下没有任务运行记录。请先通过 /do-task、/create-feature 或 /hotfix 建立任务上下文。"
  exit 0
fi

selected_record=""
if ! selected_record="$(aegis_select_run_record "$RUN_DIR")"; then
  shopt -s nullglob
  record_names=$(printf '%s\n' "$RUN_DIR"/*.md | xargs -n1 basename 2>/dev/null | paste -sd'、' -)
  shopt -u nullglob
  if [[ -n "${AEGIS_TASK_ID:-}" ]]; then
    json_deny "AEGIS_TASK_ID=${AEGIS_TASK_ID} 在 .claude/.aegis/runs/ 下找不到对应运行记录。请修正 task_id 或创建 ${AEGIS_TASK_ID}.md。"
    exit 0
  fi
  json_deny "检测到多条运行记录（${record_names}），且 .active-task 未绑定有效任务。请继续当前任务（会自动写入 .active-task）、归档旧 record，或 export AEGIS_TASK_ID=<任务编号>。"
  exit 0
fi

plan_confirmed=false
pattern_confirmed=false
hotfix_confirmed=false
high_risk_confirmed=false
allow_keywords=""
deny_keywords=""

if grep -qE '用户确认计划 \| done|开发计划确认.*(已确认|确认)' "$selected_record"; then
  plan_confirmed=true
fi
if grep -qE '问题确认[[:space:]]*[|：:].*(已确认|done)|问题确认：done' "$selected_record"; then
  hotfix_confirmed=true
  plan_confirmed=true
fi
if grep -qE 'Pattern 选用确认 \| done' "$selected_record"; then
  pattern_confirmed=true
fi
if grep -qE '高风险已确认 \| done' "$selected_record"; then
  high_risk_confirmed=true
fi

kw_allow=$(grep -E '^- 允许路径关键词：' "$selected_record" 2>/dev/null | tail -1 | sed 's/.*：//' | tr -d ' ' || true)
kw_deny=$(grep -E '^- 禁止路径关键词：' "$selected_record" 2>/dev/null | tail -1 | sed 's/.*：//' | tr -d ' ' || true)
step_status=$(grep -E '^- 状态：' "$selected_record" 2>/dev/null | tail -1 | sed 's/.*：//' | tr -d ' ' || true)
if [[ "$step_status" == "in-progress" ]]; then
  [[ -n "$kw_allow" ]] && allow_keywords="$kw_allow"
  [[ -n "$kw_deny" ]]  && deny_keywords="$kw_deny"
fi

# hotfix 通道：问题确认后不强制 Pattern 选用
if [[ "$hotfix_confirmed" == true ]]; then
  pattern_confirmed=true
fi

require_change_contract() {
  if ! grep -qE '^## 变更契约' "$selected_record"; then
    json_deny "计划已确认，但运行记录缺少「变更契约」。编码前填写当前行为、期望变化、范围、非目标和 AC-n，或填写「AC 跳过原因」。"
    exit 0
  fi
  if grep -qE 'AC 跳过原因：[[:space:]]*\S' "$selected_record"; then
    :
  else
    local contract_section ac_ids
    contract_section=$(awk '/^## 变更契约/{p=1;next} /^## /{if(p) exit} p' "$selected_record" 2>/dev/null || true)
    ac_ids=$(printf '%s\n' "$contract_section" | grep -oE 'AC-[0-9]+' | sort -u || true)
    if [[ -z "$ac_ids" ]]; then
      json_deny "计划已确认，但变更契约没有 AC-n，也未填写「AC 跳过原因」。编码前请补验收条款。"
      exit 0
    fi
    local lint_out=""
    if ! lint_out=$(aegis_ac_lint "$selected_record" "$FRAMEWORK_DIR" 2>&1); then
      json_deny "计划已确认，但验收条款存在歧义，编码前改成可观察的完成定义：${lint_out}"
      exit 0
    fi
  fi
  if [[ "$(basename "$selected_record")" == hotfix-* ]]; then
    local fb_out=""
    if ! fb_out=$(aegis_feedback_lint "$selected_record" "$FRAMEWORK_DIR" 2>&1); then
      json_deny "hotfix 须完成反馈回写：来源不能为无，并纳入本次变更契约、更新长期文档或另开任务。${fb_out}"
      exit 0
    fi
  fi
}

# === 模式路径约束检查 ===
if [[ -n "$deny_keywords" || -n "$allow_keywords" ]]; then
  FILE_LOWER=$(echo "$FILE" | tr '[:upper:]' '[:lower:]')

  if [[ -n "$deny_keywords" ]]; then
    IFS=',' read -ra DENY_LIST <<< "$deny_keywords"
    for kw in "${DENY_LIST[@]}"; do
      kw_lower=$(echo "$kw" | tr '[:upper:]' '[:lower:]')
      if echo "$FILE_LOWER" | grep -q "$kw_lower"; then
        step_info=$(grep -E '^- 当前步骤：' "$selected_record" 2>/dev/null | sed 's/.*：//' || true)
        json_deny "[PATTERN GUARD] 当前步骤「${step_info}」禁止修改包含「${kw}」路径的文件。请完成当前步骤后再修改此类文件，或确认是否走错了步骤。"
        exit 0
      fi
    done
  fi

  if [[ -n "$allow_keywords" ]]; then
    matched=false
    IFS=',' read -ra ALLOW_LIST <<< "$allow_keywords"
    for kw in "${ALLOW_LIST[@]}"; do
      kw_lower=$(echo "$kw" | tr '[:upper:]' '[:lower:]')
      if echo "$FILE_LOWER" | grep -q "$kw_lower"; then
        matched=true
        break
      fi
    done
    if [[ "$matched" == false ]]; then
      step_info=$(grep -E '^- 当前步骤：' "$selected_record" 2>/dev/null | sed 's/.*：//' || true)
      json_deny "[PATTERN GUARD] 当前步骤「${step_info}」只允许修改路径含 [${allow_keywords}] 的文件。$(basename "$FILE") 不在此范围内。请确认是否选错了修改目标。"
      exit 0
    fi
  fi
fi

# === HIGH RISK 检查 ===
if [[ "$HIGH_RISK" == true ]]; then
  if [[ "$plan_confirmed" == false ]]; then
    json_deny "[HIGH RISK] 检测到高风险文件修改（${HIGH_RISK_REASON}），且开发计划尚未确认。请先完成计划确认。"
    exit 0
  fi
  if [[ "$pattern_confirmed" == false ]]; then
    json_deny "[HIGH RISK] 计划已确认，但尚未完成 Pattern 选用确认。请在运行记录标记「Pattern 选用确认 | done（采用 xxx.yml / 不采用）」后再修改。"
    exit 0
  fi
  if [[ "$high_risk_confirmed" == false ]]; then
        json_deny "[HIGH RISK - ${HIGH_RISK_REASON}] 计划与 Pattern 已确认，但修改此类文件需要在 .claude/.aegis/runs/<task_id>.md 运行记录中添加「高风险已确认 | done」并说明风险影响范围。参考：workflows/policies/risk.yml"
    exit 0
  fi
  require_change_contract
  exit 0
fi

# === MEDIUM RISK：计划确认 + Pattern 选用确认 ===
if [[ "$plan_confirmed" == false ]]; then
  json_deny "检测到非框架资产的文件修改，但开发计划尚未确认。请先完成计划确认，在 .claude/.aegis/runs/<task_id>.md 中标记「用户确认计划 | done」后再修改业务代码。"
  exit 0
fi

if [[ "$pattern_confirmed" == false ]]; then
  json_deny "开发计划已确认，但尚未完成 Pattern 选用确认。请在 .claude/.aegis/runs/<task_id>.md 标记「Pattern 选用确认 | done（采用 xxx.yml / 不采用）」后再修改业务代码。可用：node workflows/scripts/aegis-do-task.js --phase=classify --query='任务摘要'"
  exit 0
fi

require_change_contract
exit 0
