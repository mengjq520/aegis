#!/usr/bin/env bash
# PostToolUse：raw trace、演化轨迹、push 后归档。
set -euo pipefail

echo "===== raw-trace-capture ====="
(
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CAPTURE="$ROOT/hooks/post-tool.sh"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-raw-trace.XXXXXX")"
export AEGIS_RUNS_DIR="$RUN_DIR"

cleanup() { rm -rf "$RUN_DIR"; }
trap cleanup EXIT

cat >"$RUN_DIR/T-RAW-001.md" <<'EOF'
# task

| 任务状态 | EXECUTING |
EOF

payload='{"hook_event_name":"PostToolUse","tool_name":"Read","tool_input":{"file_path":"/tmp/demo.txt"},"tool_result":{"content":"hello"}}'
out=$(printf '%s' "$payload" | bash "$CAPTURE" post-tool-trace-capture)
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
)

echo "===== raw-trace-evolution ====="
(
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CAPTURE="$ROOT/hooks/post-tool.sh"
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
printf '%s' "$payload" | bash "$CAPTURE" post-tool-trace-capture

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
)

echo "===== post-push-archive-runs ====="
(
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)/hooks/.."
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/post-tool.sh"
TMP="$(mktemp -d)"
REPO="$TMP/repo"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$REPO/.aegis/runs"
cat >"$REPO/.aegis/runs/T-push.md" <<'EOF'
| 任务状态 | COMPLETED |
| 当前阶段 | done |
## 用户确认记录
- 用户确认计划 | done
EOF
printf 'T-push\n' >"$REPO/.aegis/runs/.active-task"
export CLAUDE_PROJECT_DIR="$REPO"
export AEGIS_RUNS_DIR="$REPO/.aegis/runs"
payload='{"tool_name":"Bash","command":"git push origin main","tool_result":{"interrupted":false}}'
printf '%s' "$payload" | bash "$HOOK" post-push-archive-runs
[[ -f "$REPO/.aegis/runs/archive/T-push.md" ]] || { echo "FAIL: archive missing"; exit 1; }
grep -q '代码已推送 | done' "$REPO/.aegis/runs/archive/T-push.md" || { echo "FAIL: marker missing"; exit 1; }
echo "All post-push-archive-runs tests passed."
)

