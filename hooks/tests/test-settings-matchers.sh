#!/usr/bin/env bash
# Smoke test: write-related PreToolUse/PostToolUse matchers must include MultiEdit.
# Regression guard for F02 — MultiEdit must not bypass pre-plan-write-guard.sh.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
# Git Bash 下 $ROOT 为 /e/... 风格, Python 的 open() 无法解析, 转成 E:/ 混合路径
SETTINGS="$(cygpath -m "$ROOT/settings.json" 2>/dev/null || echo "$ROOT/settings.json")"

fail=0

check_matcher_covers_multiedit() {
  local hook_name="$1"
  local matcher
  matcher=$(python3 -c "
import json, sys
with open('$SETTINGS', encoding='utf-8') as f:
    data = json.load(f)
for event in ('PreToolUse', 'PostToolUse'):
    for entry in data.get('hooks', {}).get(event, []):
        for hook in entry.get('hooks', []):
            if '$hook_name' in hook.get('command', ''):
                print(entry.get('matcher', ''))
                sys.exit(0)
print('__NOT_FOUND__')
")
  if [[ "$matcher" == "__NOT_FOUND__" ]]; then
    echo "FAIL: hook command containing '$hook_name' not found in settings.json"
    fail=1
    return
  fi
  if [[ "$matcher" != *"MultiEdit"* ]]; then
    echo "FAIL: matcher for '$hook_name' is '$matcher', missing MultiEdit"
    fail=1
    return
  fi
  echo "PASS: matcher for '$hook_name' covers MultiEdit ('$matcher')"
}

check_matcher_covers_multiedit "pre-plan-write-guard.sh"
check_matcher_covers_multiedit "xml-write-guard.sh"
check_matcher_covers_multiedit "graphify-pre-edit-context.sh"
check_matcher_covers_multiedit "post-tool-write-reminder.sh"
check_matcher_covers_multiedit "graphify-post-edit-update.sh"

if [[ "$fail" -ne 0 ]]; then
  exit 1
fi

echo "All settings matcher smoke tests passed."
