#!/usr/bin/env bash
# 单仓图谱发布：更新图谱 → 聚类报告 → 压缩 → team-manifest.json
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$ROOT"

# shellcheck disable=SC1091
source .claude/hooks/graphify-env.sh
OUT="${GRAPHIFY_OUT}"

echo "=== [1/3] 增量更新图谱 ==="
.claude/bin/graphify update .

echo ""
echo "=== [2/3] 压缩 graph.json ==="
if [[ -f "$OUT/graph.json" ]]; then
  gzip -cf "$OUT/graph.json" > "$OUT/graph.json.gz"
  echo "  -> $OUT/graph.json.gz ($(du -h "$OUT/graph.json.gz" | cut -f1))"
fi

echo ""
echo "=== [3/3] 生成 team-manifest.json ==="
NODES=$(python3 -c "import json; d=json.load(open('$OUT/graph.json')); print(sum(1 for _ in d.get('nodes',[])))" 2>/dev/null || echo "?")
GIT_REF=$(git rev-parse --short HEAD 2>/dev/null || echo "?")
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

python3 -c "
import json
manifest = {
    'mode': 'single-repo',
    'aegis_ref': '$GIT_REF',
    'nodes': $NODES,
    'updated_at': '$TIMESTAMP',
    'sources': {
        '$(basename "$ROOT")': {'git_ref': '$GIT_REF'}
    },
    'artifact': 'graph.json.gz',
}
with open('$OUT/team-manifest.json', 'w') as f:
    json.dump(manifest, f, indent=2, ensure_ascii=False)
print(json.dumps(manifest, indent=2, ensure_ascii=False))
"

echo ""
echo "=== 发布完成 ==="
echo "制品："
echo "  $OUT/graph.json.gz"
echo "  $OUT/GRAPH_REPORT.md"
echo "  $OUT/team-manifest.json"
echo ""
echo "下一步：git add .claude/graphify/graph.json.gz .claude/graphify/GRAPH_REPORT.md .claude/graphify/team-manifest.json && git commit"
