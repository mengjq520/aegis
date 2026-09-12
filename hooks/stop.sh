#!/usr/bin/env bash
# Stop：transcript 落盘 + 完成通知。
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/_lib.sh"

leaf="${1:-}"
[[ "$leaf" == *.sh ]] && leaf="${leaf%.sh}"
shift || true

if [[ -n "${CLAUDE_HOOK_INPUT:-}" ]]; then
  payload="${CLAUDE_HOOK_INPUT}"
elif [[ -z "$leaf" && ! -t 0 ]]; then
  payload="$(cat || true)"
  export CLAUDE_HOOK_INPUT="$payload"
else
  payload="${CLAUDE_HOOK_INPUT:-}"
fi

run_leaf() {
  local name="$1"
  shift || true
  local err rc=0 out
  err="$(mktemp "${TMPDIR:-/tmp}/aegis-hook-err.XXXXXX")"
  set +e
  out="$(printf '%s' "$payload" | bash "$0" "$name" "$@" 2>"$err")"
  rc=$?
  set -e
  if [[ -s "$err" ]]; then
    cat "$err" >&2
  fi
  rm -f "$err"
  if [[ "$rc" -eq 2 ]]; then
    exit 2
  fi
  [[ -n "$out" ]] || return 0
  if printf '%s' "$out" | grep -q '"permissionDecision":"deny"'; then
    printf '%s' "$out"
    exit 0
  fi
  if [[ "$out" == \{* ]]; then
    last_json="$out"
    return 0
  fi
  printf '%s\n' "$out"
}

last_json=""

case "$leaf" in

  stop-transcript-capture)
# Stop: flush Claude Code transcript delta into raw trace.


ROOT="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
FRAMEWORK_DIR="$(aegis_framework_dir "$ROOT")"
RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
TRACE_SCRIPT="$FRAMEWORK_DIR/workflows/scripts/aegis_trace.py"

[[ -f "$TRACE_SCRIPT" ]] || exit 0

python3 "$TRACE_SCRIPT" append-hook --runs-dir "$RUN_DIR" >/dev/null 2>&1 || true
exit 0
    ;;

  stop-notify)
# Stop: 任务完成 macOS 通知
osascript -e 'display notification "Task completed" with title "Claude Code | Aegis Platform"' 2>/dev/null || true
    ;;

  "")
    run_leaf stop-transcript-capture
    run_leaf stop-notify
    if [[ -n "$last_json" ]]; then
      printf '%s' "$last_json"
    fi
    ;;
esac

