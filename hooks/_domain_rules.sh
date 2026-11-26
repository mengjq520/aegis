#!/usr/bin/env bash
# SessionStart：只列出 domain 文件名与别名，不输出正文。
# 要求：调用方已 set -euo pipefail。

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

# ---- aegis_emit_domain_rules [root] ------------------------------------------
# 扫描 <root>/.claude/rules/domain 与 <root>/rules/domain。
# 跳过 _*.md。同名只列一次（.claude 优先）。不 cat 正文。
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
