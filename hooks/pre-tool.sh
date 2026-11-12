#!/usr/bin/env bash
# PreToolUse：写/读/Bash 闸门。测试传叶子名只跑其中一个。
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/_lib.sh"

leaf="${1:-}"
[[ "$leaf" == *.sh ]] && leaf="${leaf%.sh}"
shift || true

if [[ -n "${CLAUDE_HOOK_INPUT:-}" ]]; then
  payload="${CLAUDE_HOOK_INPUT}"
elif [[ -z "$leaf" && ! -t 0 ]]; then
  payload="$(cat || true)"
  export CLAUDE_HOOK_INPUT="$payload"
else
  payload="${CLAUDE_HOOK_INPUT:-}"
fi

run_leaf() {
  local name="$1"
  shift || true
  local err rc=0 out
  err="$(mktemp "${TMPDIR:-/tmp}/aegis-hook-err.XXXXXX")"
  set +e
  out="$(printf '%s' "$payload" | bash "$0" "$name" "$@" 2>"$err")"
  rc=$?
  set -e
  if [[ -s "$err" ]]; then
    cat "$err" >&2
  fi
  rm -f "$err"
  if [[ "$rc" -eq 2 ]]; then
    exit 2
  fi
  [[ -n "$out" ]] || return 0
  if printf '%s' "$out" | grep -q '"permissionDecision":"deny"'; then
    printf '%s' "$out"
    exit 0
  fi
  if [[ "$out" == \{* ]]; then
    last_json="$out"
    return 0
  fi
  printf '%s\n' "$out"
}

last_json=""

case "$leaf" in

  raw-trace-guard)
# PreToolUse (Write|Edit|MultiEdit): raw traces are append-only via hooks.


INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")
[[ -z "$FILE" ]] && exit 0

if echo "$FILE" | grep -qE '(^|/)\.aegis/runs/raw(/|$)|(^|/)\.claude/\.aegis/runs/raw(/|$)'; then
  json_deny "raw execution traces 不可变，禁止 Agent 直接 Write/Edit。请通过 Hook 自动追加，或使用 wiki-maintain / add-capability 只读分析。"
  exit 0
fi

exit 0
    ;;

  learning-complete-guard)
# PreToolUse (Write|Edit|MultiEdit): COMPLETED/FAILED 必须有经验提炼。
# FAILED 只能 done（必须跑 wiki-maintain）；COMPLETED 允许 skipped 且第三列有原因。


INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")
[[ -z "$FILE" ]] && exit 0

echo "$FILE" | grep -qE '/\.aegis/runs/[^/]+\.md$' || exit 0
echo "$FILE" | grep -qE '/\.aegis/runs/(raw|archive|evaluations)/' && exit 0

CONTENTS=$(echo "$INPUT" | json_get "contents")
NEW=$(echo "$INPUT" | json_get "new_string")
OLD=$(echo "$INPUT" | json_get "old_string")

TEXT=$(
  CONTENTS="$CONTENTS" NEW="$NEW" OLD="$OLD" FILE="$FILE" python3 - <<'PY'
import os
from pathlib import Path

contents = os.environ.get("CONTENTS", "")
new = os.environ.get("NEW", "")
old = os.environ.get("OLD", "")
path = Path(os.environ.get("FILE", ""))
if contents:
    print(contents)
elif path.is_file() and old:
    print(path.read_text(encoding="utf-8").replace(old, new, 1))
elif path.is_file():
    print(path.read_text(encoding="utf-8") + "\n" + new)
elif new:
    print(new)
PY
)

echo "$TEXT" | grep -q '<!-- aegis:sample-fixture -->' && exit 0

status=""
if echo "$TEXT" | grep -qE '^state:[[:space:]]*FAILED|任务状态[[:space:]]*\|[[:space:]]*FAILED'; then
  status="FAILED"
elif echo "$TEXT" | grep -qE '^state:[[:space:]]*COMPLETED|任务状态[[:space:]]*\|[[:space:]]*COMPLETED'; then
  status="COMPLETED"
else
  exit 0
fi

if echo "$TEXT" | grep -qE '^[[:space:]]*learning:[[:space:]]*done|\|[[:space:]]*经验提炼[[:space:]]*\|[[:space:]]*done([[:space:]]*\|)?'; then
  exit 0
fi

if [[ "$status" == "COMPLETED" ]] && echo "$TEXT" | grep -qE '^[[:space:]]*learning:[[:space:]]*skipped'; then
  if echo "$TEXT" | grep -qE '^[[:space:]]*learning_reason:[[:space:]]*\S|\|[[:space:]]*经验提炼[[:space:]]*\|[[:space:]]*skipped[[:space:]]*\|[[:space:]]*[^|[:space:]]'; then
    exit 0
  fi
fi

if [[ "$status" == "COMPLETED" ]] && echo "$TEXT" | grep -qE '\|[[:space:]]*经验提炼[[:space:]]*\|[[:space:]]*skipped[[:space:]]*\|[[:space:]]*[^|[:space:]]'; then
  exit 0
fi

if [[ "$status" == "FAILED" ]]; then
  json_deny "FAILED 必须执行 wiki-maintain，运行记录「经验提炼」须为 done。见 workflows/policies/delivery.yml 与 skills/wiki-maintain/SKILL.md。"
  exit 0
fi

json_deny "标记 COMPLETED 前必须完成经验提炼：加载 skills/wiki-maintain/SKILL.md，或将「经验提炼」标 skipped 并写原因。禁止用回填/工时代替。见 delivery.yml learning。"
exit 0
    ;;

  pre-plan-write-guard)
# PreToolUse (Write|Edit|MultiEdit): enforce risk-level controls, plan/pattern gates, and path constraints.
# Risk policy reference:   workflows/policies/risk.yml
# Pattern path constraint: .claude/.aegis/runs/<task_id>.md > 当前模式约束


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
  "$ROOT"/.dev-cli/*)
    exit 0 ;;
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

if aegis_gate_done "$selected_record" plan_confirmed; then
  plan_confirmed=true
fi
if aegis_gate_done "$selected_record" issue_confirmed; then
  hotfix_confirmed=true
  plan_confirmed=true
fi
if aegis_gate_done "$selected_record" pattern_chosen; then
  pattern_confirmed=true
fi
if aegis_gate_done "$selected_record" high_risk; then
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
  json_deny "开发计划已确认，但尚未完成 Pattern 选用确认。请在 .claude/.aegis/runs/<task_id>.md 标记「Pattern 选用确认 | done（采用 xxx.yml / 不采用）」后再修改业务代码。"
  exit 0
fi

require_change_contract
exit 0
    ;;

  xml-write-guard)
# PreToolUse (Write|Edit|MultiEdit): block direct .xml writes; use a safe XML edit process.

if [[ "${ALLOW_XML_DIRECT_WRITE:-0}" == "1" ]]; then
  exit 0
fi

read_hook_input() {
  if [[ -n "${CLAUDE_HOOK_INPUT:-}" ]]; then
    printf "%s" "${CLAUDE_HOOK_INPUT}"
    return 0
  fi
  if [[ ! -t 0 ]]; then
    cat
    return 0
  fi
  return 1
}

ROOT_DIR="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
if [[ -d "${ROOT_DIR}/.claude" ]]; then
  FRAMEWORK_DIR="${ROOT_DIR}/.claude"
else
  FRAMEWORK_DIR="${ROOT_DIR}"
fi
SKILL_SCRIPT="${FRAMEWORK_DIR}/skills/xml-encoding-safe-edit/scripts/xml_edit.sh"

HOOK_INPUT="$(read_hook_input || true)"
[[ -z "${HOOK_INPUT}" ]] && exit 0

CANDIDATE_PATHS="$(
  printf "%s" "${HOOK_INPUT}" | perl -0777 -ne '
    while (/"(?:file_path|filePath|target_file|targetFile|path)"\s*:\s*"([^"]+)"/g) {
      print "$1\n";
    }
  '
)"

while IFS= read -r raw_path; do
  [[ -z "${raw_path}" ]] && continue
  lower_path="$(printf "%s" "${raw_path}" | tr '[:upper:]' '[:lower:]')"
  if [[ "${lower_path}" == *.xml ]]; then
    cat >&2 <<EOF
[XML-GUARD] Direct XML editing is blocked (see AEGIS.md policy).
[XML-GUARD] File: ${raw_path}
[XML-GUARD] Use a confirmed safe XML edit process before changing XML files.
$(if [[ -f "${SKILL_SCRIPT}" ]]; then printf '[XML-GUARD] Local helper: bash "%s" --file "%s" --old "<old>" --new "<new>"\n' "${SKILL_SCRIPT}" "${raw_path}"; else printf '[XML-GUARD] No project helper found. Use a trusted global xml-encoding-safe-edit skill or ask the user to approve a safe byte-preserving edit script.\n'; fi)
EOF
    exit 2
  fi
done <<< "${CANDIDATE_PATHS}"

exit 0
    ;;

  pre-commit-task)
# PreToolUse (Bash): block git commit until run-record gates + evidence are satisfied.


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

aegis_gate_done "$selected_record" plan_confirmed \
  || missing+=("计划确认")
if ! aegis_gate_done "$selected_record" pattern_chosen && ! aegis_gate_done "$selected_record" issue_confirmed; then
  missing+=("Pattern选用")
fi
aegis_gate_done "$selected_record" verified \
  || missing+=("验证结果")
aegis_gate_done "$selected_record" reviewed \
  || missing+=("审查结果")
aegis_gate_done "$selected_record" backfilled \
  || missing+=("任务单回填")

# --- 验证证据：验证记录表有实操行，或 verification_skipped=yes 且有原因 ---
verify_evidence=false
verify_section=$(awk '/^## 验证记录/{p=1;next} /^## /{if(p) exit} p' "$selected_record" 2>/dev/null || true)
if echo "$verify_section" \
  | grep -vE '命令/方式|^[[:space:]]*$|^\|[[:space:]:|-]+\|' \
  | grep -qE '^\|[[:space:]]*[^|[:space:]][^|]*\|[[:space:]]*[^|[:space:]]'; then
  verify_evidence=true
fi

verify_skipped_val="$(aegis_record_metric "$selected_record" verification_skipped || true)"
if [[ "$verify_skipped_val" == "yes" ]] || grep -qE '\|[[:space:]]*verification_skipped[[:space:]]*\|[[:space:]]*yes[[:space:]]*\|' "$selected_record"; then
  if grep -qE '\|[[:space:]]*verification_skipped[[:space:]]*\|[[:space:]]*yes[[:space:]]*\|[[:space:]]*[^[:space:]|]' "$selected_record" \
    || grep -qE '验证跳过原因：[[:space:]]*\S' "$selected_record"; then
    verify_evidence=true
  else
    missing+=("验证跳过原因")
  fi
fi

if [[ "$verify_evidence" != true ]]; then
  if aegis_gate_done "$selected_record" verified; then
    missing+=("验证证据")
  fi
fi

# --- P0：p0_count>0 必须有放行确认 ---
p0_count=0
p0_raw="$(aegis_record_metric "$selected_record" p0_count || true)"
if [[ -n "$p0_raw" ]]; then
  p0_count=$(printf '%s' "$p0_raw" | grep -Eo '^[0-9]+' || echo 0)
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
  aegis_gate_done "$selected_record" p0_released \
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
    if [[ "$(aegis_record_metric "$selected_record" verification_skipped || true)" == "yes" ]] \
      || grep -qE '\|[[:space:]]*verification_skipped[[:space:]]*\|[[:space:]]*yes[[:space:]]*\|' "$selected_record"; then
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
  verify_script="${FRAMEWORK_DIR}/workflows/scripts/aegis_verify_exec.py"
  if [[ -f "$verify_script" && "${AEGIS_VERIFY_EXEC:-1}" != "0" ]]; then
    verify_msg=""
    verify_status=0
    verify_msg=$(python3 "$verify_script" gate --record "$selected_record" --repo-root "$ROOT" 2>&1) || verify_status=$?
    if [[ "$verify_status" -ne 0 ]]; then
      json_deny "verify-exec 未通过：${verify_msg}。请修复后重试；验证 Profile 为 integration 时会跑集成测试；无法自动化验证时在运行记录设 verification_skipped=yes 并写原因。"
      exit 0
    fi
  fi
  exit 0
fi

missing_text=$(printf '%s\n' "${missing[@]}" | awk 'NF && !seen[$0]++' | paste -sd'、' -)
record_name=$(basename "$selected_record")

json_deny "当前任务运行记录 ${record_name} 尚未完成以下提交闸门：${missing_text}。验证须有「验证记录」实操行，或 verification_skipped=yes 且填写原因；若 p0_count>0 须标记「P0已确认放行 | done」；若有变更契约，每个 AC 须出现在计划步骤、验证记录和 AC 覆盖审查，并填写长期文档回写与反馈回写；hotfix 记录必须有变更契约，反馈来源不能为无。业务代码提交前还会执行 verify-exec（真实 compile/test）。"
exit 0
    ;;

  pre-tool-bash-guard)
# PreToolUse (Bash): guard Git delivery, recursive deletion, and direct destructive database commands.


read_hook_input() {
  if [[ -n "${CLAUDE_HOOK_INPUT:-}" ]]; then
    printf "%s" "${CLAUDE_HOOK_INPUT}"
    return 0
  fi
  if [[ ! -t 0 ]]; then
    cat
    return 0
  fi
  return 1
}

ROOT_DIR="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
if [[ -d "${ROOT_DIR}/.claude/skills/git-commit" ]]; then
  FRAMEWORK_DIR="${ROOT_DIR}/.claude"
else
  FRAMEWORK_DIR="${ROOT_DIR}"
fi
SKILL_DIR="${FRAMEWORK_DIR}/skills/git-commit"
COMMIT_SCRIPT="${SKILL_DIR}/script/git-commit.sh"
STATUS_SCRIPT="${SKILL_DIR}/script/git-status.sh"
UPDATE_SCRIPT="${SKILL_DIR}/script/git-update.sh"
COMMIT_TEMPLATE="${SKILL_DIR}/template/commit-template.txt"

HOOK_INPUT="$(read_hook_input || true)"
[[ -z "${HOOK_INPUT}" ]] && exit 0
CMD="$(printf "%s" "${HOOK_INPUT}" | json_get "command")"

[[ -z "${CMD}" ]] && exit 0

if printf "%s" "${CMD}" | grep -qE 'git[[:space:]]+push.*(--force|-f)([[:space:]]|$)'; then
  {
    echo "[GIT-SAFETY-GUARD] Force Push is blocked."
    echo "[GIT-SAFETY-GUARD] Agent cannot bypass branch history safety; review and run manually only under an approved recovery procedure."
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qE 'git[[:space:]]+push.*([[:space:]/])(main|master)([[:space:]]|$)'; then
  {
    echo "[GIT-SAFETY-GUARD] Direct push to a protected branch is blocked."
    echo "[GIT-SAFETY-GUARD] Use the reviewed merge/CI delivery path."
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qiE 'git.*--no-verify|\[skip[[:space:]]+ci\]|\[ci[[:space:]]+skip\]'; then
  {
    echo "[GIT-SAFETY-GUARD] Bypassing Git hooks or CI is blocked."
    echo "[GIT-SAFETY-GUARD] Fix the failing gate or record an approved recovery procedure; Agent cannot bypass it."
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qE 'git[[:space:]]+reset[[:space:]]+--hard|git[[:space:]]+clean[[:space:]]+[^;&|]*-[^[:space:]]*f'; then
  {
    echo "[GIT-SAFETY-GUARD] Destructive Git reset/clean is blocked."
    echo "[GIT-SAFETY-GUARD] Preserve recoverability; inspect exact targets and use a reviewed recovery procedure."
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qE '^[[:space:]]*(sh[[:space:]]+)?"?[^;&|]*git-commit\.sh"?([[:space:]]+[^;&|]*)?[[:space:]]*$'; then
  exit 0
fi

if printf "%s" "${CMD}" | grep -qE '^git commit(\s|$)'; then
  {
    echo "[GIT-COMMIT-GUARD] Direct 'git commit' is blocked."
    echo "[GIT-COMMIT-GUARD] You must use skill: git-commit."
    echo "[GIT-COMMIT-GUARD] Recommended flow:"
    echo "  1) sh \"${UPDATE_SCRIPT}\""
    echo "  2) sh \"${STATUS_SCRIPT}\""
    echo "  3) COMMIT_MSG=\$(mktemp \"\${TMPDIR:-/tmp}/aegis-commit-XXXXXX\") && cp \"${COMMIT_TEMPLATE}\" \"\$COMMIT_MSG\""
    echo "  4) fill \"\$COMMIT_MSG\""
    echo "  5) sh \"${COMMIT_SCRIPT}\" -f \"\$COMMIT_MSG\""
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qE '(^|[[:space:]])rm[[:space:]]+([^;&|]*[[:space:]]+)?(-[[:alnum:]]*r[[:alnum:]]*|--recursive)([[:space:]]|$)'; then
  {
    echo "[RM-RECURSIVE-GUARD] Recursive rm is blocked for safety."
    echo "[RM-RECURSIVE-GUARD] This command can cause irreversible data loss."
    echo "[RM-RECURSIVE-GUARD] Review exact targets and use a recoverable operation when possible."
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qiE '(psql|mysql|sqlplus|beeline).*(DROP|TRUNCATE|DELETE|UPDATE)[[:space:]]+'; then
  {
    echo "[DATABASE-SAFETY-GUARD] Direct destructive database execution is blocked."
    echo "[DATABASE-SAFETY-GUARD] Review scope, backup/rollback and explicit authorization before running it manually."
  } >&2
  exit 2
fi

exit 0
    ;;

  wiki-exec-guard)
# PreToolUse (Read|Grep|Glob): 执行态禁止读经验 Wiki。


INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")
[[ -z "$FILE" ]] && FILE=$(echo "$INPUT" | json_get "path")
PAT=$(echo "$INPUT" | json_get "pattern")
GLOB=$(echo "$INPUT" | json_get "glob_pattern")

is_wiki_target() {
  local t="$1"
  [[ -z "$t" ]] && return 1
  echo "$t" | grep -qE '(^|/)\.aegis/wiki(/|$)|(^|/)\.claude/\.aegis/wiki(/|$)'
}

# Evolution inference has no task-summary record. Do not infer permission
# from an empty runs directory; leave the route before maintaining Wiki.
evolution_active=false
if [[ -n "${AEGIS_EVOLUTION_ID:-}${AEGIS_ITERATION:-}${AEGIS_CASE_ID:-}" ]]; then
  evolution_active=true
fi
if [[ "$evolution_active" == true ]]; then
  if is_wiki_target "$FILE" || is_wiki_target "$PAT" || is_wiki_target "$GLOB" ||
     printf '%s\n' "$FILE" "$PAT" "$GLOB" | grep -qE '(^|/)_grading(/|$)'; then
    json_deny "演化执行期间禁止读取经验 Wiki 与私有评分材料。维护 Wiki 前退出当前 case 路由。"
    exit 0
  fi
fi
is_wiki_target "$FILE" || is_wiki_target "$PAT" || is_wiki_target "$GLOB" || exit 0

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
if [[ -d "$ROOT/.claude/.aegis/runs" || -d "$ROOT/.claude/workflows" ]]; then
  FRAMEWORK_DIR="$ROOT/.claude"
elif [[ -d "$ROOT/.aegis" || -d "$ROOT/workflows" || -d "$ROOT/hooks" ]]; then
  FRAMEWORK_DIR="$ROOT"
elif [[ -d "$ROOT/.claude" ]]; then
  FRAMEWORK_DIR="$ROOT/.claude"
else
  FRAMEWORK_DIR="$ROOT"
fi

RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
records=()
if [[ -d "$RUN_DIR" ]]; then
  shopt -s nullglob
  for record in "$RUN_DIR"/*.md; do
    grep -q '<!-- aegis:sample-fixture -->' "$record" 2>/dev/null && continue
    records+=("$record")
  done
  shopt -u nullglob
fi

[[ ${#records[@]} -eq 0 ]] && exit 0

blocked=false
for record in "${records[@]}"; do
  _st="$(aegis_record_state "$record" || true)"
  case "$_st" in
    ANALYZING|PLANNING|EXECUTING|VALIDATING) blocked=true; break ;;
  esac
  if grep -qE '任务状态[[:space:]]*\|[[:space:]]*(ANALYZING|PLANNING|EXECUTING|VALIDATING)[[:space:]]*(\||$)' "$record" 2>/dev/null; then
    blocked=true
    break
  fi
done

[[ "$blocked" == true ]] || exit 0

json_deny "执行态禁止读经验 Wiki。ANALYZING/PLANNING/EXECUTING/VALIDATING 期间只使用已核准 Skill。Wiki 交给 wiki-maintain / add-capability / add-pattern。"
exit 0
    ;;

  graphify-hook-guard)
# PreToolUse: graphify 优先 — Read/Glob/Grep/Bash 搜索前注入强制提示


cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

aegis_load_graphify_env

MODE="${1:-read}"
INPUT="$(cat)"

[[ -f "${GRAPHIFY_OUT}/graph.json" ]] || exit 0

NUDGE_READ='MANDATORY: .claude/graphify/graph.json 已存在。禁止直接 Read/Glob 探索代码库。必须先执行 `graphify query "<问题>"`（或 explain/path）。图谱已 orient 后，才允许 Read 具体行号。子 agent 同样遵守。'

NUDGE_SEARCH='MANDATORY: .claude/graphify/graph.json 已存在。禁止直接 Grep/rg/find。必须先执行 `graphify query "<问题>"`。仅在图谱不足时再用 Grep 验证具体行。'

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
    ;;

  graphify-pre-edit-context)
# PreToolUse (Write|Edit|MultiEdit): 改业务代码前自动注入 graphify 图谱上下文


INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")
[[ -z "$FILE" ]] && exit 0

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

aegis_load_graphify_env

# 仅 Java 业务源码
case "$FILE" in
  */src/main/java/*.java) ;;
  *) exit 0 ;;
esac

[[ -f "${GRAPHIFY_OUT}/graph.json" ]] || exit 0

CLASS="$(basename "$FILE" .java)"
BIN="$(aegis_graphify_bin || true)"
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

规则：若还需查调用链，用 graphify query/path；改完后图谱会自动增量更新。"

json_context "$MSG" "PreToolUse"
exit 0
    ;;

  "")
    case "$(printf '%s' "$payload" | json_get "tool_name")" in
      Bash)
        run_leaf pre-commit-task
        run_leaf pre-tool-bash-guard
        run_leaf graphify-hook-guard search
        ;;
      Write|Edit|MultiEdit)
        run_leaf raw-trace-guard
        run_leaf learning-complete-guard
        run_leaf pre-plan-write-guard
        run_leaf xml-write-guard
        run_leaf graphify-pre-edit-context
        ;;
      Grep)
        run_leaf wiki-exec-guard
        run_leaf graphify-hook-guard grep
        ;;
      Read|Glob)
        run_leaf wiki-exec-guard
        run_leaf graphify-hook-guard read
        ;;
    esac
    if [[ -n "$last_json" ]]; then
      printf '%s' "$last_json"
    fi
    ;;
esac

