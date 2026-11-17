#!/usr/bin/env bash
# PreToolUse (Bash): 提交前业务脚本门禁（SQL 五库/编码/幂等；ETL XML 单语句/事务边界；未跟踪业务文件提示）。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

INPUT=$(cat)
COMMAND=$(echo "$INPUT" | json_get "command")

if ! echo "$COMMAND" | grep -qE '(^git commit|git-commit\.sh)'; then
  exit 0
fi

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$ROOT"

if ! command -v python3 >/dev/null 2>&1; then
  exit 0
fi

if ! python3 "${SCRIPT_DIR}/check-biz-guard.py"; then
  exit 2
fi

exit 0
