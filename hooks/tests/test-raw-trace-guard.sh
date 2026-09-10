#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
GUARD="$ROOT/hooks/raw-trace-guard.sh"

assert_deny() {
  local out="$1"
  local label="$2"
  if ! echo "$out" | grep -q 'permissionDecision":"deny'; then
    echo "FAIL: expected deny for $label"
    echo "$out"
    exit 1
  fi
  echo "PASS: deny — $label"
}

assert_allow() {
  local out="$1"
  local label="$2"
  if echo "$out" | grep -q 'permissionDecision":"deny'; then
    echo "FAIL: expected allow for $label"
    echo "$out"
    exit 1
  fi
  echo "PASS: allow — $label"
}

out=$(printf '{"file_path":"/tmp/proj/.aegis/runs/raw/T-001/trace.jsonl"}' | bash "$GUARD" || true)
assert_deny "$out" "existing raw trace edit blocked"

out=$(printf '{"file_path":"/tmp/proj/.claude/.aegis/runs/raw/T-001/trace.jsonl"}' | bash "$GUARD" || true)
assert_deny "$out" "business raw trace edit blocked"

out=$(printf '{"file_path":"/tmp/proj/src/Foo.java"}' | bash "$GUARD" || true)
assert_allow "$out" "normal business file allowed"

echo "All raw trace guard tests passed."
