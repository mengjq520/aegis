#!/usr/bin/env bash
# PostToolUse (Write|Edit): Aegis 资产路径提醒
set -euo pipefail

INPUT=$(cat)
FILE=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')

case "$FILE" in
  */agents/*|*/skills/*|*/workflows/*|*/hooks/*|*/.claude/*)
    echo '[Reminder] Aegis asset edited. Run: bin/aegis validate'
    ;;
  *.xml)
    echo '[Warning] XML file touched. Use xml-encoding-safe-edit skill (see CLAUDE.md policy).'
    ;;
esac
