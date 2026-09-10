#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
INVOKE="$ROOT/hooks/aegis-invoke-hook.sh"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-invoke.XXXXXX")"
export AEGIS_RUNS_DIR="$RUN_DIR"
export CLAUDE_PROJECT_DIR="$ROOT"

cleanup() { rm -rf "$RUN_DIR"; }
trap cleanup EXIT

cat >"$RUN_DIR/T-001.md" <<'EOF'
| 任务状态 | EXECUTING |
EOF

payload='{"hook_event_name":"PostToolUse","tool_name":"Read","tool_input":{"file_path":"/tmp/x"},"tool_result":"ok"}'
printf '%s' "$payload" | bash "$INVOKE" post-tool-trace-capture.sh

trace_file="$RUN_DIR/raw/T-001/trace.jsonl"
if [[ ! -f "$trace_file" ]]; then
  echo "FAIL: invoke hook did not capture trace"
  exit 1
fi

echo "PASS: aegis-invoke-hook resolves framework hooks/ layout"
