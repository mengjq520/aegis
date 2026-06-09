#!/usr/bin/env bash
# PostToolUse (Write|Edit): remind validation and run-record updates.
set -euo pipefail

INPUT=$(cat)
FILE=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')

case "$FILE" in
  */agents/*|*/skills/*|*/workflows/*|*/hooks/*|*/rules/*|*/commands/*|*/.aegis/*)
    echo '[Reminder] Aegis source asset edited. Confirm related command/workflow/hook paths still match business flow.'
    ;;
  *.xml)
    echo '[Warning] XML file touched. Confirm encoding risk before editing.'
    ;;
  *)
    if ls .aegis/runs/*.md >/dev/null 2>&1; then
      echo '[Reminder] Update .aegis/runs/<task_id>.md with changed files, verification, and review results.'
    fi
    ;;
esac
