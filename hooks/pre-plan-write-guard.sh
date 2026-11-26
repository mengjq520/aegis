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

# Windows: Write/Edit 传入反斜杠绝对路径, 与 git rev-parse 的正斜杠前缀不匹配, 统一转正斜杠
if [[ "$FILE" == *"\\"* ]]; then
  FILE="${FILE//"\\"/"/"}"
fi

# Git Bash: /e/xxx 风格盘符路径转 E:/xxx
case "$FILE" in
  /[a-zA-Z]/*)
    _drive=$(printf %s "${FILE:1:1}" | tr "[:lower:]" "[:upper:]")
    FILE="${_drive}:${FILE:2}"
    ;;
esac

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
case "$FILE" in
  "$FRAMEWORK_DIR"/agents/*|"$FRAMEWORK_DIR"/skills/*|"$FRAMEWORK_DIR"/hooks/*|\
  "$FRAMEWORK_DIR"/workflows/*|"$FRAMEWORK_DIR"/rules/*|"$FRAMEWORK_DIR"/commands/*|\
  "$FRAMEWORK_DIR"/.aegis/*|\
  "$FRAMEWORK_DIR"/guides/*|"$FRAMEWORK_DIR"/.cursor/*|\
  "$ROOT"/.aegis/*|"$ROOT"/guides/*|"$ROOT"/docs/*|"$ROOT"/rules/*)
    exit 0 ;;
  "$FRAMEWORK_DIR"/CLAUDE.md|"$FRAMEWORK_DIR"/CLAUDE.local.md|\
  "$FRAMEWORK_DIR"/AEGIS.md|"$FRAMEWORK_DIR"/.mcp.json|\
  "$FRAMEWORK_DIR"/settings.json|"$FRAMEWORK_DIR"/settings.local.json|\
  "$FRAMEWORK_DIR"/statusline|"$FRAMEWORK_DIR"/.gitlab-ci.yml|\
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
all_records=("$RUN_DIR"/*.md)
records=()
for record in "${all_records[@]}"; do
  grep -q '<!-- aegis:sample-fixture -->' "$record" 2>/dev/null && continue
  records+=("$record")
done
shopt -u nullglob
if [[ ${#records[@]} -eq 0 ]]; then
  json_deny "检测到业务文件修改，但 .claude/.aegis/runs/ 下没有任务运行记录。请先通过 /do-task、/create-feature 或 /hotfix 建立任务上下文。"
  exit 0
fi

selected_record=""
if [[ ${#records[@]} -eq 1 ]]; then
  selected_record="${records[0]}"
else
  in_progress_matches=()
  for record in "${records[@]}"; do
    if grep -qE '当前阶段[[:space:]]*\|[[:space:]]*in-progress|状态：in-progress|\| in-progress|任务状态[[:space:]]*\|[[:space:]]*(PENDING|ANALYZING|PLANNING|EXECUTING|VALIDATING|REVIEWING|WAITING_GATE|WAITING_HUMAN)' "$record" 2>/dev/null; then
      in_progress_matches+=("$record")
    fi
  done
  if [[ ${#in_progress_matches[@]} -eq 1 ]]; then
    selected_record="${in_progress_matches[0]}"
  else
    # 紧急路径可用性：hotfix 优先于其他并行的 in-progress 任务，避免被遗忘/暂停
    # 的旧任务记录挡住生产急修。仅当唯一一条 hotfix-*.md 处于 in-progress 时生效。
    hotfix_matches=()
    if [[ ${#in_progress_matches[@]} -gt 0 ]]; then
      for record in "${in_progress_matches[@]}"; do
        [[ "$(basename "$record")" == hotfix-* ]] && hotfix_matches+=("$record")
      done
    fi
    if [[ ${#hotfix_matches[@]} -eq 1 ]]; then
      selected_record="${hotfix_matches[0]}"
    else
      record_names=$(printf '%s\n' "${records[@]}" | xargs -n1 basename | paste -sd'、' -)
      json_deny "检测到多条运行记录（${record_names}），无法唯一确定当前任务，已停止按最近修改时间猜测。请确保仅当前任务的「当前阶段/任务状态」标记为 in-progress，其余任务归档为 done/blocked/FAILED 后重试。"
      exit 0
    fi
  fi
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
