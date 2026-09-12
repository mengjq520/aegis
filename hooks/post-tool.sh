#!/usr/bin/env bash
# PostToolUse：trace、push 归档、写后提醒、graphify 增量。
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

  post-tool-trace-capture)
# PostToolUse (*): append immutable raw tool traces for the active task.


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
    ;;

  post-push-archive-runs)
# PostToolUse (Bash): after successful git push, mark active task pushed and archive it.


read_hook_input() {
  if [[ -n "${CLAUDE_HOOK_INPUT:-}" ]]; then
    printf '%s' "${CLAUDE_HOOK_INPUT}"
    return 0
  fi
  if [[ ! -t 0 ]]; then
    cat
    return 0
  fi
  return 1
}

INPUT="$(read_hook_input || true)"
[[ -n "$INPUT" ]] || exit 0

TOOL_NAME="$(printf '%s' "$INPUT" | json_get "tool_name")"
[[ "$TOOL_NAME" == "Bash" ]] || exit 0

CMD="$(printf '%s' "$INPUT" | json_get "command")"
[[ -n "$CMD" ]] || exit 0

if ! printf '%s' "$CMD" | grep -qE '(^|[;&|[:space:]])git[[:space:]]+push([[:space:]]|$)'; then
  exit 0
fi
if printf '%s' "$CMD" | grep -qE 'git[[:space:]]+push.*(--dry-run|-n)([[:space:]]|$)'; then
  exit 0
fi

if printf '%s' "$INPUT" | grep -qE '"interrupted"[[:space:]]*:[[:space:]]*true'; then
  exit 0
fi

ROOT_DIR="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
FRAMEWORK_DIR="$(aegis_framework_dir "$ROOT_DIR")"
RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
[[ -d "$RUN_DIR" ]] || exit 0

cd "$ROOT_DIR" 2>/dev/null || exit 0
if git rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
  ahead="$(git rev-list --count '@{u}..HEAD' 2>/dev/null || echo 1)"
  [[ "${ahead:-1}" == "0" ]] || exit 0
fi

task_id="$(aegis_read_active_task "$RUN_DIR")"
if [[ -z "$task_id" ]]; then
  task_id="${AEGIS_TASK_ID:-}"
fi
[[ -n "$task_id" ]] || exit 0

record="$(aegis_find_run_record "$RUN_DIR" "$task_id")" || exit 0
aegis_mark_record_pushed "$record"
aegis_archive_run_record "$RUN_DIR" "$task_id" >/dev/null || exit 0

echo "[AEGIS] 已推送，运行记录 ${task_id} 已归档到 runs/archive/"
exit 0
    ;;

  post-tool-write-reminder)
# PostToolUse (Write|Edit|MultiEdit): remind validation and run-record updates.


INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
if [[ -d "$ROOT/.claude" ]]; then
  AEGIS_DIR="$ROOT/.claude"
else
  AEGIS_DIR="$ROOT"
fi
RUN_DIR="$(aegis_runs_dir "$AEGIS_DIR")"

case "$FILE" in
  */.aegis/runs/*.md|*/.claude/.aegis/runs/*.md)
    if [[ "$FILE" != *"/archive/"* ]] && [[ -f "$FILE" ]]; then
      aegis_sync_active_task_from_record "$RUN_DIR" "$FILE"
    fi
    ;;
esac

case "$FILE" in
  */agents/*|*/skills/*|*/workflows/*|*/hooks/*|*/rules/*|*/commands/*|*/.aegis/*)
    echo '[Reminder] Aegis source asset edited. Confirm related command/workflow/hook paths still match business flow.'
    ;;
  *.xml)
    echo '[Warning] XML file touched. Confirm encoding risk before editing.'
    ;;
  *)
    if [[ -d "$RUN_DIR" ]] && ls "$RUN_DIR"/*.md >/dev/null 2>&1; then
      echo '[Reminder] Update .claude/.aegis/runs/<task_id>.md: changed files, AC verification evidence, and review conclusions (覆盖/偏离/未验证/未涉及).'
    fi
    ;;
esac
    ;;

  graphify-post-edit-update)
# PostToolUse (Write|Edit|MultiEdit): Java 业务代码改完后 debounce 触发 graphify 增量更新


INPUT=$(cat)
FILE=$(echo "$INPUT" | json_get "file_path")
[[ -z "$FILE" ]] && exit 0

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

aegis_load_graphify_env

case "$FILE" in
  */src/main/java/*.java) ;;
  *) exit 0 ;;
esac

[[ -f "${GRAPHIFY_OUT}/graph.json" ]] || exit 0

STAMP="${GRAPHIFY_OUT}/.last_update"
DEBOUNCE_SEC=45
NOW=$(date +%s)

if [[ -f "$STAMP" ]]; then
  LAST=$(cat "$STAMP" 2>/dev/null || echo 0)
  if (( NOW - LAST < DEBOUNCE_SEC )); then
    echo "[graphify] 图谱更新已排队（${DEBOUNCE_SEC}s 内合并），commit 后 git hook 也会同步。"
    exit 0
  fi
fi

BIN="$(aegis_graphify_bin || true)"
[[ -n "$BIN" ]] || exit 0

# 后台增量更新，不阻塞当前工具
(
  export GRAPHIFY_SKIP_HOOK=1
  "$BIN" update . >/dev/null 2>&1 && date +%s >"$STAMP" || true
) &

echo "[graphify] 已在后台触发图谱增量更新（AST，无 API 费用）。下次 query/path 将反映本次改动。"
    ;;

  "")
    run_leaf post-tool-trace-capture
    case "$(printf '%s' "$payload" | json_get "tool_name")" in
      Bash)
        run_leaf post-push-archive-runs
        ;;
      Write|Edit|MultiEdit)
        run_leaf post-tool-write-reminder
        run_leaf graphify-post-edit-update
        file="$(printf '%s' "$payload" | json_get "file_path")"
        [[ -z "$file" ]] && file="$(printf '%s' "$payload" | json_get "filePath")"
        if [[ -n "$file" ]]; then
          if [[ "$file" != /* ]]; then
            file="${PWD}/${file}"
          fi
          case "$file" in
            "${PWD}"/.claude/*)
              case "$file" in
                *.json|*.js|*.md|*.yml|*.yaml)
                  npx prettier --write "$file" >/dev/null 2>&1 || true
                  ;;
              esac
              ;;
          esac
        fi
        ;;
    esac
    if [[ -n "$last_json" ]]; then
      printf '%s' "$last_json"
    fi
    ;;
esac

