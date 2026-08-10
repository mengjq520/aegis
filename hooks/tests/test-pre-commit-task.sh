#!/usr/bin/env bash
# Smoke test: pre-commit-task verification evidence + P0 release gate
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-commit-task.sh"
RUN_DIR="$ROOT/.aegis/runs"
mkdir -p "$RUN_DIR"
RECORD="$RUN_DIR/RW-ZZZZ-COMMIT-SMOKE.md"

cleanup() { rm -f "$RECORD"; }
trap cleanup EXIT

run_hook() {
  printf '{"command":"git commit"}' | bash "$HOOK" || true
}

assert_deny() {
  local out="$1"
  local label="$2"
  local needle="${3:-}"
  if ! echo "$out" | grep -q 'permissionDecision":"deny"'; then
    echo "FAIL: expected deny for $label"
    echo "$out"
    exit 1
  fi
  if [[ -n "$needle" ]] && ! echo "$out" | grep -q "$needle"; then
    echo "FAIL: deny reason missing '$needle' for $label"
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

base_gates() {
  cat <<EOF
## 基本信息
| 字段 | 内容 |
| 当前阶段 | in-progress |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
- P0已确认放行 | pending
## 阶段状态
| 阶段 | 状态 |
| 验证结果 | done |
| 代码审查 | done |
| 回填任务单 | done |
## 度量（Metrics）
| 指标 | 值 | 说明 |
| verification_skipped | no | |
| p0_count | 0 | |
| 是否已回填：是
EOF
}

# 1) 验证 done 但无证据 → deny 验证证据
{
  base_gates
  cat <<EOF
## 验证记录
| 命令/方式 | 结果 | 说明 |
| --------- | ---- | ---- |
|           |      |      |
## 审查记录
| 等级 | 问题 | 处理状态 |
| P0 | | |
EOF
} >"$RECORD"
touch "$RECORD"
assert_deny "$(run_hook)" "no verify evidence" "验证证据"

# 2) 有验证实操行 → allow
{
  base_gates
  cat <<EOF
## 验证记录
| 命令/方式 | 结果 | 说明 |
| mvn test -Dtest=Foo | pass | ok |
## 审查记录
| 等级 | 问题 | 处理状态 |
| P0 | | |
EOF
} >"$RECORD"
touch "$RECORD"
assert_allow "$(run_hook)" "verify row present"

# 3) skipped=yes 无原因 → deny
{
  base_gates
  cat <<EOF
## 度量（Metrics）
| 指标 | 值 | 说明 |
| verification_skipped | yes | |
| p0_count | 0 | |
## 验证记录
| 命令/方式 | 结果 | 说明 |
| --------- | ---- | ---- |
EOF
} >"$RECORD"
# need full gates again - overwrite carefully
cat >"$RECORD" <<EOF
## 基本信息
| 当前阶段 | in-progress |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
## 阶段状态
| 验证结果 | done |
| 代码审查 | done |
| 回填任务单 | done |
是否已回填：是
## 度量（Metrics）
| 指标 | 值 | 说明 |
| verification_skipped | yes | |
| p0_count | 0 | |
## 验证记录
| 命令/方式 | 结果 | 说明 |
EOF
touch "$RECORD"
assert_deny "$(run_hook)" "skip without reason" "验证跳过原因"

# 4) skipped=yes 有原因 → allow
cat >"$RECORD" <<EOF
## 基本信息
| 当前阶段 | in-progress |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
## 阶段状态
| 验证结果 | done |
| 代码审查 | done |
| 回填任务单 | done |
是否已回填：是
## 度量（Metrics）
| 指标 | 值 | 说明 |
| verification_skipped | yes | 无单测基建 |
| p0_count | 0 | |
## 验证记录
| 命令/方式 | 结果 | 说明 |
EOF
touch "$RECORD"
assert_allow "$(run_hook)" "skip with reason"

# 5) p0_count>0 未放行 → deny
cat >"$RECORD" <<EOF
## 基本信息
| 当前阶段 | in-progress |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
- P0已确认放行 | pending
## 阶段状态
| 验证结果 | done |
| 代码审查 | done |
| 回填任务单 | done |
是否已回填：是
## 度量（Metrics）
| 指标 | 值 | 说明 |
| verification_skipped | no | |
| p0_count | 2 | |
## 验证记录
| 命令/方式 | 结果 | 说明 |
| mvn test | pass | ok |
EOF
touch "$RECORD"
assert_deny "$(run_hook)" "p0 without release" "P0放行确认"

# 6) p0 已放行 → allow
cat >"$RECORD" <<EOF
## 基本信息
| 当前阶段 | in-progress |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
- P0已确认放行 | done
## 阶段状态
| 验证结果 | done |
| 代码审查 | done |
| 回填任务单 | done |
是否已回填：是
## 度量（Metrics）
| 指标 | 值 | 说明 |
| verification_skipped | no | |
| p0_count | 2 | |
## 验证记录
| 命令/方式 | 结果 | 说明 |
| mvn test | pass | ok |
EOF
touch "$RECORD"
assert_allow "$(run_hook)" "p0 released"

echo "All pre-commit-task smoke tests passed."
