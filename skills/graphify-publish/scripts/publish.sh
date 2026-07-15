#!/usr/bin/env bash
# 参数：$1 = 临时目录，$2 = 最终输出目录
# 校验三件产物齐全后原子搬迁；任一件缺失则拒绝，保留旧制品。
set -euo pipefail

TMP="${1:?缺少参数：临时目录}"
OUT="${2:?缺少参数：输出目录}"

for f in graph.json.gz GRAPH_REPORT.md team-manifest.json; do
  if [ ! -f "$TMP/$f" ]; then
    echo "错误：$TMP/$f 不存在，产物不完整，取消发布" >&2
    exit 1
  fi
done

mkdir -p "$OUT"
mv "$TMP/graph.json.gz" "$OUT/graph.json.gz"
mv "$TMP/GRAPH_REPORT.md" "$OUT/GRAPH_REPORT.md"
mv "$TMP/team-manifest.json" "$OUT/team-manifest.json"

echo ">>> 发布完成：" >&2
ls -lh "$OUT/graph.json.gz" "$OUT/GRAPH_REPORT.md" "$OUT/team-manifest.json"
