#!/usr/bin/env bash
# PreToolUse (Write|Edit|MultiEdit): raw traces are append-only via hooks.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")
[[ -z "$FILE" ]] && exit 0

if echo "$FILE" | grep -qE '(^|/)\.aegis/runs/raw(/|$)|(^|/)\.claude/\.aegis/runs/raw(/|$)'; then
  json_deny "raw execution traces 不可变，禁止 Agent 直接 Write/Edit。请通过 Hook 自动追加，或使用 wiki-maintain / add-capability 只读分析。"
  exit 0
fi

exit 0
