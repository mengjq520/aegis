#!/usr/bin/env bash
# Smoke test: Git and destructive Bash hard gates.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-tool-bash-guard.sh"

run_guard() {
  local command="$1"
  printf '{"command":"%s"}' "$command" | bash "$HOOK" 2>&1 || true
}

assert_block() {
  local out="$1"
  local label="$2"
  local needle="$3"
  if ! echo "$out" | grep -q "$needle"; then
    echo "FAIL: expected block for $label"
    echo "$out"
    exit 1
  fi
  echo "PASS: block — $label"
}

assert_allow() {
  local out="$1"
  local label="$2"
  if [[ -n "$out" ]]; then
    echo "FAIL: expected allow for $label"
    echo "$out"
    exit 1
  fi
  echo "PASS: allow — $label"
}

assert_allow "$(run_guard "git status")" "read-only Git status"
assert_allow "$(run_guard "skills/git-commit-workflow/script/git-commit.sh -f /tmp/message")" "approved commit workflow"
assert_block "$(run_guard "git commit -m direct")" "direct commit" "GIT-COMMIT-GUARD"
assert_block "$(run_guard "git commit -F /tmp/message")" "direct commit with message file" "GIT-COMMIT-GUARD"
assert_block "$(run_guard "git push --force origin feature")" "force push" "GIT-SAFETY-GUARD"
assert_block "$(run_guard "skills/git-commit-workflow/script/git-commit.sh -f /tmp/message && git push --force origin feature")" "chained workflow bypass" "GIT-SAFETY-GUARD"
assert_block "$(run_guard "git push origin main")" "protected branch push" "GIT-SAFETY-GUARD"
assert_block "$(run_guard "git commit --no-verify -m bypass")" "hook bypass" "GIT-SAFETY-GUARD"
assert_block "$(run_guard "git reset --hard origin/main")" "destructive Git reset" "GIT-SAFETY-GUARD"
assert_block "$(run_guard "git clean -fd")" "destructive Git clean" "GIT-SAFETY-GUARD"
assert_block "$(run_guard "rm -rf /tmp/aegis-hard-gate-smoke")" "forced recursive deletion" "RM-RECURSIVE-GUARD"
assert_block "$(run_guard "rm -r /tmp/aegis-hard-gate-smoke")" "recursive deletion" "RM-RECURSIVE-GUARD"
assert_block "$(run_guard "psql -c 'DROP TABLE customer'")" "destructive database command" "DATABASE-SAFETY-GUARD"
assert_block "$(run_guard "mysql -e 'DELETE FROM customer WHERE id=1'")" "direct database mutation" "DATABASE-SAFETY-GUARD"
assert_allow "$(run_guard "psql -c 'SELECT 1'")" "read-only database command"

echo "All pre-tool Bash hard-gate smoke tests passed."
