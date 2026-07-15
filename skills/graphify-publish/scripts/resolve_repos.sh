#!/usr/bin/env bash
# 解析仓库列表：参数传入或从 rules/graphify.md 读取 "## 仓库列表" 小节。
# 输出：有效仓库路径（每行一个）到 stdout；跳过/错误到 stderr。
# 退出码：有效仓库数 < 2 时返回 1。
set -euo pipefail

RULES_FILE="rules/graphify.md"

if [ "$#" -gt 0 ]; then
  candidates=("$@")
else
  if [ ! -f "$RULES_FILE" ]; then
    echo "错误：未传参数，且找不到 $RULES_FILE" >&2
    exit 1
  fi
  mapfile -t candidates < <(awk '
    /^## 仓库列表/ { in_section=1; next }
    /^## / && in_section { in_section=0 }
    in_section && /^[-*] / { sub(/^[-*] */, ""); print }
  ' "$RULES_FILE")
  if [ "${#candidates[@]}" -eq 0 ]; then
    echo "错误：$RULES_FILE 中未找到 ## 仓库列表 小节或列表为空" >&2
    exit 1
  fi
fi

valid=()
for repo in "${candidates[@]}"; do
  if [ -d "$repo" ]; then
    valid+=("$repo")
    echo "有效：$repo" >&2
  else
    echo "跳过：$repo 目录不存在" >&2
  fi
done

if [ "${#valid[@]}" -lt 2 ]; then
  echo "错误：解析后有效仓库数为 ${#valid[@]}（不足 2 个），终止" >&2
  exit 1
fi

printf '%s\n' "${valid[@]}"
