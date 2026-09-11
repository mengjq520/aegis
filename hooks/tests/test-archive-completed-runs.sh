#!/usr/bin/env bash
# archive-completed-runs：仅 COMPLETED+已推送 归档；FAILED / 进行中 / 夹具不动。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/archive-completed-runs.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

make_record() {
  local path="$1" status="$2" done_at="$3"
  cat >"$path" <<EOF
# Aegis 任务运行记录

| 字段     | 内容      |
| -------- | --------- |
| 任务编号 | $(basename "$path" .md) |
| 完成时间 | $done_at  |
| 任务状态 | $status   |
EOF
}

export AEGIS_TODAY=2026-08-28

make_record "$TMP/old-done.md" COMPLETED "2026-08-27"
make_record "$TMP/today-done.md" COMPLETED "2026-08-28"
make_record "$TMP/old-failed.md" FAILED "2026-08-26"
make_record "$TMP/active.md" EXECUTING "2026-08-01"
cat >"$TMP/sample.md" <<'EOF'
<!-- aegis:sample-fixture -->
| 任务状态 | COMPLETED |
| 完成时间 | 2026-08-01 |
EOF
make_record "$TMP/pushed-done.md" COMPLETED "2026-08-28"
printf '
## 用户确认记录

- 代码已推送 | done
' >>"$TMP/pushed-done.md"

cat >"$TMP/yaml-done.md" <<'EOF'
---
task_id: yaml-done
status: COMPLETED
完成时间: 2026-08-20
---
EOF

bash "$HOOK" "$TMP"

[[ -f "$TMP/old-done.md" ]] || { echo "FAIL: 未推送 COMPLETED 不应归档"; exit 1; }
[[ -f "$TMP/old-failed.md" ]] || { echo "FAIL: FAILED 不应归档，应留在 runs 继续改"; exit 1; }
[[ -f "$TMP/today-done.md" ]] || { echo "FAIL: 未推送的 COMPLETED 不应归档"; exit 1; }
[[ -f "$TMP/active.md" ]] || { echo "FAIL: 进行中不应归档"; exit 1; }
[[ -f "$TMP/sample.md" ]] || { echo "FAIL: 夹具不应归档"; exit 1; }
[[ -f "$TMP/archive/pushed-done.md" ]] || { echo "FAIL: 已推送 COMPLETED 应归档"; exit 1; }
[[ -f "$TMP/archive/yaml-done.md" ]] && { echo "FAIL: 未标记推送的 YAML COMPLETED 不应归档"; exit 1; }

echo "All archive-completed-runs tests passed."
