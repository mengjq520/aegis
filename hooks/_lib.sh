#!/usr/bin/env bash
# Hook 共享函数。调用方已 set -euo pipefail，本文件不重复设置。

# ---- aegis_runs_dir <framework_dir> ------------------------------------------
aegis_runs_dir() {
  local framework_dir="${1-}"
  if [[ -n "${AEGIS_RUNS_DIR:-}" ]]; then
    printf '%s' "$AEGIS_RUNS_DIR"
  else
    printf '%s' "$framework_dir/.aegis/runs"
  fi
}

# ---- aegis_framework_dir <repo_root> ---------------------------------------
aegis_framework_dir() {
  local root="${1-}"
  if [[ -d "$root/.claude/.aegis/runs" || -d "$root/.claude/workflows" ]]; then
    printf '%s' "$root/.claude"
  elif [[ -d "$root/.aegis" || -d "$root/workflows" || -d "$root/hooks" ]]; then
    printf '%s' "$root"
  elif [[ -d "$root/.claude" ]]; then
    printf '%s' "$root/.claude"
  else
    printf '%s' "$root"
  fi
}

aegis_raw_traces_dir() {
  local framework_dir="${1-}"
  printf '%s' "$(aegis_runs_dir "$framework_dir")/raw"
}

aegis_record_state() {
  local record="$1" line=""
  [[ -f "$record" ]] || return 1
  line="$(grep -E '^state:[[:space:]]*' "$record" 2>/dev/null | head -1 || true)"
  if [[ -n "$line" ]]; then
    printf '%s' "$line" | awk '{print $2}'
    return 0
  fi
  line="$(grep -E '任务状态[[:space:]]*\|' "$record" 2>/dev/null | head -1 || true)"
  [[ -n "$line" ]] || return 1
  printf '%s' "$line" | awk -F'|' '{gsub(/[[:space:]]/,"",$3); print $3}'
}

aegis_gate_done() {
  local record="$1" key="$2"
  [[ -f "$record" ]] || return 1
  case "$key" in
    plan_confirmed)
      grep -qE '用户确认计划 \| done|开发计划确认.*(已确认|确认)|问题确认.*(已确认|done)' "$record"
      ;;
    pattern_chosen)
      grep -qE 'Pattern 选用确认 \| done|问题确认.*(已确认|done)' "$record"
      ;;
    issue_confirmed)
      grep -qE '问题确认[[:space:]]*[|：:].*(已确认|done)|问题确认：done' "$record"
      ;;
    high_risk)
      grep -qE '高风险已确认 \| done' "$record"
      ;;
    verified)
      grep -qE '验证和 sensors \| done|验证结果 \| done|验证结果.*(通过|已完成|done)' "$record"
      ;;
    reviewed)
      grep -qE '专家审查 \| done|代码审查 \| done|审查结果.*(通过|已完成|done)' "$record"
      ;;
    backfilled)
      grep -qE '回填任务单 \| done|是否已回填：是|回填任务单 \| skipped.*无关联任务单' "$record"
      ;;
    p0_released)
      grep -qE 'P0已确认放行 \| done|P0 已确认放行 \| done' "$record"
      ;;
    learning)
      grep -qE '\|[[:space:]]*经验提炼[[:space:]]*\|[[:space:]]*done([[:space:]]*\|)?' "$record"
      ;;
    pushed)
      grep -qE '代码已推送[[:space:]]*\|[[:space:]]*done|git push[[:space:]]*\|[[:space:]]*done' "$record"
      ;;
    *)
      return 1
      ;;
  esac
}

aegis_record_metric() {
  local record="$1" key="$2" line=""
  [[ -f "$record" ]] || return 1
  line="$(grep -E "^[[:space:]]*${key}:" "$record" 2>/dev/null | head -1 || true)"
  if [[ -n "$line" ]]; then
    printf '%s' "$line" | sed -E "s/^[[:space:]]*${key}:[[:space:]]*//" | awk '{print $1}'
    return 0
  fi
  line="$(grep -E "^\|[[:space:]]*${key}[[:space:]]*\|" "$record" 2>/dev/null | head -1 || true)"
  [[ -n "$line" ]] || return 1
  printf '%s' "$line" | awk -F'|' '{gsub(/[[:space:]]/,"",$3); print $3}'
}

aegis_record_is_in_progress() {
  local record="$1" state=""
  state="$(aegis_record_state "$record" || true)"
  case "$state" in
    PENDING|ANALYZING|PLANNING|EXECUTING|VALIDATING|REVIEWING|WAITING_GATE|WAITING_HUMAN|FAILED)
      return 0
      ;;
  esac
  grep -qE '当前阶段[[:space:]]*\|[[:space:]]*in-progress|状态：in-progress|\|[[:space:]]*in-progress|任务状态[[:space:]]*\|[[:space:]]*(PENDING|ANALYZING|PLANNING|EXECUTING|VALIDATING|REVIEWING|WAITING_GATE|WAITING_HUMAN|FAILED)' "$record" 2>/dev/null
}

aegis_record_is_completed() {
  local record="$1" state=""
  state="$(aegis_record_state "$record" || true)"
  [[ "$state" == "COMPLETED" ]] && return 0
  grep -qE '任务状态[[:space:]]*\|[[:space:]]*COMPLETED|当前阶段[[:space:]]*\|[[:space:]]*done|当前阶段[[:space:]]*\|[[:space:]]*完成' "$record" 2>/dev/null     || grep -qE '^status:[[:space:]]*COMPLETED' "$record" 2>/dev/null
}

aegis_active_task_path() {
  printf '%s' "$1/.active-task"
}

aegis_read_active_task() {
  local path
  path="$(aegis_active_task_path "$1")"
  [[ -f "$path" ]] || return 0
  tr -d '[:space:]' <"$path"
}

aegis_write_active_task() {
  local run_dir="$1" task_id="$2"
  [[ -n "$task_id" ]] || return 0
  mkdir -p "$run_dir"
  printf '%s\n' "$task_id" >"$(aegis_active_task_path "$run_dir")"
}

aegis_clear_active_task() {
  rm -f "$(aegis_active_task_path "$1")"
}

aegis_find_run_record() {
  local run_dir="$1" task_id="$2" candidate=""
  [[ -n "$task_id" ]] || return 1
  candidate="$run_dir/${task_id}.md"
  if [[ -f "$candidate" ]]; then
    printf '%s' "$candidate"
    return 0
  fi
  candidate="$run_dir/archive/${task_id}.md"
  if [[ -f "$candidate" ]]; then
    printf '%s' "$candidate"
    return 0
  fi
  return 1
}

aegis_record_is_pushed() {
  local record="$1"
  aegis_gate_done "$record" pushed
}

aegis_mark_record_pushed() {
  local record="$1"
  [[ -f "$record" ]] || return 1
  aegis_record_is_pushed "$record" && return 0
  python3 - "$record" <<"PY"
import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
if "代码已推送 | done" in text:
    sys.exit(0)
needle = "## 用户确认记录\n"
if needle in text:
    text = text.replace(needle, needle + "- 代码已推送 | done\n", 1)
else:
    text = text.rstrip() + "\n\n## 用户确认记录\n\n- 代码已推送 | done\n"
path.write_text(text, encoding="utf-8")
PY
}

aegis_archive_run_record() {
  local run_dir="$1" task_id="$2" src="" dest=""
  [[ -n "$task_id" ]] || return 1
  src="$(aegis_find_run_record "$run_dir" "$task_id")" || return 1
  [[ "$src" == "$run_dir/archive/"* ]] && return 0
  mkdir -p "$run_dir/archive"
  dest="$run_dir/archive/$(basename "$src")"
  [[ -e "$dest" ]] && return 0
  mv "$src" "$dest"
  printf '%s' "$dest"
}

aegis_sync_active_task_from_record() {
  local run_dir="$1" record="$2"
  local task_id=""
  [[ -f "$record" ]] || return 0
  if aegis_record_is_in_progress "$record" || aegis_record_is_completed "$record"; then
    task_id="$(basename "$record" .md)"
    aegis_write_active_task "$run_dir" "$task_id"
  fi
}

aegis_select_run_record() {
  local run_dir="$1"
  local record="" records=() in_progress_matches=() hotfix_matches=()
  local selected="" task_id=""

  if [[ -n "${AEGIS_TASK_ID:-}" ]]; then
    if selected="$(aegis_find_run_record "$run_dir" "$AEGIS_TASK_ID")"; then
      aegis_write_active_task "$run_dir" "$AEGIS_TASK_ID"
      printf '%s' "$selected"
      return 0
    fi
    return 1
  fi

  task_id="$(aegis_read_active_task "$run_dir")"
  if [[ -n "$task_id" ]]; then
    if selected="$(aegis_find_run_record "$run_dir" "$task_id")"; then
      printf '%s' "$selected"
      return 0
    fi
    aegis_clear_active_task "$run_dir"
  fi

  shopt -s nullglob
  for record in "$run_dir"/*.md; do
    grep -q '<!-- aegis:sample-fixture -->' "$record" 2>/dev/null && continue
    records+=("$record")
  done
  shopt -u nullglob

  in_progress_matches=()
  for record in "${records[@]}"; do
    aegis_record_is_in_progress "$record" && in_progress_matches+=("$record")
  done

  if [[ ${#in_progress_matches[@]} -eq 1 ]]; then
    aegis_write_active_task "$run_dir" "$(basename "${in_progress_matches[0]}" .md)"
    printf '%s' "${in_progress_matches[0]}"
    return 0
  fi

  hotfix_matches=()
  if [[ ${#in_progress_matches[@]} -gt 0 ]]; then
    for record in "${in_progress_matches[@]}"; do
      [[ "$(basename "$record")" == hotfix-* ]] && hotfix_matches+=("$record")
    done
  fi
  if [[ ${#hotfix_matches[@]} -eq 1 ]]; then
    aegis_write_active_task "$run_dir" "$(basename "${hotfix_matches[0]}" .md)"
    printf '%s' "${hotfix_matches[0]}"
    return 0
  fi

  if [[ ${#records[@]} -eq 1 ]]; then
    aegis_write_active_task "$run_dir" "$(basename "${records[0]}" .md)"
    printf '%s' "${records[0]}"
    return 0
  fi

  return 1
}

aegis_ac_lint() {
  local record="$1"
  local framework_dir="${2-}"
  local script=""
  if [[ -n "$framework_dir" && -f "$framework_dir/skills/scripts/aegis_harness.py" ]]; then
    script="$framework_dir/skills/scripts/aegis_harness.py"
  elif [[ -n "${ROOT:-}" && -f "$ROOT/skills/scripts/aegis_harness.py" ]]; then
    script="$ROOT/skills/scripts/aegis_harness.py"
  fi
  [[ -n "$script" && -f "$record" ]] || return 0
  python3 "$script" ac-lint "$record"
}

aegis_feedback_lint() {
  local record="$1"
  local framework_dir="${2-}"
  local script=""
  if [[ -n "$framework_dir" && -f "$framework_dir/skills/scripts/aegis_harness.py" ]]; then
    script="$framework_dir/skills/scripts/aegis_harness.py"
  elif [[ -n "${ROOT:-}" && -f "$ROOT/skills/scripts/aegis_harness.py" ]]; then
    script="$ROOT/skills/scripts/aegis_harness.py"
  fi
  [[ -n "$script" && -f "$record" ]] || return 0
  python3 "$script" feedback-lint "$record"
}

json_get() {
  local key="$1"
  sed -n 's/.*"'"$key"'"[[:space:]]*:[[:space:]]*"\(\([^"\\]*\(\\.[^"\\]*\)*\)*\)".*/\1/p' | head -1
}

json_escape() {
  local s="${1-}"
  [[ -z "$s" ]] && { printf ''; return 0; }
  printf '%s' "$s" | awk '
    { gsub(/\\/, "\\\\"); gsub(/"/, "\\\""); gsub(/\t/, "\\t"); gsub(/\r/, "\\r") }
    NR>1 { printf "\\n" }
    { printf "%s", $0 }
  '
}

json_deny() {
  local reason="$1"
  local event="${2:-PreToolUse}"
  local escaped
  escaped=$(json_escape "$reason")
  printf '{"hookSpecificOutput":{"hookEventName":"%s","permissionDecision":"deny","permissionDecisionReason":"%s"}}' "$event" "$escaped"
}

json_context() {
  local msg="$1"
  local event="${2:-PreToolUse}"
  local escaped
  escaped=$(json_escape "$msg")
  printf '{"hookSpecificOutput":{"hookEventName":"%s","additionalContext":"%s"}}' "$event" "$escaped"
}

aegis_domain_aliases() {
  awk '
    /^---[[:space:]]*$/ { c++; if (c == 2) exit; next }
    c == 1 && $0 ~ /^description:[[:space:]]*/ {
      sub(/^description:[[:space:]]*/, "")
      print
      exit
    }
  ' "$1"
}

aegis_emit_domain_rules() {
  local root="${1:-.}"
  root="${root%/}"
  local seen_names="|"
  local emitted=0
  local dir f base aliases

  printf '\n===== domain index =====\n'
  for dir in "$root/.claude/rules/domain" "$root/rules/domain"; do
    [[ -d "$dir" ]] || continue
    local nullglob_was
    nullglob_was="$(shopt -p nullglob)"
    shopt -s nullglob
    for f in "$dir"/*.md; do
      base="${f##*/}"
      case "$base" in
        _*) continue ;;
      esac
      case "$seen_names" in
        *"|$base|"*) continue ;;
      esac
      seen_names="${seen_names}${base}|"
      aliases="$(aegis_domain_aliases "$f")"
      if [[ -n "$aliases" ]]; then
        printf '%s\t%s\n' "$base" "$aliases"
      else
        printf '%s\n' "$base"
      fi
      emitted=1
    done
    eval "$nullglob_was"
  done

  if [[ "$emitted" -eq 0 ]]; then
    printf '无\n'
  fi
}

# Resolve an on-disk executable (supports Windows Git Bash/MSYS .exe suffix).
aegis_resolve_executable() {
  local candidate="$1" resolved=""
  [[ -n "$candidate" ]] || return 1
  if [[ -x "$candidate" ]]; then
    printf '%s' "$candidate"
    return 0
  fi
  if [[ "$candidate" != *.exe && -f "${candidate}.exe" && -x "${candidate}.exe" ]]; then
    printf '%s' "${candidate}.exe"
    return 0
  fi
  return 1
}

aegis_graphify_bin() {
  local candidate="" resolved="" os=""
  os="$(uname -s 2>/dev/null || echo unknown)"

  if [[ -n "${GRAPHIFY_BIN:-}" ]]; then
    resolved="$(aegis_resolve_executable "$GRAPHIFY_BIN" || true)"
    if [[ -n "$resolved" ]]; then
      printf '%s' "$resolved"
      return 0
    fi
  fi

  for candidate in \
    "$(command -v graphify 2>/dev/null || true)" \
    "$(command -v graphify.exe 2>/dev/null || true)"
  do
    [[ -n "$candidate" ]] || continue
    resolved="$(aegis_resolve_executable "$candidate" || true)"
    if [[ -n "$resolved" ]]; then
      printf '%s' "$resolved"
      return 0
    fi
  done

  local -a fallbacks=()
  fallbacks+=("${HOME}/.local/bin/graphify")
  fallbacks+=("/usr/local/bin/graphify")

  case "$os" in
    Darwin)
      fallbacks+=("/opt/homebrew/bin/graphify")
      ;;
    Linux)
      fallbacks+=("/usr/bin/graphify")
      ;;
    MINGW*|MSYS*|CYGWIN*)
      fallbacks+=("${HOME}/scoop/shims/graphify")
      fallbacks+=("/c/ProgramData/chocolatey/bin/graphify")
      if [[ -n "${APPDATA:-}" ]]; then
        local nullglob_was=""
        nullglob_was="$(shopt -p nullglob || true)"
        shopt -s nullglob
        local py_script=""
        for py_script in "$APPDATA"/Python/Python*/Scripts/graphify.exe; do
          fallbacks+=("$py_script")
        done
        eval "$nullglob_was"
      fi
      ;;
  esac

  local item=""
  for item in "${fallbacks[@]}"; do
    [[ -n "$item" ]] || continue
    resolved="$(aegis_resolve_executable "$item" || true)"
    if [[ -n "$resolved" ]]; then
      printf '%s' "$resolved"
      return 0
    fi
  done
  return 1
}

aegis_load_graphify_env() {
  cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true
  if [[ -n "${GRAPHIFY_OUT:-}" ]]; then
    export GRAPHIFY_OUT
    return 0
  fi
  if [[ -d .claude/graphify ]] || [[ -f .claude/graphify/graph.json.gz ]]; then
    export GRAPHIFY_OUT=".claude/graphify"
  elif [[ -d graphify ]] && { [[ -f graphify/graph.json.gz ]] || [[ -f graphify/team-manifest.json ]]; }; then
    export GRAPHIFY_OUT="graphify"
  else
    export GRAPHIFY_OUT=".claude/graphify"
  fi
}
