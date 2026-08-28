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
