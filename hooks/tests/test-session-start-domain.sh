#!/usr/bin/env bash
# domain index：只列文件名/别名，不输出正文；模板不列出；同名只一次。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
# shellcheck disable=SC1091
source "$ROOT/hooks/_domain_rules.sh"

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
