#!/usr/bin/env bash
# _json_utils.sh — 零依赖 JSON 工具函数（bash 3.2+，macOS / Windows Git Bash 通用）
# 使用方式：source 后在管道中用 json_get，或直接调用 json_deny / json_context 输出 Hook 响应。
#
# 要求：调用方已 set -euo pipefail，本文件不重复设置以免覆盖调用方的 trap 等配置。

# ---- aegis_runs_dir <framework_dir> ------------------------------------------
# 运行记录目录。测试可设 AEGIS_RUNS_DIR 隔离，避免与真实 .aegis/runs 互相干扰。
aegis_runs_dir() {
  local framework_dir="${1-}"
  if [[ -n "${AEGIS_RUNS_DIR:-}" ]]; then
    printf '%s' "$AEGIS_RUNS_DIR"
  else
    printf '%s' "$framework_dir/.aegis/runs"
  fi
}

# ---- aegis_framework_dir <repo_root> ---------------------------------------
# 解析框架资产目录（源码仓为 repo 根；业务仓部署形态为 .claude/）。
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

# ---- aegis_raw_traces_dir <framework_dir> ------------------------------------
aegis_raw_traces_dir() {
  local framework_dir="${1-}"
  printf '%s' "$(aegis_runs_dir "$framework_dir")/raw"
}

# ---- aegis_record_is_in_progress <record> ----------------------------------
aegis_record_is_in_progress() {
  local record="$1"
  grep -qE '当前阶段[[:space:]]*\|[[:space:]]*in-progress|状态：in-progress|\|[[:space:]]*in-progress|任务状态[[:space:]]*\|[[:space:]]*(PENDING|ANALYZING|PLANNING|EXECUTING|VALIDATING|REVIEWING|WAITING_GATE|WAITING_HUMAN|FAILED)' "$record" 2>/dev/null
}

# ---- aegis_select_run_record <run_dir> ---------------------------------------
# stdout 输出选中的运行记录路径。成功返回 0；无法唯一确定返回 1。
# 优先级：AEGIS_TASK_ID → 仅一条记录 → 唯一 in-progress → 唯一 hotfix in-progress。
aegis_select_run_record() {
  local run_dir="$1"
  local record="" records=() in_progress_matches=() hotfix_matches=()

  shopt -s nullglob
  for record in "$run_dir"/*.md; do
    grep -q '<!-- aegis:sample-fixture -->' "$record" 2>/dev/null && continue
    records+=("$record")
  done
  shopt -u nullglob

  if [[ ${#records[@]} -eq 0 ]]; then
    return 1
  fi

  if [[ -n "${AEGIS_TASK_ID:-}" ]]; then
    local pinned="$run_dir/${AEGIS_TASK_ID}.md"
    if [[ -f "$pinned" ]]; then
      printf '%s' "$pinned"
      return 0
    fi
    return 1
  fi

  if [[ ${#records[@]} -eq 1 ]]; then
    printf '%s' "${records[0]}"
    return 0
  fi

  in_progress_matches=()
  for record in "${records[@]}"; do
    aegis_record_is_in_progress "$record" && in_progress_matches+=("$record")
  done

  if [[ ${#in_progress_matches[@]} -eq 1 ]]; then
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
    printf '%s' "${hotfix_matches[0]}"
    return 0
  fi

  return 1
}

# ---- aegis_ac_lint <record> [framework_dir] ----------------------------------
# 验收条款歧义检查。无问题返回 0；有问题把原因打到 stdout 并返回 1。
# 找不到 harness 脚本时返回 0，避免旧安装形态误伤。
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

# ---- aegis_feedback_lint <record> [framework_dir] ----------------------------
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

# ---- json_get <key> ----------------------------------------------------------
# 从 stdin 读取 JSON，提取指定 key 对应的字符串值（支持 \" \\ 等 JSON 转义）。
# 用法：echo "$JSON" | json_get "file_path"
json_get() {
  local key="$1"
  sed -n 's/.*"'"$key"'"[[:space:]]*:[[:space:]]*"\(\([^"\\]*\(\\.[^"\\]*\)*\)*\)".*/\1/p' | head -1
}

# ---- json_escape -------------------------------------------------------------
# 将参数文本转义为可直接嵌入 JSON 字符串值的格式。
# 处理：\ → \\ , " → \" , \t → \\t , \r → \\r , \n → \\n
# 用法：escaped=$(json_escape "$MSG")
json_escape() {
  local s="${1-}"
  [[ -z "$s" ]] && { printf ''; return 0; }
  printf '%s' "$s" | awk '
    { gsub(/\\/, "\\\\"); gsub(/"/, "\\\""); gsub(/\t/, "\\t"); gsub(/\r/, "\\r") }
    NR>1 { printf "\\n" }
    { printf "%s", $0 }
  '
}

# ---- json_deny <reason> [event] ----------------------------------------------
# 输出 Claude Code PreToolUse deny 响应 JSON。
# 用法：json_deny "不允许修改此文件" "PreToolUse"
json_deny() {
  local reason="$1"
  local event="${2:-PreToolUse}"
  local escaped
  escaped=$(json_escape "$reason")
  printf '{"hookSpecificOutput":{"hookEventName":"%s","permissionDecision":"deny","permissionDecisionReason":"%s"}}' "$event" "$escaped"
}

# ---- json_context <msg> [event] ----------------------------------------------
# 输出 Claude Code additionalContext 响应 JSON（用于注入上下文）。
# 用法：json_context "$GRAPH_CTX" "PreToolUse"
json_context() {
  local msg="$1"
  local event="${2:-PreToolUse}"
  local escaped
  escaped=$(json_escape "$msg")
  printf '{"hookSpecificOutput":{"hookEventName":"%s","additionalContext":"%s"}}' "$event" "$escaped"
}
