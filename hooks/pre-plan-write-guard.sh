#!/usr/bin/env bash
# PreToolUse (Write|Edit): enforce risk-level controls and pattern path constraints.
# Risk policy reference:   .claude/workflows/risk-policy.yml
# Pattern path constraint: .aegis/runs/<task_id>.md > 当前模式约束
set -euo pipefail

INPUT=$(cat)
FILE=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')
[[ -z "$FILE" ]] && exit 0

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
if [[ -d "$ROOT/.claude" ]]; then
  FRAMEWORK_DIR="$ROOT/.claude"
else
  FRAMEWORK_DIR="$ROOT"
fi

# === LOW RISK: 框架资产 + 文档 → 直接放行 ===
case "$FILE" in
  "$FRAMEWORK_DIR"/agents/*|"$FRAMEWORK_DIR"/skills/*|"$FRAMEWORK_DIR"/hooks/*|\
  "$FRAMEWORK_DIR"/workflows/*|"$FRAMEWORK_DIR"/rules/*|"$FRAMEWORK_DIR"/commands/*|\
  "$FRAMEWORK_DIR"/output-styles/*|"$FRAMEWORK_DIR"/.aegis/*|\
  "$FRAMEWORK_DIR"/.cursor/*)
    exit 0 ;;
  "$FRAMEWORK_DIR"/CLAUDE.md|"$FRAMEWORK_DIR"/AGENTS.md|"$FRAMEWORK_DIR"/CLAUDE.local.md|\
  "$FRAMEWORK_DIR"/.mcp.json|\
  "$FRAMEWORK_DIR"/settings.json|"$FRAMEWORK_DIR"/statusline)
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

# === 读取运行记录 ===
RUN_DIR="$FRAMEWORK_DIR/.aegis/runs"
shopt -s nullglob
records=("$RUN_DIR"/*.md)
shopt -u nullglob
if [[ ${#records[@]} -eq 0 ]]; then
  echo "{\"hookSpecificOutput\":{\"hookEventName\":\"PreToolUse\",\"permissionDecision\":\"deny\",\"permissionDecisionReason\":\"检测到业务文件修改，但 .aegis/runs/ 下没有任务运行记录（与 CLAUDE.md 同级）。请先通过 /do-task、/create-feature 或 /hotfix 建立任务上下文。\"}}"
  exit 0
fi

plan_confirmed=false
high_risk_confirmed=false
allow_keywords=""
deny_keywords=""

for record in "${records[@]}"; do
  if grep -qE '用户确认计划 \| done|开发计划确认.*(已确认|确认)' "$record"; then
    plan_confirmed=true
  fi
  if grep -qE '高风险已确认 \| done' "$record"; then
    high_risk_confirmed=true
  fi
  # 获取当前模式的路径约束关键词
  kw_allow=$(grep -E '^- 允许路径关键词：' "$record" 2>/dev/null | tail -1 | sed 's/.*：//' | tr -d ' ')
  kw_deny=$(grep -E '^- 禁止路径关键词：' "$record" 2>/dev/null | tail -1 | sed 's/.*：//' | tr -d ' ')
  step_status=$(grep -E '^- 状态：' "$record" 2>/dev/null | tail -1 | sed 's/.*：//' | tr -d ' ')
  if [[ "$step_status" == "in-progress" ]]; then
    [[ -n "$kw_allow" ]] && allow_keywords="$kw_allow"
    [[ -n "$kw_deny" ]]  && deny_keywords="$kw_deny"
  fi
done

# === 模式路径约束检查（优先级低于 risk 检查）===
if [[ -n "$deny_keywords" || -n "$allow_keywords" ]]; then
  # 获取文件路径中的目录关键词（转小写比较）
  FILE_LOWER=$(echo "$FILE" | tr '[:upper:]' '[:lower:]')

  # deny 检查：只要路径中含有任何禁止关键词，立即 deny
  if [[ -n "$deny_keywords" ]]; then
    IFS=',' read -ra DENY_LIST <<< "$deny_keywords"
    for kw in "${DENY_LIST[@]}"; do
      kw_lower=$(echo "$kw" | tr '[:upper:]' '[:lower:]')
      if echo "$FILE_LOWER" | grep -q "$kw_lower"; then
        step_info=$(grep -A1 '^- 当前步骤：' "${records[0]}" 2>/dev/null | head -1 | sed 's/.*：//')
        echo "{\"hookSpecificOutput\":{\"hookEventName\":\"PreToolUse\",\"permissionDecision\":\"deny\",\"permissionDecisionReason\":\"[PATTERN GUARD] 当前步骤「${step_info}」禁止修改包含「${kw}」路径的文件。请完成当前步骤后再修改此类文件，或确认是否走错了步骤。\"}}"
        exit 0
      fi
    done
  fi

  # allow 检查：路径必须含有 allow_keywords 其中之一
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
      step_info=$(grep -E '^- 当前步骤：' "${records[0]}" 2>/dev/null | sed 's/.*：//')
      echo "{\"hookSpecificOutput\":{\"hookEventName\":\"PreToolUse\",\"permissionDecision\":\"deny\",\"permissionDecisionReason\":\"[PATTERN GUARD] 当前步骤「${step_info}」只允许修改路径含 [${allow_keywords}] 的文件。$(basename "$FILE") 不在此范围内。请确认是否选错了修改目标。\"}}"
      exit 0
    fi
  fi
fi

# === HIGH RISK 检查 ===
if [[ "$HIGH_RISK" == true ]]; then
  if [[ "$plan_confirmed" == false ]]; then
    echo "{\"hookSpecificOutput\":{\"hookEventName\":\"PreToolUse\",\"permissionDecision\":\"deny\",\"permissionDecisionReason\":\"[HIGH RISK] 检测到高风险文件修改（${HIGH_RISK_REASON}），且开发计划尚未确认。请先完成计划确认。\"}}"
    exit 0
  fi
  if [[ "$high_risk_confirmed" == false ]]; then
        echo "{\"hookSpecificOutput\":{\"hookEventName\":\"PreToolUse\",\"permissionDecision\":\"deny\",\"permissionDecisionReason\":\"[HIGH RISK - ${HIGH_RISK_REASON}] 计划已确认，但修改此类文件需要在 .aegis/runs/<task_id>.md 运行记录中添加「高风险已确认 | done」并说明风险影响范围。参考：.claude/workflows/risk-policy.yml\"}}"
    exit 0
  fi
  exit 0
fi

# === MEDIUM RISK 控制：需要计划确认 ===
if [[ "$plan_confirmed" == false ]]; then
  echo "{\"hookSpecificOutput\":{\"hookEventName\":\"PreToolUse\",\"permissionDecision\":\"deny\",\"permissionDecisionReason\":\"检测到非框架资产的文件修改，但开发计划尚未确认。请先完成计划确认，在 .aegis/runs/<task_id>.md 中标记「用户确认计划 | done」后再修改业务代码。\"}}"
  exit 0
fi

exit 0
