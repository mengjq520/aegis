#!/usr/bin/env bash
# 参数：$1 = 临时工作目录（team-manifest.json 写入此处）
# stdin：仓库路径（每行一个）
# 收集各仓 git ref、节点/边数量，生成 team-manifest.json。
# key 取仓库目录名最后一段；重名时追加父目录名消歧。
set -euo pipefail

TMP="${1:?缺少参数：临时目录}"

resolve_key() {
  local repo="$1"
  local key
  key=$(basename "$repo")
  while [[ -n "${seen_keys[$key]:-}" ]]; do
    local parent
    parent=$(basename "$(dirname "$repo")")
    key="${parent}-${key}"
  done
  seen_keys[$key]=1
  echo "$key"
}

declare -A seen_keys
sources_json=""
first_source=true

while IFS= read -r repo; do
  [ -z "$repo" ] && continue

  key=$(resolve_key "$repo")

  # git ref
  ref=$(git -C "$repo" rev-parse --short HEAD 2>/dev/null || echo "unknown")

  # 节点 / 边数量
  gf="$repo/.claude/graphify/graph.json"
  nodes=$(python3 -c "
import json
try:
  g=json.load(open('$gf'))
  print(len(g.get('nodes',[])))
except: print(0)
" 2>/dev/null || echo 0)
  edges=$(python3 -c "
import json
try:
  g=json.load(open('$gf'))
  print(len(g.get('edges',[])))
except: print(0)
" 2>/dev/null || echo 0)

  entry=$(cat <<EOF
    "$key": {
      "path": "$repo",
      "git_ref": "$ref",
      "node_count": $nodes,
      "edge_count": $edges
    }
EOF
)

  if $first_source; then
    sources_json="$entry"
    first_source=false
  else
    sources_json="$sources_json,
$entry"
  fi
done

manifest=$(cat <<EOF
{
  "updated": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "sources": {
$sources_json
  }
}
EOF
)

echo "$manifest" > "$TMP/team-manifest.json"
echo ">>> team-manifest.json 已生成" >&2
