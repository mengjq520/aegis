#!/usr/bin/env bash
# hooks/user-prompt.sh: capture UserPromptSubmit event into Aegis raw trace
set -euo pipefail

ROOT_DIR="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
if [[ -d "$ROOT_DIR/.claude/.aegis/runs" || -d "$ROOT_DIR/.claude/workflows" ]]; then
  FRAMEWORK_DIR="$ROOT_DIR/.claude"
elif [[ -d "$ROOT_DIR/.aegis" || -d "$ROOT_DIR/workflows" ]]; then
  FRAMEWORK_DIR="$ROOT_DIR"
elif [[ -d "$ROOT_DIR/.claude" ]]; then
  FRAMEWORK_DIR="$ROOT_DIR/.claude"
else
  FRAMEWORK_DIR="$ROOT_DIR"
fi

RUNS_DIR="${AEGIS_RUNS_DIR:-$FRAMEWORK_DIR/.aegis/runs}"
mkdir -p "$RUNS_DIR"

if command -v python3 >/dev/null 2>&1 && [[ -f "$FRAMEWORK_DIR/workflows/scripts/aegis_trace.py" ]]; then
  python3 "$FRAMEWORK_DIR/workflows/scripts/aegis_trace.py" append-hook --runs-dir "$RUNS_DIR" 2>/dev/null || true
fi
