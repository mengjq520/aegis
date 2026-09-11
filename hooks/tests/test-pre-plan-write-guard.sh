#!/usr/bin/env bash
# Smoke test: Pattern 选用硬闸门
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-plan-write-guard.sh"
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
  printf '{"file_path":"%s"}' "$BUSINESS_FILE" | bash "$HOOK" || true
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
out="$(printf '{"file_path":"%s"}' "$ROOT/AEGIS.md" | bash "$HOOK" || true)"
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
