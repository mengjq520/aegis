#!/usr/bin/env bash
# SessionStart：compact 回注、domain 索引、已推送归档。
set -euo pipefail

echo "===== session-compact-restore ====="
(
set -euo pipefail
# compact 时从磁盘注入 AEGIS.md；非 compact 必须静默退出。

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/session.sh"

fail=0

out=$(cd "$ROOT" && echo '{"source":"startup"}' | bash "$HOOK" session-compact-restore)
if [[ -n "$out" ]]; then
  echo "FAIL: startup 不应注入政策"
  fail=1
else
  echo "PASS: startup 静默退出"
fi

out=$(cd "$ROOT" && echo '{"source":"compact"}' | bash "$HOOK" session-compact-restore)
if ! printf '%s' "$out" | grep -q '<policy id="aegis-policy">'; then
  echo "FAIL: compact 未注入 AEGIS.md 政策块"
  fail=1
else
  echo "PASS: compact 注入 AEGIS.md"
fi
if ! printf '%s' "$out" | grep -q 'common/git-convention.md'; then
  echo "FAIL: compact 未注入 rules/INDEX.md 正文"
  fail=1
else
  echo "PASS: compact 注入 rules/INDEX.md"
fi

if [[ "$fail" -ne 0 ]]; then
  exit 1
fi
echo "All session-compact-restore smoke tests passed."
)

echo "===== session-start-domain ====="
(
set -euo pipefail
# domain index：只列文件名/别名，不输出正文；模板不列出；同名只一次。

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
# shellcheck disable=SC1091
source "$ROOT/hooks/_lib.sh"

fail=0
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$TMP/rules/domain"
printf 'TEMPLATE_BODY\n' > "$TMP/rules/domain/_template.md"

out=$(aegis_emit_domain_rules "$TMP")
if ! printf '%s' "$out" | grep -q '^无$'; then
  echo "FAIL: 仅模板时应报告无"
  fail=1
else
  echo "PASS: 仅模板不列出"
fi
if printf '%s' "$out" | grep -q 'TEMPLATE_BODY'; then
  echo "FAIL: 不得输出模板正文"
  fail=1
else
  echo "PASS: 不输出模板正文"
fi

cat > "$TMP/rules/domain/xbrl-sign.md" <<'EOF'
---
description: xbrl-sign、签名、验签
alwaysApply: false
---

SIGN_RULE
EOF

out=$(aegis_emit_domain_rules "$TMP")
if ! printf '%s' "$out" | grep -q 'xbrl-sign.md'; then
  echo "FAIL: 应列出 xbrl-sign.md"
  fail=1
else
  echo "PASS: 列出文件名"
fi
if ! printf '%s' "$out" | grep -q '签名、验签'; then
  echo "FAIL: 应列出别名"
  fail=1
else
  echo "PASS: 列出别名"
fi
if printf '%s' "$out" | grep -q 'SIGN_RULE'; then
  echo "FAIL: 不得输出 domain 正文"
  fail=1
else
  echo "PASS: 不输出正文"
fi

mkdir -p "$TMP/.claude/rules/domain"
cat > "$TMP/.claude/rules/domain/xbrl-sign.md" <<'EOF'
---
description: claude-alias
alwaysApply: false
---

CLAUDE_COPY
EOF

out=$(aegis_emit_domain_rules "$TMP")
claude_n=$(printf '%s' "$out" | grep -c 'claude-alias' || true)
root_n=$(printf '%s' "$out" | grep -c '签名、验签' || true)
body_n=$(printf '%s' "$out" | grep -c 'CLAUDE_COPY' || true)
name_n=$(printf '%s' "$out" | grep -c 'xbrl-sign.md' || true)
if [[ "$claude_n" -ne 1 || "$root_n" -ne 0 || "$body_n" -ne 0 || "$name_n" -ne 1 ]]; then
  echo "FAIL: 同名应优先 .claude 别名且不重复、无正文 (claude=$claude_n root=$root_n body=$body_n name=$name_n)"
  fail=1
else
  echo "PASS: 同名 .claude 优先且不重复、无正文"
fi

if [[ "$fail" -ne 0 ]]; then
  exit 1
fi
echo "All session-start domain smoke tests passed."
)

echo "===== archive-completed-runs ====="
(
set -euo pipefail
# archive-completed-runs：仅 COMPLETED+已推送 归档；FAILED / 进行中 / 夹具不动。

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/session.sh"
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

bash "$HOOK" archive-completed-runs "$TMP"

[[ -f "$TMP/old-done.md" ]] || { echo "FAIL: 未推送 COMPLETED 不应归档"; exit 1; }
[[ -f "$TMP/old-failed.md" ]] || { echo "FAIL: FAILED 不应归档，应留在 runs 继续改"; exit 1; }
[[ -f "$TMP/today-done.md" ]] || { echo "FAIL: 未推送的 COMPLETED 不应归档"; exit 1; }
[[ -f "$TMP/active.md" ]] || { echo "FAIL: 进行中不应归档"; exit 1; }
[[ -f "$TMP/sample.md" ]] || { echo "FAIL: 夹具不应归档"; exit 1; }
[[ -f "$TMP/archive/pushed-done.md" ]] || { echo "FAIL: 已推送 COMPLETED 应归档"; exit 1; }
[[ -f "$TMP/archive/yaml-done.md" ]] && { echo "FAIL: 未标记推送的 YAML COMPLETED 不应归档"; exit 1; }

echo "All archive-completed-runs tests passed."
)

