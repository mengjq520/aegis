#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CAPTURE="$ROOT/hooks/post-tool-trace-capture.sh"
TRACE="$ROOT/workflows/scripts/aegis_trace.py"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-raw-evolution.XXXXXX")"
export AEGIS_RUNS_DIR="$RUN_DIR"
export AEGIS_EVOLUTION_ID="proposal-001"
export AEGIS_ITERATION="1"
export AEGIS_CASE_ID="learn-001"
unset AEGIS_TASK_ID

cleanup() { rm -rf "$RUN_DIR"; }
trap cleanup EXIT

python3 "$TRACE" evolution-init \
  --runs-dir "$RUN_DIR" \
  --evolution-id proposal-001 \
  --target demo-skill \
  --dataset-id demo-dataset >/dev/null

python3 "$TRACE" iteration-init \
  --runs-dir "$RUN_DIR" \
  --evolution-id proposal-001 \
  --iteration 1 \
  --split train \
  --skill-version baseline \
  --cases learn-001 >/dev/null

payload='{"hook_event_name":"PostToolUse","tool_name":"Bash","tool_input":{"command":"echo ok"},"tool_response":"ok\n"}'
printf '%s' "$payload" | bash "$CAPTURE"

trace_file="$RUN_DIR/raw/evolutions/proposal-001/iter-001/cases/learn-001/trace.jsonl"
if [[ ! -f "$trace_file" ]]; then
  echo "FAIL: evolution trace not created"
  exit 1
fi

context=$(python3 "$TRACE" resolve-context --runs-dir "$RUN_DIR")
if ! echo "$context" | grep -q '"route": "evolution_case"'; then
  echo "FAIL: resolve-context missing evolution route"
  echo "$context"
  exit 1
fi

echo "PASS: evolution raw trace capture"
