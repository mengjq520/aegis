#!/usr/bin/env bash
# 解析仓库列表：参数传入或从 graphify.env 的 GRAPHIFY_REPOS 变量读取。
# 输出：有效仓库路径（每行一个）到 stdout；跳过/错误到 stderr。
# 退出码：有效仓库数 < 2 时返回 1。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

# 加载 graphify.env（与 graphify-env.sh 一致）
if [[ -f "$REPO_ROOT/graphify.env" ]]; then
  source "$REPO_ROOT/graphify.env"
fi

if [ "$#" -gt 0 ]; then
  candidates=("$@")
elif [ -n "${GRAPHIFY_REPOS:-}" ]; then
  IFS=' ' read -ra candidates <<< "$GRAPHIFY_REPOS"
else
  echo "错误：未传参数，且 graphify.env 中未配置 GRAPHIFY_REPOS" >&2
  exit 1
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
