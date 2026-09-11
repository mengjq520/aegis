#!/usr/bin/env bash
# PostToolUse (*): append immutable raw tool traces for the active task.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

ROOT="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
FRAMEWORK_DIR="$(aegis_framework_dir "$ROOT")"
RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
TRACE_SCRIPT="$FRAMEWORK_DIR/workflows/scripts/aegis_trace.py"
LOG_FILE="$(aegis_raw_traces_dir "$FRAMEWORK_DIR")/_capture.log"

[[ -f "$TRACE_SCRIPT" ]] || exit 0

if ! python3 "$TRACE_SCRIPT" append-hook --runs-dir "$RUN_DIR"; then
  if [[ "${AEGIS_TRACE_DEBUG:-}" == "1" ]]; then
    mkdir -p "$(dirname "$LOG_FILE")"
    printf '%s append-hook failed\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$LOG_FILE"
  fi
fi
exit 0
