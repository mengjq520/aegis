#!/usr/bin/env bash
# UserPromptSubmit: append user prompts into immutable raw traces.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

ROOT="${CLAUDE_PROJECT_DIR:-}"
if [[ -z "$ROOT" ]]; then
  ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
fi
FRAMEWORK_DIR="$(aegis_framework_dir "$ROOT")"
RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
TRACE_SCRIPT="$FRAMEWORK_DIR/workflows/scripts/aegis_trace.py"

[[ -f "$TRACE_SCRIPT" ]] || exit 0

python3 "$TRACE_SCRIPT" append-hook --runs-dir "$RUN_DIR" || true
exit 0
