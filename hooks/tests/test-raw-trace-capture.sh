#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CAPTURE="$ROOT/hooks/post-tool-trace-capture.sh"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-raw-trace.XXXXXX")"
export AEGIS_RUNS_DIR="$RUN_DIR"

cleanup() { rm -rf "$RUN_DIR"; }
trap cleanup EXIT

cat >"$RUN_DIR/T-RAW-001.md" <<'EOF'
# task

| 任务状态 | EXECUTING |
EOF

payload='{"hook_event_name":"PostToolUse","tool_name":"Read","tool_input":{"file_path":"/tmp/demo.txt"},"tool_result":{"content":"hello"}}'
out=$(printf '%s' "$payload" | bash "$CAPTURE")
trace_file="$RUN_DIR/raw/T-RAW-001/trace.jsonl"

if [[ ! -f "$trace_file" ]]; then
  echo "FAIL: trace file not created"
  exit 1
fi

if ! grep -q '"tool_name": "Read"' "$trace_file"; then
  echo "FAIL: trace missing tool_name"
  cat "$trace_file"
  exit 1
fi

if [[ ! -f "$RUN_DIR/raw/T-RAW-001/manifest.json" ]]; then
  echo "FAIL: manifest not created"
  exit 1
fi

echo "PASS: raw trace capture"
