#!/usr/bin/env bash
# PreToolUse：Bash/写/读闸门 + 提交闸门 + 端到端闭环。
set -euo pipefail

echo "===== pre-tool-bash-guard ====="
(
set -euo pipefail
# Smoke test: Git and destructive Bash hard gates.

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-tool.sh"

run_guard() {
  local command="$1"
  printf '{"command":"%s"}' "$command" | bash "$HOOK" pre-tool-bash-guard 2>&1 || true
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
assert_allow "$(run_guard "skills/git-commit/script/git-commit.sh -f /tmp/message")" "approved commit workflow"
assert_block "$(run_guard "git commit -m direct")" "direct commit" "GIT-COMMIT-GUARD"
assert_block "$(run_guard "git commit -F /tmp/message")" "direct commit with message file" "GIT-COMMIT-GUARD"
assert_block "$(run_guard "git push --force origin feature")" "force push" "GIT-SAFETY-GUARD"
assert_block "$(run_guard "skills/git-commit/script/git-commit.sh -f /tmp/message && git push --force origin feature")" "chained workflow bypass" "GIT-SAFETY-GUARD"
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
)

echo "===== pre-plan-write-guard ====="
(
set -euo pipefail
# 普通文件放行。SQL / 生产配置 / 鉴权路径没有「高风险已确认 | done」时拒绝。

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-tool.sh"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-write-runs.XXXXXX")"
export AEGIS_RUNS_DIR="$RUN_DIR"
BUSINESS_FILE="$ROOT/src/smoke/Service.java"
SQL_FILE="$ROOT/src/smoke/V1.sql"
mkdir -p "$(dirname "$BUSINESS_FILE")"

cleanup() {
  rm -f "$BUSINESS_FILE" "$SQL_FILE"
  rm -rf "$RUN_DIR"
  rmdir "$ROOT/src/smoke" 2>/dev/null || true
  rmdir "$ROOT/src" 2>/dev/null || true
}
trap cleanup EXIT

assert_deny() {
  local out="$1" label="$2"
  if ! echo "$out" | grep -q 'permissionDecision":"deny"'; then
    echo "FAIL: expected deny for $label"
    echo "$out"
    exit 1
  fi
  echo "PASS: deny — $label"
}

assert_allow() {
  local out="$1" label="$2"
  if echo "$out" | grep -q 'permissionDecision":"deny"'; then
    echo "FAIL: expected allow for $label"
    echo "$out"
    exit 1
  fi
  echo "PASS: allow — $label"
}

run_file() {
  printf '{"file_path":"%s"}' "$1" | bash "$HOOK" pre-plan-write-guard || true
}

assert_allow "$(run_file "$BUSINESS_FILE")" "ordinary java without a plan"
assert_allow "$(run_file "$ROOT/AEGIS.md")" "framework asset"
out="$(run_file "$SQL_FILE")"
assert_deny "$out" "sql without high-risk confirmation"
echo "$out" | grep -q '高风险已确认' || { echo "FAIL: deny reason missing 高风险已确认"; exit 1; }

cat >"$RUN_DIR/RW-HIGH.md" <<'EOF'
## 用户确认记录
- 高风险已确认 | done
影响范围：冒烟 SQL
EOF
assert_allow "$(run_file "$SQL_FILE")" "sql after high-risk confirmation"

echo "All pre-plan-write-guard smoke tests passed."
)

echo "===== pre-commit-task ====="
(
set -euo pipefail
# Smoke test: pre-commit-task verification evidence + P0 release gate

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-tool.sh"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-commit-runs.XXXXXX")"
export AEGIS_RUNS_DIR="$RUN_DIR"
RECORD="$RUN_DIR/RW-ZZZZ-COMMIT-SMOKE.md"
RECORD2="$RUN_DIR/RW-YYYY-COMMIT-SMOKE-2.md"
RECORD_HOTFIX="$RUN_DIR/hotfix-99999999.md"

cleanup() { rm -rf "$RUN_DIR"; }
trap cleanup EXIT

run_hook() {
  printf '{"command":"git commit"}' | bash "$HOOK" pre-commit-task || true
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

# 2b) 工时填报未 done 不得成为提交闸门（policies/delivery.yml 的 workload 是软策略：
#     触发点在提交之后，故刻意不做成 pre-commit 硬闸门；此断言防止将来被"顺手"加固）
{
  base_gates
  cat <<EOF
| 工时填报 | pending |
## 验证记录
| 命令/方式 | 结果 | 说明 |
| mvn test -Dtest=Foo | pass | ok |
## 审查记录
| 等级 | 问题 | 处理状态 |
| P0 | | |
EOF
} >"$RECORD"
touch "$RECORD"
assert_allow "$(run_hook)" "workload stage pending must not gate commit"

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

# --- F03 regression: 多条非样例运行记录且均无 in-progress 标记时应拒绝提交 ---
cat >"$RECORD" <<EOF
## 基本信息
| 当前阶段 | done |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
EOF
cat >"$RECORD2" <<EOF
## 基本信息
| 当前阶段 | done |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
EOF
touch "$RECORD" "$RECORD2"
# Earlier single-record checks intentionally pin the active task. Remove that
# fixture state so this case exercises the no-binding ambiguity branch.
rm -f "$RUN_DIR/.active-task"
out="$(run_hook)"
assert_deny "$out" "ambiguous multi-record on commit" ".active-task 未绑定有效任务"
rm -f "$RECORD2"

# --- 紧急路径可用性：hotfix 优先于其他并行 in-progress 任务 ---
cat >"$RECORD" <<EOF
## 基本信息
| 当前阶段 | in-progress |
## 用户确认记录
- 用户确认计划 | pending
EOF
cat >"$RECORD_HOTFIX" <<EOF
## 基本信息
| 当前阶段 | in-progress |
## 用户确认记录
- 问题确认：done
## 阶段状态
| 验证结果 | done |
| 代码审查 | done |
| 回填任务单 | skipped：无关联任务单 |
是否已回填：是
## 度量（Metrics）
| 指标 | 值 | 说明 |
| verification_skipped | no | |
| p0_count | 0 | |
## 变更契约
| 当前行为 | 接口 500 |
| 期望变化 | 恢复 200 |
| 验证 Profile | hotfix |
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 原故障不再复现 | 复现路径 |
## 计划步骤
| 步骤 | 内容 | 覆盖 AC | 状态 |
| 1 | 最小修复 | AC-1 | done |
## 验证记录
| AC | 命令/方式 | 结果 | 说明 |
| AC-1 | curl 复现路径 | pass | 500 已消失 |
## 审查记录
### AC 覆盖审查
| AC | 结论 | 证据 | 处理状态 |
| AC-1 | 覆盖 | curl 200 | 无需处理 |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：故障
- 来源说明：接口 500
- 回写动作：已纳入本次变更契约
EOF
touch "$RECORD" "$RECORD_HOTFIX"
assert_allow "$(run_hook)" "hotfix outranks unrelated in-progress task on commit"
rm -f "$RECORD" "$RECORD_HOTFIX"

# --- AC 覆盖 ---
ac_gates() {
  cat <<EOF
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
| verification_skipped | no | |
| p0_count | 0 | |
EOF
}

ac_extras() {
  cat <<EOF
## 审查记录
### AC 覆盖审查
| AC | 结论 | 证据 | 处理状态 |
| AC-1 | 覆盖 | diff | 无需处理 |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
EOF
}

cat >"$RECORD" <<EOF
$(ac_gates)
## 变更契约
| 当前行为 | 旧 |
| 期望变化 | 新 |
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 保存后列表出现新记录 | 单测 |
## 计划步骤
| 步骤 | 内容 | 覆盖 AC | 状态 |
| 1 | 改代码 | AC-1 | done |
## 验证记录
| AC | 命令/方式 | 结果 | 说明 |
| AC-1 | mvn test -Dtest=Foo | pass | ok |
$(ac_extras)
EOF
touch "$RECORD"
assert_allow "$(run_hook)" "AC covered in plan and verify"

cat >"$RECORD" <<EOF
$(ac_gates)
## 变更契约
| 当前行为 | 旧 |
| 期望变化 | 新 |
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 无权限请求返回 403 | 审查 |
## 计划步骤
| 步骤 | 内容 | 覆盖 AC | 状态 |
| 1 | 改代码 | AC-1 | done |
## 验证记录
| AC | 命令/方式 | 结果 | 说明 |
| AC-1 | 对照 diff | pass | 非本审查域 |
## 审查记录
### AC 覆盖审查
| AC | 结论 | 证据 | 处理状态 |
| AC-1 | 未涉及 | 非安全改动 | 无需处理 |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
EOF
touch "$RECORD"
assert_allow "$(run_hook)" "AC review conclusion 未涉及"

cat >"$RECORD" <<EOF
$(ac_gates)
## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 保存后列表出现新记录 | 单测 |
## 计划步骤
| 步骤 | 内容 | 覆盖 AC | 状态 |
| 1 | 改代码 | AC-1 | done |
## 验证记录
| AC | 命令/方式 | 结果 | 说明 |
|    | mvn test -Dtest=Foo | pass | ok |
$(ac_extras)
EOF
touch "$RECORD"
assert_deny "$(run_hook)" "AC missing from verify" "验证未覆盖AC-1"

cat >"$RECORD" <<EOF
$(ac_gates)
## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 保存后列表出现新记录 | 单测 |
## 计划步骤
| 步骤 | 内容 | 覆盖 AC | 状态 |
| 1 | 改代码 | AC-1 | done |
## 验证记录
| AC | 命令/方式 | 结果 | 说明 |
| AC-1 | mvn test -Dtest=Foo | pass | ok |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
EOF
touch "$RECORD"
assert_deny "$(run_hook)" "AC missing from review" "审查未覆盖AC-1"

cat >"$RECORD" <<EOF
$(ac_gates)
## 变更契约
- AC 跳过原因：纯文档格式调整
## 验证记录
| 命令/方式 | 结果 | 说明 |
| prettier | pass | ok |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
EOF
touch "$RECORD"
assert_allow "$(run_hook)" "AC skip reason present"

cat >"$RECORD" <<EOF
$(ac_gates)
## 变更契约
- AC 跳过原因：纯文档格式调整
## 验证记录
| 命令/方式 | 结果 | 说明 |
| prettier | pass | ok |
## 长期文档回写
- 影响长期事实：否
EOF
touch "$RECORD"
assert_deny "$(run_hook)" "missing 反馈回写" "反馈回写"

cat >"$RECORD" <<EOF
$(ac_gates)
## 变更契约
| 当前行为 | 旧 |
| 期望变化 | 新 |
### 验收条款
| ID | 验收标准 | 验证方式 |
|    |          |          |
## 验证记录
| 命令/方式 | 结果 | 说明 |
| mvn test | pass | ok |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
EOF
touch "$RECORD"
assert_deny "$(run_hook)" "change contract without AC or skip" "验收条款或AC跳过原因"

cat >"$RECORD" <<EOF
$(ac_gates)
## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 功能正常 | 单测 |
## 计划步骤
| 步骤 | 内容 | 覆盖 AC | 状态 |
| 1 | 改代码 | AC-1 | done |
## 验证记录
| AC | 命令/方式 | 结果 | 说明 |
| AC-1 | mvn test | pass | ok |
$(ac_extras)
EOF
touch "$RECORD"
assert_deny "$(run_hook)" "vague AC on commit" "验收条款歧义"

cat >"$RECORD" <<EOF
$(ac_gates)
## 变更契约
| 当前行为 | 旧 |
| 期望变化 | 新 |
| 验证 Profile | tdd |
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | FooTest 先失败后通过 | TDD |
## 计划步骤
| 步骤 | 内容 | 覆盖 AC | 状态 |
| 1 | 先红后绿 | AC-1 | done |
## 验证记录
| AC | 命令/方式 | 结果 | 说明 |
| AC-1 | mvn test -Dtest=Foo | pass | ok |
$(ac_extras)
EOF
touch "$RECORD"
assert_deny "$(run_hook)" "TDD profile missing red evidence" "TDD缺少红证据"

echo "All pre-commit-task smoke tests passed."
)

echo "===== raw-trace-guard ====="
(
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
GUARD="$ROOT/hooks/pre-tool.sh"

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

out=$(printf '{"file_path":"/tmp/proj/.aegis/runs/raw/T-001/trace.jsonl"}' | bash "$GUARD" raw-trace-guard || true)
assert_deny "$out" "existing raw trace edit blocked"

out=$(printf '{"file_path":"/tmp/proj/.claude/.aegis/runs/raw/T-001/trace.jsonl"}' | bash "$GUARD" raw-trace-guard || true)
assert_deny "$out" "business raw trace edit blocked"

out=$(printf '{"file_path":"/tmp/proj/src/Foo.java"}' | bash "$GUARD" raw-trace-guard || true)
assert_allow "$out" "normal business file allowed"

echo "All raw trace guard tests passed."
)

echo "===== e2e-task-lifecycle ====="
(
set -euo pipefail
# E2E smoke: ordinary write is allowed; commit still needs delivery evidence.

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
WRITE_HOOK="$ROOT/hooks/pre-tool.sh"
COMMIT_HOOK="$ROOT/hooks/pre-tool.sh"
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
  printf '{"file_path":"%s"}' "$BUSINESS_FILE" | bash "$WRITE_HOOK" pre-plan-write-guard || true
}

run_commit_guard() {
  printf '{"command":"git commit -m e2e-smoke"}' | bash "$COMMIT_HOOK" pre-commit-task || true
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

# 1. Ordinary business file is not a hook deny, even without a confirmed plan.
write_record "pending" "pending" "pending" "pending" "pending" "no" "no" "PLANNING"
assert_allow "$(run_write_guard)" "ordinary write without plan"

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
)

