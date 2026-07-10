#!/usr/bin/env bash
# SessionStart: 开发零配置 — 解压团队图谱 + 静默安装 graphifyy
set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

# shellcheck disable=SC1091
source .claude/hooks/graphify-env.sh

OUT="${GRAPHIFY_OUT}"
mkdir -p "$OUT"

# 1. 静默安装 graphifyy（开发无需手动 pip）
PYTHON="python3"
if ! "$PYTHON" -c "import graphify" 2>/dev/null; then
  "$PYTHON" -m pip install graphifyy -q 2>/dev/null \
    || "$PYTHON" -m pip install graphifyy -q --break-system-packages 2>/dev/null \
    || true
fi
"$PYTHON" -c "import sys; open('$OUT/.graphify_python','w').write(sys.executable)" 2>/dev/null || true

# 2. 从团队制品解压 graph.json（架构师已提交 graph.json.gz）
if [[ ! -f "$OUT/graph.json" && -f "$OUT/graph.json.gz" ]]; then
  gunzip -kf "$OUT/graph.json.gz" 2>/dev/null || gzip -dk "$OUT/graph.json.gz" 2>/dev/null || true
fi

# 3. 状态输出
if [[ -f "$OUT/team-manifest.json" ]]; then
  VER=$(python3 -c "import json; m=json.load(open('$OUT/team-manifest.json')); print(m.get('aegis_ref') or m.get('git_ref') or '?')" 2>/dev/null || echo "?")
  NODES=$(python3 -c "import json; print(json.load(open('$OUT/team-manifest.json')).get('nodes','?'))" 2>/dev/null || echo "?")
  if [[ -f "$OUT/graph.json" ]]; then
    echo "[graphify] 团队图谱已就绪（${NODES} 节点 @ ${VER}），提问即可自动检索。"
  else
    echo "[graphify] 团队制品缺失 graph.json — 请联系架构师更新 .claude/graphify/graph.json.gz"
  fi
elif [[ -f "$OUT/graph.json" ]]; then
  echo "[graphify] 本地图谱已就绪。"
else
  echo "[graphify] 图谱未安装 — 请联系架构师获取最新 .claude 更新。"
fi

exit 0
