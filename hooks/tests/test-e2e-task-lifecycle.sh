#!/usr/bin/env bash
# E2E smoke: plan gate -> development release -> delivery gates -> commit release.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
WRITE_HOOK="$ROOT/hooks/pre-plan-write-guard.sh"
COMMIT_HOOK="$ROOT/hooks/pre-commit-task.sh"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-e2e-runs.XXXXXX")"
export AEGIS_RUNS_DIR="$RUN_DIR"
RECORD="$RUN_DIR/0000-E2E-TASK-LIFECYCLE.md"
BUSINESS_FILE="$ROOT/src/e2e-smoke/Service.java"

cleanup() { rm -rf "$RUN_DIR"; }
trap cleanup EXIT

write_record() {
  local plan="$1"
  local pattern="$2"
  local verification="$3"
  local review="$4"
  local backfill="$5"
  local evidence="$6"
  local completed="$7"
  local task_state="$8"
  local verification_row="|           |      |      |"
  local backfill_result="是否已回填：否"

  if [[ "$evidence" == "yes" ]]; then
    verification_row="| bash e2e-smoke | pass | lifecycle gates verified |"
  fi
  if [[ "$backfill" == "done" ]]; then
    backfill_result="是否已回填：是"
  fi

  cat >"$RECORD" <<EOF
# E2E task lifecycle smoke

## 基本信息
| 字段 | 内容 |
| 任务状态 | ${task_state} |
| 当前阶段 | 端到端闭环冒烟 |

## 用户确认记录
- 用户确认计划 | ${plan}
- Pattern 选用确认 | ${pattern}
- P0已确认放行 | pending

## 阶段状态
| 阶段 | 状态 |
| 验证结果 | ${verification} |
| 代码审查 | ${review} |
| 回填任务单 | ${backfill} |

${backfill_result}

## 度量（Metrics）
| 指标 | 值 | 说明 |
| completed | ${completed} | |
| verification_skipped | no | |
| p0_count | 0 | |
| p1_count | 0 | |
| gate_bypassed | 0 | |

## 验证记录
| 命令/方式 | 结果 | 说明 |
| --------- | ---- | ---- |
${verification_row}

## 审查记录
| 等级 | 问题 | 处理状态 |
| P0 | | |

## 变更契约
- AC 跳过原因：e2e 冒烟

## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
EOF
  touch "$RECORD"
}

run_write_guard() {
  printf '{"file_path":"%s"}' "$BUSINESS_FILE" | bash "$WRITE_HOOK" || true
}

run_commit_guard() {
  printf '{"command":"git commit -m e2e-smoke"}' | bash "$COMMIT_HOOK" || true
}

assert_deny() {
  local out="$1"
  local label="$2"
  local needle="$3"
  if ! echo "$out" | grep -q 'permissionDecision":"deny'; then
    echo "FAIL: expected deny for $label"
    echo "$out"
    exit 1
  fi
  if ! echo "$out" | grep -q "$needle"; then
    echo "FAIL: deny reason missing '$needle' for $label"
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

# 1. No confirmed plan: business development cannot start.
write_record "pending" "pending" "pending" "pending" "pending" "no" "no" "PLANNING"
assert_deny "$(run_write_guard)" "plan gate" "计划尚未确认"

# 2. Plan and Pattern confirmed: development can proceed, delivery cannot.
write_record "done" "done（不采用）" "pending" "pending" "pending" "no" "no" "EXECUTING"
assert_allow "$(run_write_guard)" "development release"
assert_deny "$(run_commit_guard)" "unfinished delivery stages" "验证结果"

# 3. Stages marked done but no verification evidence: commit remains blocked.
write_record "done" "done（不采用）" "done" "done" "done" "no" "no" "WAITING_GATE"
assert_deny "$(run_commit_guard)" "missing verification evidence" "验证证据"

# 4. Verification, review and backfill evidence complete: commit check is released.
write_record "done" "done（不采用）" "done" "done" "done" "yes" "yes" "COMPLETED"
assert_allow "$(run_commit_guard)" "end-to-end lifecycle complete"

echo "All end-to-end task lifecycle smoke tests passed."
