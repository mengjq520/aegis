#!/usr/bin/env bash
# PostToolUse (Write|Edit|MultiEdit): remind validation and run-record updates.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
if [[ -d "$ROOT/.claude" ]]; then
  AEGIS_DIR="$ROOT/.claude"
else
  AEGIS_DIR="$ROOT"
fi
RUN_DIR="$(aegis_runs_dir "$AEGIS_DIR")"

case "$FILE" in
  */.aegis/runs/*.md|*/.claude/.aegis/runs/*.md)
    if [[ "$FILE" != *"/archive/"* ]] && [[ -f "$FILE" ]]; then
      aegis_sync_active_task_from_record "$RUN_DIR" "$FILE"
    fi
    ;;
esac

case "$FILE" in
  */agents/*|*/skills/*|*/workflows/*|*/hooks/*|*/rules/*|*/commands/*|*/.aegis/*)
    echo '[Reminder] Aegis source asset edited. Confirm related command/workflow/hook paths still match business flow.'
    ;;
  *.xml)
    echo '[Warning] XML file touched. Confirm encoding risk before editing.'
    ;;
  *)
    if [[ -d "$RUN_DIR" ]] && ls "$RUN_DIR"/*.md >/dev/null 2>&1; then
      echo '[Reminder] Update .claude/.aegis/runs/<task_id>.md: changed files, AC verification evidence, and review conclusions (覆盖/偏离/未验证/未涉及).'
    fi
    ;;
esac
