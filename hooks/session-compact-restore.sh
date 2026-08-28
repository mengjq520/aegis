#!/usr/bin/env bash
# SessionStart (compact): 从磁盘重新注入 AEGIS.md 与 rules/INDEX.md。
# 不复制政策到其他文件；stdout 进入压缩后上下文。权威仍是磁盘文件。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/_json_utils.sh"

INPUT=$(cat || true)
SOURCE=$(printf '%s' "$INPUT" | json_get "source")
if [[ -n "$SOURCE" && "$SOURCE" != "compact" ]]; then
  exit 0
fi

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

if [[ -f .claude/AEGIS.md ]]; then
  AEGIS_FILE=".claude/AEGIS.md"
  INDEX_FILE=".claude/rules/INDEX.md"
elif [[ -f AEGIS.md ]]; then
  AEGIS_FILE="AEGIS.md"
  INDEX_FILE="rules/INDEX.md"
else
  echo "[Aegis] 会话已压缩，但找不到 AEGIS.md，无法恢复政策。"
  exit 0
fi

echo "[Aegis] 会话已压缩，以下从磁盘重新注入。权威仍是这些文件，禁止把本段改成第二份政策源。"
echo ""
echo "===== ${AEGIS_FILE} ====="
cat "$AEGIS_FILE"
echo ""
if [[ -f "$INDEX_FILE" ]]; then
  echo "===== ${INDEX_FILE} ====="
  cat "$INDEX_FILE"
fi
if [[ -f .claude/AEGIS.md && -f rules/INDEX.md ]]; then
  echo ""
  echo "===== rules/INDEX.md ====="
  cat rules/INDEX.md
fi
