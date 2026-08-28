#!/usr/bin/env bash
# graphify-publish 端到端编排入口
# 用法：bash scripts/run_all.sh [<repo1> <repo2> ...]
# 不传参数时从 graphify.env 的 GRAPHIFY_REPOS 读取仓库列表。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"

cleanup() {
  if [ -n "${TMP_DIR:-}" ] && [ -d "$TMP_DIR" ]; then
    rm -rf "$TMP_DIR"
    echo ">>> 已清理临时目录 $TMP_DIR" >&2
  fi
}
trap cleanup EXIT

# Step 1: 解析仓库列表
echo "===== Step 1: 解析仓库列表 =====" >&2
REPOS=$("$SCRIPT_DIR/resolve_repos.sh" "$@")
echo "$REPOS" >&2

# Step 2: 更新各仓图谱
echo "===== Step 2: 更新各仓图谱 =====" >&2
VALID_REPOS=$(echo "$REPOS" | "$SCRIPT_DIR/update_repos.sh")

# Step 3: 创建临时目录
TMP_DIR=$(mktemp -d)

# Step 4: 合并 + 聚类 + 压缩
echo "===== Step 4: 合并 + 聚类 + 压缩 =====" >&2
echo "$VALID_REPOS" | "$SCRIPT_DIR/merge_and_cluster.sh" "$TMP_DIR"

# Step 5: 生成 manifest
echo "===== Step 5: 生成 team-manifest.json =====" >&2
echo "$VALID_REPOS" | "$SCRIPT_DIR/generate_manifest.sh" "$TMP_DIR"

# Step 6: 原子发布
echo "===== Step 6: 发布到最终目录 =====" >&2
OUT_DIR="$SKILL_DIR/../../graphify"
"$SCRIPT_DIR/publish.sh" "$TMP_DIR" "$OUT_DIR"

echo "===== 全部完成 =====" >&2
