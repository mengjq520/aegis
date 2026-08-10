#!/usr/bin/env bash
# Smoke test: Pattern 选用硬闸门
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/pre-plan-write-guard.sh"
RUN_DIR="$ROOT/.aegis/runs"
mkdir -p "$RUN_DIR"
RECORD="$RUN_DIR/RW-ZZZZ-HOOK-SMOKE.md"
BUSINESS_FILE="$ROOT/src/smoke/Service.java"
mkdir -p "$(dirname "$BUSINESS_FILE")"

cleanup() {
  rm -f "$RECORD" "$BUSINESS_FILE"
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

# framework asset always allow
out="$(printf '{"file_path":"%s"}' "$ROOT/AEGIS_HARNESS.md" | bash "$HOOK" || true)"
assert_allow "$out" "framework asset"

echo "All pre-plan-write-guard smoke tests passed."
