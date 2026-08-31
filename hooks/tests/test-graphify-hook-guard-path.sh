#!/usr/bin/env bash
# graphify-env 必须按脚本目录 source，git 根在框架仓（无 .claude/hooks）时也不能炸。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/graphify-hook-guard.sh"

fail=0
out=$(cd "$ROOT" && echo '{}' | bash "$HOOK" read 2>&1) || status=$?
status=${status:-0}
if [[ "$status" -ne 0 ]]; then
  echo "FAIL: 框架仓根执行 hook-guard 应 exit 0，实际 $status"
  printf '%s\n' "$out"
  fail=1
elif printf '%s' "$out" | grep -q 'No such file or directory'; then
  echo "FAIL: 仍在 source 相对路径 .claude/hooks/graphify-env.sh"
  fail=1
else
  echo "PASS: 框架仓根可 source graphify-env.sh"
fi

if [[ "$fail" -ne 0 ]]; then
  exit 1
fi
echo "All graphify-hook-guard path smoke tests passed."
