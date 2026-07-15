#!/usr/bin/env bash
# 从 stdin 读取仓库路径（每行一个），逐仓执行 graphify update。
# 更新失败仅警告不中断；更新后缺少 graph.json 的仓库被剔除。
# 输出：有效仓库路径（每行一个）到 stdout。
# 退出码：有效仓库数 < 2 时返回 1。
set -uo pipefail

valid=()
while IFS= read -r repo; do
  [ -z "$repo" ] && continue
  echo "=== 更新 $repo ===" >&2
  if (cd "$repo" && graphify update .); then
    echo "完成：$repo" >&2
  else
    echo "警告：$repo 的 graphify update 失败（退出码 $?），将尝试使用其现有 graph.json" >&2
  fi
  if [ -f "$repo/.claude/graphify/graph.json" ]; then
    valid+=("$repo")
  else
    echo "错误：$repo 缺少 .claude/graphify/graph.json，已从本次发布中剔除" >&2
  fi
done

if [ "${#valid[@]}" -lt 2 ]; then
  echo "错误：更新后有效仓库数为 ${#valid[@]}（不足 2 个），终止" >&2
  exit 1
fi

printf '%s\n' "${valid[@]}"
