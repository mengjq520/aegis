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

  pre-plan-write-guard)
# PreToolUse (Write|Edit|MultiEdit): 只拦截 risk.yml 的 HIGH。LOW 和未命中路径放行。


INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")
[[ -z "$FILE" ]] && exit 0

# Windows / Git Bash 路径与 git 的正斜杠前缀对齐
if [[ "$FILE" == *"\\"* ]]; then
  FILE="${FILE//"\\"/"/"}"
fi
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

# 风险分级只读 workflows/policies/risk.yml。LOW 和未命中放行，HIGH 要「高风险已确认」。
RISK_POLICY=""
for _policy in "$FRAMEWORK_DIR/workflows/policies/risk.yml" "$ROOT/workflows/policies/risk.yml"; do
  if [[ -f "$_policy" ]]; then
    RISK_POLICY="$_policy"
    break
  fi
done
if [[ -z "$RISK_POLICY" ]]; then
  echo "[RISK] 找不到 workflows/policies/risk.yml，拒绝按未分级路径写入。" >&2
  exit 2
fi
RISK_HIT="$(FILE="$FILE" ROOT="$ROOT" FRAMEWORK_DIR="$FRAMEWORK_DIR" RISK_POLICY="$RISK_POLICY" python3 - <<'PY'
import os, re, sys
path = os.environ["FILE"]
roots = [os.environ["ROOT"], os.environ["FRAMEWORK_DIR"]]
text = open(os.environ["RISK_POLICY"], encoding="utf-8").read().splitlines()
level = None
groups = {"LOW": [], "HIGH": []}
for line in text:
    if line.startswith("  LOW:") or line.startswith("  MEDIUM:") or line.startswith("  HIGH:"):
        level = line.strip().rstrip(":")
        continue
    if level in groups and line.startswith("      - "):
        groups[level].append(line.split("- ", 1)[1].strip().strip('"').strip("'"))

def glob_match(pattern, rel):
    rel = rel.replace("\\", "/")
    i, out = 0, ""
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.search("(?:^|/)" + out + "$", rel) is not None

def matched(pattern):
    for base in roots:
        if not base:
            continue
        rel = os.path.relpath(path, base).replace("\\", "/")
        if not rel.startswith("..") and glob_match(pattern, rel):
            return True
    return False

def reason(pattern):
    p = pattern.lower()
    if any(k in p for k in ("sql", "migration", "flyway", "liquibase")):
        return "数据库迁移/SQL 文件"
    if any(k in p for k in (".env", "application-prod")):
        return "生产环境配置"
    if any(k in p for k in ("security", "auth", "permission")):
        return "安全/鉴权模块"
    return "高风险文件"

for pattern in groups["LOW"]:
    if matched(pattern):
        print("LOW")
        sys.exit(0)
for pattern in groups["HIGH"]:
    if matched(pattern):
        print("HIGH\t" + reason(pattern))
        sys.exit(0)
print("NONE")
PY
)"
case "$RISK_HIT" in
  HIGH*) HIGH_RISK_REASON="${RISK_HIT#HIGH	}" ;;
  *) exit 0 ;;
esac

# 普通文件和框架文件放行。高风险路径必须在运行记录里写明「高风险已确认 | done」。
RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
selected_record=""
if [[ -d "$RUN_DIR" ]]; then
  shopt -s nullglob
  _high_records=("$RUN_DIR"/*.md)
  shopt -u nullglob
  if [[ ${#_high_records[@]} -gt 0 ]]; then
    selected_record="$(aegis_select_run_record "$RUN_DIR" || true)"
  fi
fi
if [[ -z "$selected_record" ]] || ! aegis_gate_done "$selected_record" high_risk; then
  json_deny "[HIGH RISK - ${HIGH_RISK_REASON}] 修改 SQL、生产配置或鉴权模块前，在运行记录写上「高风险已确认 | done」，并写明影响范围。见 workflows/policies/risk.yml"
  exit 0
fi
exit 0
    ;;

  pre-commit-task)
# PreToolUse (Bash): block git commit until run-record gates + evidence are satisfied.


INPUT=$(cat)
COMMAND=$(echo "$INPUT" | json_get "command")

if ! echo "$COMMAND" | grep -qE '(^git commit|git-commit\.sh)'; then
  exit 0
fi

BIZ_OUT="$(python3 "${SCRIPT_DIR}/check-biz-guard.py" 2>&1)" || {
  printf '%s\n' "$BIZ_OUT" >&2
  json_deny "${BIZ_OUT:-提交前业务门禁未通过}"
  exit 0
}
if [[ -n "$BIZ_OUT" ]]; then
  printf '%s\n' "$BIZ_OUT" >&2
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
  if printf '%s' "${HOOK_INPUT}" | python3 "${SCRIPT_DIR}/_safety.py" cleanup; then
    exit 0
  fi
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

  "")
    case "$(printf '%s' "$payload" | json_get "tool_name")" in
      Bash)
        run_leaf pre-commit-task
        run_leaf pre-tool-bash-guard
        ;;
      Write|Edit|MultiEdit)
        run_leaf raw-trace-guard
        run_leaf pre-plan-write-guard
        ;;
    esac
    if [[ -n "$last_json" ]]; then
      printf '%s' "$last_json"
    fi
    ;;
esac

