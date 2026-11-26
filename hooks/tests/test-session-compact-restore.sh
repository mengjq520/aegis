#!/usr/bin/env bash
# compact 时从磁盘注入 AEGIS.md；非 compact 必须静默退出。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/session-compact-restore.sh"

fail=0

out=$(cd "$ROOT" && echo '{"source":"startup"}' | bash "$HOOK")
if [[ -n "$out" ]]; then
  echo "FAIL: startup 不应注入政策"
  fail=1
else
  echo "PASS: startup 静默退出"
fi

out=$(cd "$ROOT" && echo '{"source":"compact"}' | bash "$HOOK")
if ! printf '%s' "$out" | grep -q '<policy id="aegis-policy">'; then
  echo "FAIL: compact 未注入 AEGIS.md 政策块"
  fail=1
else
  echo "PASS: compact 注入 AEGIS.md"
fi
if ! printf '%s' "$out" | grep -q 'common/git-convention.md'; then
  echo "FAIL: compact 未注入 rules/INDEX.md 正文"
  fail=1
else
  echo "PASS: compact 注入 rules/INDEX.md"
fi

if [[ "$fail" -ne 0 ]]; then
  exit 1
fi
echo "All session-compact-restore smoke tests passed."
