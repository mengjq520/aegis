#!/usr/bin/env bash
# 架构师专用：ISMS6.5 七仓图谱合并发布到 aegis-platform
set -euo pipefail

AEGIS_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ISMS65_ROOT="${ISMS65_ROOT:-$(cd "$AEGIS_ROOT/.." && pwd)}"

SYSTEM="${ISMS65_SYSTEM:-$ISMS65_ROOT/isms6-system}"
DATA_TRANSFER="${ISMS65_DATA_TRANSFER:-$ISMS65_ROOT/isms6-data-transfer}"
ETLMODU="${ISMS65_ETLMODU:-$ISMS65_ROOT/isms6-etlmodu}"
COMPUTING_ENGINE="${ISMS65_COMPUTING_ENGINE:-$ISMS65_ROOT/isms6-computing-engine}"
DEPENDENCIES="${ISMS65_DEPENDENCIES:-$ISMS65_ROOT/isms6-dependencies}"
WEB_APP="${ISMS65_WEB_APP:-$ISMS65_ROOT/isms6-web-app}"
WEB_LAYOUT="${ISMS65_WEB_LAYOUT:-$ISMS65_ROOT/isms6-web-layout}"

OUT="$AEGIS_ROOT/graphify"
GRAPHIFY_OUT="$OUT"
export GRAPHIFY_OUT

BIN="$(command -v graphify 2>/dev/null || true)"
[[ -n "$BIN" ]] || { echo "pip install graphifyy" >&2; exit 1; }

mkdir -p "$OUT"

update_repo() {
  local repo="$1"
  local name="$2"
  if [[ ! -d "$repo" ]]; then
    echo "跳过 $name：目录不存在 $repo" >&2
    return 1
  fi
  if [[ ! -d "$repo/.claude" ]]; then
    echo "跳过 $name：未初始化 .claude 子模块" >&2
    return 1
  fi
  echo "==> 更新 $name 局部图谱..."
  mkdir -p "$repo/.claude/graphify"
  (cd "$repo" && GRAPHIFY_OUT="$repo/.claude/graphify" "$BIN" update . 2>/dev/null) || true
  [[ -f "$repo/.claude/graphify/graph.json" ]] || { echo "无 $name graph.json" >&2; return 1; }
}

echo "==> ISMS6.5 七仓统一图谱发布"
echo "    SYSTEM=$SYSTEM"
echo "    DATA_TRANSFER=$DATA_TRANSFER"
echo "    ETLMODU=$ETLMODU"
echo "    COMPUTING_ENGINE=$COMPUTING_ENGINE"
echo "    DEPENDENCIES=$DEPENDENCIES"
echo "    WEB_APP=$WEB_APP"
echo "    WEB_LAYOUT=$WEB_LAYOUT"
echo "    OUT=$OUT"

update_repo "$SYSTEM" "isms6-system"
update_repo "$DATA_TRANSFER" "isms6-data-transfer"
update_repo "$ETLMODU" "isms6-etlmodu"
update_repo "$COMPUTING_ENGINE" "isms6-computing-engine"
update_repo "$DEPENDENCIES" "isms6-dependencies"
update_repo "$WEB_APP" "isms6-web-app"
update_repo "$WEB_LAYOUT" "isms6-web-layout"

GRAPHS=()
for g in \
  "$SYSTEM/.claude/graphify/graph.json" \
  "$DATA_TRANSFER/.claude/graphify/graph.json" \
  "$ETLMODU/.claude/graphify/graph.json" \
  "$COMPUTING_ENGINE/.claude/graphify/graph.json" \
  "$DEPENDENCIES/.claude/graphify/graph.json" \
  "$WEB_APP/.claude/graphify/graph.json" \
  "$WEB_LAYOUT/.claude/graphify/graph.json"; do
  [[ -f "$g" ]] && GRAPHS+=("$g")
done

[[ ${#GRAPHS[@]} -ge 1 ]] || { echo "至少需要 1 个 graph.json 才能合并" >&2; exit 1; }

echo "==> 合并 ${#GRAPHS[@]} 个图谱..."
if [[ ${#GRAPHS[@]} -eq 1 ]]; then
  cp "${GRAPHS[0]}" "$OUT/graph.json"
else
  "$BIN" merge-graphs "${GRAPHS[@]}" --out "$OUT/graph.json"
fi

echo "==> 重聚类 + 生成 GRAPH_REPORT..."
"$BIN" cluster-only "$OUT" --graph "$OUT/graph.json" --no-viz 2>/dev/null || true

gzip -kf "$OUT/graph.json"

python3 <<PY
import json, subprocess
from datetime import datetime, timezone
from pathlib import Path

out = Path("$OUT")
d = json.loads((out / "graph.json").read_text())

def short_ref(repo):
    try:
        return subprocess.check_output(
            ["git", "-C", repo, "rev-parse", "--short", "HEAD"], text=True
        ).strip()
    except Exception:
        return "?"

repos = {
    "isms6-system": "$SYSTEM",
    "isms6-data-transfer": "$DATA_TRANSFER",
    "isms6-etlmodu": "$ETLMODU",
    "isms6-computing-engine": "$COMPUTING_ENGINE",
    "isms6-dependencies": "$DEPENDENCIES",
    "isms6-web-app": "$WEB_APP",
    "isms6-web-layout": "$WEB_LAYOUT",
}

manifest = {
    "mode": "team-unified",
    "maintainer": "architect",
    "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "aegis_ref": subprocess.check_output(
        ["git", "-C", "$AEGIS_ROOT", "rev-parse", "--short", "HEAD"], text=True
    ).strip(),
    "sources": {
        name: {"path": path, "git_ref": short_ref(path)}
        for name, path in repos.items()
    },
    "nodes": len(d.get("nodes", [])),
    "edges": len(d.get("edges") or d.get("links") or []),
    "artifact": "graph.json.gz",
}
(out / "team-manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
print(f"统一图谱: {manifest['nodes']} nodes, {manifest['edges']} edges")
PY

ls -lh "$OUT/graph.json.gz" "$OUT/GRAPH_REPORT.md" "$OUT/team-manifest.json"
echo ""
echo "下一步：在 aegis-platform 提交 graphify/ 制品，各业务仓更新 .claude 子模块指针即可。"
