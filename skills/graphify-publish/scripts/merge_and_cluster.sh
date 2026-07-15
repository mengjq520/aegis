#!/usr/bin/env bash
# 参数：$1 = 临时工作目录
# stdin：仓库路径（每行一个）
# 合并各仓 graph.json、重聚类生成报告、压缩，全部写入临时目录。
set -euo pipefail

TMP="${1:?缺少参数：临时目录}"
mkdir -p "$TMP"

graph_args=()
while IFS= read -r repo; do
  [ -z "$repo" ] && continue
  gf="$repo/.claude/graphify/graph.json"
  if [ ! -f "$gf" ]; then
    echo "错误：$gf 不存在，无法合并" >&2
    exit 1
  fi
  graph_args+=("$gf")
done

if [ "${#graph_args[@]}" -lt 2 ]; then
  echo "错误：收集到的图谱路径不足 2 个（${#graph_args[@]}），终止" >&2
  exit 1
fi

echo ">>> 合并 ${#graph_args[@]} 个图谱 ..." >&2
graphify merge-graphs "${graph_args[@]}" --out "$TMP/graph.json"

echo ">>> 重聚类并生成报告 ..." >&2
graphify cluster-only "$TMP" --graph "$TMP/graph.json" --no-viz

echo ">>> 压缩 ..." >&2
gzip -kf "$TMP/graph.json"

echo ">>> 合并聚类完成" >&2
