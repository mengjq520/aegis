#!/usr/bin/env bash
# 在业务仓 .claude/hooks 与框架源码 hooks/ 两种布局下解析并执行 Hook。
set -euo pipefail

name="${1:?hook file name required}"
root="${CLAUDE_PROJECT_DIR:-}"
if [[ -z "$root" ]]; then
  root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
fi

for candidate in "$root/.claude/hooks/$name" "$root/hooks/$name"; do
  if [[ -f "$candidate" ]]; then
    exec bash "$candidate"
  fi
done

exit 0
