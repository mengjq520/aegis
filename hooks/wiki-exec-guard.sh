#!/usr/bin/env bash
# PreToolUse (Read|Grep|Glob): 执行态禁止读经验 Wiki。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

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
  if grep -qE '任务状态[[:space:]]*\|[[:space:]]*(ANALYZING|PLANNING|EXECUTING|VALIDATING)[[:space:]]*(\||$)' "$record" 2>/dev/null; then
    blocked=true
    break
  fi
done

[[ "$blocked" == true ]] || exit 0

json_deny "执行态禁止读经验 Wiki。ANALYZING/PLANNING/EXECUTING/VALIDATING 期间只使用已核准 Skill。Wiki 交给 wiki-maintain / add-capability / add-pattern。"
exit 0
