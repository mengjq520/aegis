#!/usr/bin/env bash
# settings.json 事件入口 + 分发短路。
set -euo pipefail

echo "===== settings-matchers ====="
(
set -euo pipefail
# Smoke test: write-related PreToolUse/PostToolUse still cover MultiEdit,
# and settings.json only registers event scripts.

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SETTINGS="$ROOT/settings.json"
PRE_TOOL="$ROOT/hooks/pre-tool.sh"
POST_TOOL="$ROOT/hooks/post-tool.sh"

fail=0

check_event_registered() {
  local event="$1"
  if ! grep -q "hooks/${event}.sh" "$SETTINGS"; then
    echo "FAIL: settings.json missing event script '${event}.sh'"
    fail=1
    return
  fi
  echo "PASS: settings.json registers '${event}.sh'"
}

check_matcher_covers_multiedit() {
  local event="$1"
  local matcher
  matcher=$(python3 -c "
import json, sys
with open('$SETTINGS', encoding='utf-8') as f:
    data = json.load(f)
needle = '$event'.replace('PreToolUse', 'pre-tool').replace('PostToolUse', 'post-tool')
for entry in data.get('hooks', {}).get('$event', []):
    for hook in entry.get('hooks', []):
        if needle in hook.get('command', ''):
            print(entry.get('matcher', '.*'))
            sys.exit(0)
print('__NOT_FOUND__')
")
  if [[ "$matcher" == "__NOT_FOUND__" ]]; then
    echo "FAIL: event script for $event not found in settings.json"
    fail=1
    return
  fi
  if [[ "$matcher" != ".*" && "$matcher" != *"MultiEdit"* ]]; then
    echo "FAIL: matcher for $event is '$matcher', missing MultiEdit"
    fail=1
    return
  fi
  echo "PASS: matcher for $event covers MultiEdit ('$matcher')"
}

check_leaf_routed() {
  local file="$1"
  local leaf="$2"
  if ! grep -q "$leaf" "$file"; then
    echo "FAIL: $(basename "$file") does not contain $leaf"
    fail=1
    return
  fi
  echo "PASS: $(basename "$file") contains $leaf"
}

command_count=$(python3 -c "
import json
with open('$SETTINGS', encoding='utf-8') as f:
    data = json.load(f)
n = 0
for entries in data.get('hooks', {}).values():
    for entry in entries:
        n += len(entry.get('hooks', []))
print(n)
")
if [[ "$command_count" -ne 5 ]]; then
  echo "FAIL: settings.json should register 5 hook commands, found $command_count"
  fail=1
else
  echo "PASS: settings.json registers 5 hook commands"
fi

check_event_registered session
check_event_registered user-prompt
check_event_registered pre-tool
check_event_registered post-tool
check_event_registered stop

check_matcher_covers_multiedit PreToolUse
check_matcher_covers_multiedit PostToolUse

check_leaf_routed "$PRE_TOOL" learning-complete-guard
check_leaf_routed "$PRE_TOOL" pre-plan-write-guard
check_leaf_routed "$PRE_TOOL" xml-write-guard
check_leaf_routed "$PRE_TOOL" graphify-pre-edit-context
check_leaf_routed "$POST_TOOL" post-tool-write-reminder
check_leaf_routed "$POST_TOOL" graphify-post-edit-update

if [[ "$fail" -ne 0 ]]; then
  exit 1
fi

echo "All settings matcher smoke tests passed."
)

echo "===== event-dispatch ====="
(
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PRE="$ROOT/hooks/pre-tool.sh"
POST="$ROOT/hooks/post-tool.sh"
SESSION="$ROOT/hooks/session.sh"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-invoke.XXXXXX")"
export AEGIS_RUNS_DIR="$RUN_DIR"
export CLAUDE_PROJECT_DIR="$ROOT"

cleanup() { rm -rf "$RUN_DIR"; }
trap cleanup EXIT

cat >"$RUN_DIR/T-001.md" <<'EOF'
| 任务状态 | EXECUTING |
EOF

payload='{"hook_event_name":"PostToolUse","tool_name":"Read","tool_input":{"file_path":"/tmp/x"},"tool_result":"ok"}'
printf '%s' "$payload" | bash "$POST" post-tool-trace-capture

trace_file="$RUN_DIR/raw/T-001/trace.jsonl"
if [[ ! -f "$trace_file" ]]; then
  echo "FAIL: post-tool leaf did not capture trace"
  exit 1
fi
echo "PASS: post-tool leaf captures trace"

printf '%s' "$payload" | bash "$POST"
if [[ ! -f "$trace_file" ]]; then
  echo "FAIL: post-tool event did not capture trace"
  exit 1
fi
echo "PASS: post-tool event dispatches trace capture"

deny_payload='{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":"/tmp/proj/.aegis/runs/raw/T-001/trace.jsonl"}}'
deny_out="$(printf '%s' "$deny_payload" | bash "$PRE" || true)"
if ! printf '%s' "$deny_out" | grep -q 'permissionDecision":"deny'; then
  echo "FAIL: pre-tool Write on raw trace should deny"
  echo "$deny_out"
  exit 1
fi
echo "PASS: pre-tool Write deny short-circuits on raw-trace-guard"

force_payload='{"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":{"command":"git push --force origin main"}}'
force_rc=0
force_err="$(mktemp)"
set +e
printf '%s' "$force_payload" | bash "$PRE" >/dev/null 2>"$force_err"
force_rc=$?
set -e
if [[ "$force_rc" -ne 2 ]]; then
  echo "FAIL: pre-tool Bash force-push should exit 2, got $force_rc"
  cat "$force_err"
  rm -f "$force_err"
  exit 1
fi
if ! grep -q 'Force Push is blocked' "$force_err"; then
  echo "FAIL: pre-tool Bash force-push should explain the block"
  cat "$force_err"
  rm -f "$force_err"
  exit 1
fi
rm -f "$force_err"
echo "PASS: pre-tool Bash exit 2 propagates from bash-guard"

unknown_rc=0
set +e
printf '%s' '{"tool_name":"UnknownTool"}' | bash "$PRE"
unknown_rc=$?
set -e
if [[ "$unknown_rc" -ne 0 ]]; then
  echo "FAIL: unknown tool should no-op with exit 0, got $unknown_rc"
  exit 1
fi
echo "PASS: unknown pre-tool is a no-op"

session_out="$(printf '%s' '{"source":"startup"}' | bash "$SESSION")"
if ! printf '%s' "$session_out" | grep -q 'Aegis 开发环境已就绪'; then
  echo "FAIL: session event should print session banner"
  echo "$session_out"
  exit 1
fi
echo "PASS: session event dispatches session-start"
)

