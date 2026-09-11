#!/usr/bin/env bash
# PostToolUse (Bash): after successful git push, mark active task pushed and archive it.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

read_hook_input() {
  if [[ -n "${CLAUDE_HOOK_INPUT:-}" ]]; then
    printf '%s' "${CLAUDE_HOOK_INPUT}"
    return 0
  fi
  if [[ ! -t 0 ]]; then
    cat
    return 0
  fi
  return 1
}

INPUT="$(read_hook_input || true)"
[[ -n "$INPUT" ]] || exit 0

TOOL_NAME="$(printf '%s' "$INPUT" | json_get "tool_name")"
[[ "$TOOL_NAME" == "Bash" ]] || exit 0

CMD="$(printf '%s' "$INPUT" | json_get "command")"
[[ -n "$CMD" ]] || exit 0

if ! printf '%s' "$CMD" | grep -qE '(^|[;&|[:space:]])git[[:space:]]+push([[:space:]]|$)'; then
  exit 0
fi
if printf '%s' "$CMD" | grep -qE 'git[[:space:]]+push.*(--dry-run|-n)([[:space:]]|$)'; then
  exit 0
fi

if printf '%s' "$INPUT" | grep -qE '"interrupted"[[:space:]]*:[[:space:]]*true'; then
  exit 0
fi

ROOT_DIR="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
FRAMEWORK_DIR="$(aegis_framework_dir "$ROOT_DIR")"
RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
[[ -d "$RUN_DIR" ]] || exit 0

cd "$ROOT_DIR" 2>/dev/null || exit 0
if git rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
  ahead="$(git rev-list --count '@{u}..HEAD' 2>/dev/null || echo 1)"
  [[ "${ahead:-1}" == "0" ]] || exit 0
fi

task_id="$(aegis_read_active_task "$RUN_DIR")"
if [[ -z "$task_id" ]]; then
  task_id="${AEGIS_TASK_ID:-}"
fi
[[ -n "$task_id" ]] || exit 0

record="$(aegis_find_run_record "$RUN_DIR" "$task_id")" || exit 0
aegis_mark_record_pushed "$record"
aegis_archive_run_record "$RUN_DIR" "$task_id" >/dev/null || exit 0

echo "[AEGIS] 已推送，运行记录 ${task_id} 已归档到 runs/archive/"
exit 0
