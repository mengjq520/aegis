#!/usr/bin/env bash
# Smoke: EXECUTING/VALIDATING 不得 Read/Grep 经验 Wiki；Skill 与 graphify 产物放行。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/wiki-exec-guard.sh"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-wiki-guard.XXXXXX")"
export AEGIS_RUNS_DIR="$RUN_DIR"
RECORD="$RUN_DIR/WG-SMOKE.md"

cleanup() { rm -rf "$RUN_DIR"; }
trap cleanup EXIT

write_record() {
  local status="$1"
  cat >"$RECORD" <<EOF
# wiki guard smoke

## 基本信息
| 字段 | 内容 |
| 任务状态 | ${status} |
| 当前阶段 | in-progress |
EOF
}

run_hook() {
  printf '%s' "$1" | bash "$HOOK" || true
}

assert_deny() {
  local out="$1"
  local label="$2"
  if ! echo "$out" | grep -q 'permissionDecision":"deny"'; then
    echo "FAIL: expected deny for $label"
    echo "$out"
    exit 1
  fi
  echo "PASS: deny — $label"
}

assert_allow() {
  local out="$1"
  local label="$2"
  if echo "$out" | grep -q 'permissionDecision":"deny"'; then
    echo "FAIL: expected allow for $label"
    echo "$out"
    exit 1
  fi
  echo "PASS: allow — $label"
}

write_record "EXECUTING"
assert_deny "$(run_hook '{"file_path":"/tmp/proj/.aegis/wiki/index.md"}')" \
  "EXECUTING Read wiki"

write_record "VALIDATING"
assert_deny "$(run_hook '{"path":"/tmp/proj/.claude/.aegis/wiki","pattern":"失败模式"}')" \
  "VALIDATING Grep wiki"

write_record "EXECUTING"
assert_allow "$(run_hook '{"file_path":"/tmp/proj/skills/git-commit/SKILL.md"}')" \
  "EXECUTING Read Skill"

rm -f "$RECORD"
assert_allow "$(run_hook '{"file_path":"/tmp/proj/.aegis/wiki/index.md"}')" \
  "no run record Read wiki"

write_record "FAILED"
assert_allow "$(run_hook '{"file_path":"/tmp/proj/.aegis/wiki/index.md"}')" \
  "FAILED Read wiki"

write_record "COMPLETED"
assert_allow "$(run_hook '{"file_path":"/tmp/proj/.aegis/wiki/index.md"}')" \
  "COMPLETED Read wiki"

write_record "EXECUTING"
assert_allow "$(run_hook '{"file_path":"/tmp/proj/graphify/GRAPH_REPORT.md"}')" \
  "EXECUTING Read graphify report"

rm -f "$RECORD"
export AEGIS_EVOLUTION_ID="fixture"
export AEGIS_ITERATION="1"
export AEGIS_CASE_ID="case1"
assert_deny "$(run_hook '{"file_path":"/tmp/proj/.aegis/wiki/index.md"}')" \
  "evolution without task summary Read wiki"
assert_deny "$(run_hook '{"file_path":"/tmp/proj/.aegis/runs/raw/evolutions/fixture/iter-001/_grading/case1.json"}')" \
  "evolution Read private grader"
assert_allow "$(run_hook '{"file_path":"/tmp/proj/skills/example/SKILL.md"}')" \
  "evolution Read Skill"
unset AEGIS_EVOLUTION_ID AEGIS_ITERATION AEGIS_CASE_ID
assert_allow "$(run_hook '{"file_path":"/tmp/proj/.aegis/wiki/index.md"}')" \
  "Wiki maintenance after leaving evolution route"

echo "All wiki-exec-guard tests passed."
