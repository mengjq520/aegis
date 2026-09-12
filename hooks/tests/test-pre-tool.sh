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
# Smoke test: Pattern 选用硬闸门

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-tool.sh"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-write-runs.XXXXXX")"
export AEGIS_RUNS_DIR="$RUN_DIR"
RECORD="$RUN_DIR/RW-ZZZZ-HOOK-SMOKE.md"
RECORD2="$RUN_DIR/RW-YYYY-HOOK-SMOKE-2.md"
RECORD_HOTFIX="$RUN_DIR/hotfix-99999999.md"
BUSINESS_FILE="$ROOT/src/smoke/Service.java"
mkdir -p "$(dirname "$BUSINESS_FILE")"

cleanup() {
  rm -f "$RECORD" "$RECORD2" "$RECORD_HOTFIX" "$BUSINESS_FILE"
  rm -rf "$RUN_DIR"
  rmdir "$ROOT/src/smoke" 2>/dev/null || true
  rmdir "$ROOT/src" 2>/dev/null || true
}
trap cleanup EXIT

write_record() {
  local plan="$1"
  local pattern="$2"
  # 使用未来时间戳文件名，确保 ls -t 优先选中本冒烟记录，不被历史 sample 干扰
  cat >"$RECORD" <<EOF
# smoke
## 基本信息
| 字段 | 内容 |
| 当前阶段 | in-progress |
## 用户确认记录
- 用户确认计划 | ${plan}
- Pattern 选用确认 | ${pattern}
- 高风险已确认 | pending
## 当前模式步骤
- 模式：无
- 当前步骤：
- 允许路径关键词：
- 禁止路径关键词：
- 状态：pending
## 变更契约
- AC 跳过原因：hook 冒烟
EOF
  # bump mtime
  touch "$RECORD"
}

run_hook() {
  printf '{"file_path":"%s"}' "$BUSINESS_FILE" | bash "$HOOK" pre-plan-write-guard || true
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

write_record "pending" "pending"
assert_deny "$(run_hook)" "plan pending"

write_record "done" "pending"
out="$(run_hook)"
assert_deny "$out" "pattern pending"
echo "$out" | grep -q 'Pattern 选用确认' || { echo "FAIL: deny reason missing Pattern"; exit 1; }

write_record "done" "done（不采用）"
assert_allow "$(run_hook)" "plan+pattern done"

cat >"$RECORD" <<EOF
# smoke
## 基本信息
| 当前阶段 | in-progress |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
EOF
touch "$RECORD"
out="$(run_hook)"
assert_deny "$out" "plan+pattern done without change contract"
echo "$out" | grep -q '变更契约' || { echo "FAIL: deny reason missing 变更契约"; exit 1; }

cat >"$RECORD" <<EOF
# smoke
## 基本信息
| 当前阶段 | in-progress |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
## 变更契约
| 当前行为 | 旧 |
| 期望变化 | 新 |
EOF
touch "$RECORD"
out="$(run_hook)"
assert_deny "$out" "change contract without AC or skip"
echo "$out" | grep -q 'AC-n' || { echo "FAIL: deny reason missing AC-n"; exit 1; }

cat >"$RECORD" <<EOF
# smoke
## 基本信息
| 当前阶段 | in-progress |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 功能正常 | 单测 |
EOF
touch "$RECORD"
out="$(run_hook)"
assert_deny "$out" "vague AC criterion"
echo "$out" | grep -q '歧义' || { echo "FAIL: deny reason missing 歧义"; exit 1; }

# framework asset always allow
out="$(printf '{"file_path":"%s"}' "$ROOT/AEGIS.md" | bash "$HOOK" pre-plan-write-guard || true)"
assert_allow "$out" "framework asset"

# --- F03 regression: 多条非样例运行记录时不得靠 mtime 猜测 ---
rm -f "$RUN_DIR/.active-task"
write_multi_record() {
  local file="$1"
  local step_state="$2"
  cat >"$file" <<EOF
## 基本信息
| 字段 | 内容 |
| 当前阶段 | ${step_state} |
## 用户确认记录
- 用户确认计划 | done
- Pattern 选用确认 | done（不采用）
## 变更契约
- AC 跳过原因：hook 冒烟
EOF
}

write_multi_record "$RECORD" "done"
write_multi_record "$RECORD2" "done"
out="$(run_hook)"
assert_deny "$out" "ambiguous multi-record (zero in-progress)"
echo "$out" | grep -q '.active-task' || { echo "FAIL: deny reason missing ambiguity message"; exit 1; }

write_multi_record "$RECORD" "in-progress"
write_multi_record "$RECORD2" "done"
assert_allow "$(run_hook)" "multi-record resolved by unique in-progress"

write_multi_record "$RECORD" "in-progress"
write_multi_record "$RECORD2" "in-progress"
rm -f "$RUN_DIR/.active-task"
out="$(run_hook)"
assert_deny "$out" "ambiguous multi-record (two in-progress)"
echo "$out" | grep -q '.active-task' || { echo "FAIL: deny reason missing ambiguity message"; exit 1; }

export AEGIS_TASK_ID="$(basename "$RECORD2" .md)"
write_multi_record "$RECORD" "in-progress"
write_multi_record "$RECORD2" "in-progress"
assert_allow "$(run_hook)" "multi-record resolved by AEGIS_TASK_ID"
unset AEGIS_TASK_ID

rm -f "$RECORD2"

# --- 紧急路径可用性：hotfix 优先于其他并行 in-progress 任务 ---
write_record "pending" "pending"   # 计划未确认的旧任务（仍是 in-progress），若被误选应 deny
cat >"$RECORD_HOTFIX" <<EOF
## 基本信息
| 字段 | 内容 |
| 当前阶段 | in-progress |
## 用户确认记录
- 问题确认：done
## 变更契约
- AC 跳过原因：hotfix 冒烟
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 原故障不再复现 | 复现路径 |
## 反馈回写
- 反馈来源：故障
- 来源说明：hotfix 冒烟
- 回写动作：已纳入本次变更契约
EOF
out="$(run_hook)"
assert_allow "$out" "hotfix outranks unrelated in-progress task"

write_multi_record "$RECORD" "done"
cat >"$RECORD_HOTFIX" <<EOF
## 基本信息
| 字段 | 内容 |
| 当前阶段 | in-progress |
## 用户确认记录
- 问题确认：done
## 变更契约
| AC-1 | 原故障不再复现 | 复现路径 |
## 反馈回写
- 反馈来源：故障
- 来源说明：hotfix 冒烟
- 回写动作：已纳入本次变更契约
EOF
cp "$RECORD_HOTFIX" "$RUN_DIR/hotfix-11111111.md"
rm -f "$RUN_DIR/.active-task"
out="$(run_hook)"
assert_deny "$out" "two concurrent hotfix records still ambiguous"
rm -f "$RUN_DIR/hotfix-11111111.md"


# --- .active-task pin resolves multiple COMPLETED records ---
write_multi_record "$RECORD" "done"
write_multi_record "$RECORD2" "done"
printf '%s\n' "$(basename "$RECORD2" .md)" >"$RUN_DIR/.active-task"
assert_allow "$(run_hook)" "multi completed resolved by .active-task"
rm -f "$RUN_DIR/.active-task"

# --- archived record still reachable via .active-task ---
mkdir -p "$RUN_DIR/archive"
write_multi_record "$RECORD2" "done"
mv "$RECORD2" "$RUN_DIR/archive/"
printf '%s\n' "$(basename "$RECORD2" .md)" >"$RUN_DIR/.active-task"
assert_allow "$(run_hook)" "archived record resolved by .active-task"
rm -f "$RUN_DIR/.active-task" "$RUN_DIR/archive/$(basename "$RECORD2")"

rm -f "$RECORD" "$RECORD_HOTFIX"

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

echo "===== wiki-exec-guard ====="
(
set -euo pipefail
# Smoke: EXECUTING/VALIDATING 不得 Read/Grep 经验 Wiki；Skill 与 graphify 产物放行。

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-tool.sh"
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
  printf '%s' "$1" | bash "$HOOK" wiki-exec-guard || true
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
assert_allow "$(run_hook '{"file_path":"/tmp/proj/graphify/team-manifest.json"}')" \
  "EXECUTING Read graphify manifest"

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
)

echo "===== learning-complete-guard ====="
(
set -euo pipefail
# COMPLETED/FAILED 写运行记录时必须有经验提炼。

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-tool.sh"

run_hook() {
  printf '%s' "$1" | bash "$HOOK" learning-complete-guard || true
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

payload() {
  python3 -c 'import json,sys; print(json.dumps({"file_path":sys.argv[1],"contents":sys.argv[2]}, ensure_ascii=False))' "$1" "$2"
}

assert_deny "$(run_hook "$(payload "/tmp/proj/.aegis/runs/T1.md" "| 任务状态 | COMPLETED |")")" \
  "COMPLETED without learning"

assert_allow "$(run_hook "$(payload "/tmp/proj/.aegis/runs/T1.md" "| 任务状态 | COMPLETED |
| 经验提炼 | done | wiki-maintain |")")" \
  "COMPLETED with learning done"

assert_allow "$(run_hook "$(payload "/tmp/proj/.aegis/runs/T1.md" "| 任务状态 | COMPLETED |
| 经验提炼 | skipped | 用户明确跳过 |")")" \
  "COMPLETED skipped with reason"

assert_deny "$(run_hook "$(payload "/tmp/proj/.aegis/runs/T1.md" "| 任务状态 | COMPLETED |
| 经验提炼 | skipped | |")")" \
  "COMPLETED skipped without reason"

assert_deny "$(run_hook "$(payload "/tmp/proj/.aegis/runs/T1.md" "| 任务状态 | FAILED |
| 经验提炼 | skipped | 用户跳过 |")")" \
  "FAILED cannot skip learning"

assert_allow "$(run_hook "$(payload "/tmp/proj/.aegis/runs/T1.md" "| 任务状态 | FAILED |
| 经验提炼 | done | wiki-maintain |")")" \
  "FAILED with learning done"

assert_allow "$(run_hook "$(payload "/tmp/proj/.aegis/runs/T1.md" "| 任务状态 | EXECUTING |")")" \
  "EXECUTING without learning"

assert_allow "$(run_hook "$(payload "/tmp/proj/.aegis/runs/raw/T1/note.md" "| 任务状态 | COMPLETED |")")" \
  "raw path not a run record"

assert_allow "$(run_hook "$(payload "/tmp/proj/.aegis/runs/T1.md" "<!-- aegis:sample-fixture -->
| 任务状态 | COMPLETED |")")" \
  "sample fixture"

echo "All learning-complete-guard tests passed."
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

echo "===== graphify-hook-guard-path ====="
(
set -euo pipefail
# graphify-env 必须按脚本目录 source，git 根在框架仓（无 .claude/hooks）时也不能炸。

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-tool.sh"

fail=0
out=$(cd "$ROOT" && echo '{}' | bash "$HOOK" graphify-hook-guard read 2>&1) || status=$?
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
)

echo "===== e2e-task-lifecycle ====="
(
set -euo pipefail
# E2E smoke: plan gate -> development release -> delivery gates -> commit release.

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
)

