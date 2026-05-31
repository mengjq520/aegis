#!/usr/bin/env bash
# PreToolUse (Bash): git commit 前展示 staged 文件
set -euo pipefail

INPUT=$(cat)
CMD=$(echo "$INPUT" | jq -r '.tool_input.command // empty')

if echo "$CMD" | grep -qE '^git commit'; then
  echo '[Pre-commit] Staged files:'
  git diff --name-only --cached 2>/dev/null | head -20
fi
