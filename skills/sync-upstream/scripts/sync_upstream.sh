#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# sync_upstream.sh — 将 upstream 变更合并到本地并推送至 origin
#
# 用法:
#   bash scripts/sync_upstream.sh
#   bash scripts/sync_upstream.sh --local-branch feature-x --upstream-branch main
#
# 自动检测：若当前目录存在 .claude/.git（子模块），自动切换到 .claude/ 操作。
# ============================================================

# --------------- 参数解析 ---------------
LOCAL_BRANCH=""
UPSTREAM_BRANCH=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --local-branch)
      LOCAL_BRANCH="$2"
      shift 2
      ;;
    --upstream-branch)
      UPSTREAM_BRANCH="$2"
      shift 2
      ;;
    *)
      echo "未知参数: $1"
      echo "用法: $0 [--local-branch <分支>] [--upstream-branch <分支>]"
      exit 1
      ;;
  esac
done

# --------------- 自动定位 .claude 子模块 ---------------
if [[ -e ".claude/.git" ]]; then
  cd .claude
  echo ">>> 自动切换到 .claude/ 子模块"
fi

# --------------- 输出结构化结果的函数 ---------------
output_result() {
  local status="$1"
  local lb="$2"
  local ub="$3"
  local ua_count="$4"
  local ua_commits="$5"
  local oa_count="$6"
  local oa_commits="$7"
  local merge_ok="$8"
  local push_ok="$9"
  local f_added="${10}"
  local f_modified="${11}"
  local f_deleted="${12}"
  local err="${13:-}"

  cat <<EOF
--- SYNC_RESULT_JSON ---
{
  "status": "$status",
  "local_branch": "$lb",
  "upstream_branch": "$ub",
  "upstream_ahead_count": $ua_count,
  "upstream_commits": $ua_commits,
  "origin_ahead_count": $oa_count,
  "origin_ahead_commits": $oa_commits,
  "merge_success": $merge_ok,
  "push_success": $push_ok,
  "files_summary": {
    "added": $f_added,
    "modified": $f_modified,
    "deleted": $f_deleted
  },
  "error": "$err"
}
--- END ---
EOF
}

# --------------- 收集提交列表为 JSON 数组 ---------------
collect_commits() {
  local range="$1"
  local result
  result=$(git log "$range" --format='%h %s' 2>/dev/null || true)
  if [[ -z "$result" ]]; then
    echo "[]"
    return
  fi
  local json="["
  local first=true
  while IFS= read -r line; do
    local escaped="${line//\\/\\\\}"
    escaped="${escaped//\"/\\\"}"
    if $first; then
      json+="\"$escaped\""
      first=false
    else
      json+=", \"$escaped\""
    fi
  done <<< "$result"
  json+="]"
  echo "$json"
}

# --------------- 统计文件变更 ---------------
count_files() {
  local range="$1"
  local added modified deleted
  added=$(git diff --name-only --diff-filter=A "$range" 2>/dev/null | wc -l | tr -d ' ')
  modified=$(git diff --name-only --diff-filter=M "$range" 2>/dev/null | wc -l | tr -d ' ')
  deleted=$(git diff --name-only --diff-filter=D "$range" 2>/dev/null | wc -l | tr -d ' ')
  echo "${added:-0} ${modified:-0} ${deleted:-0}"
}

# ============================================================
# 主流程
# ============================================================

# --- 1. 前置检查：upstream remote ---
if ! git remote get-url upstream &>/dev/null; then
  output_result "blocked" "${LOCAL_BRANCH:-unknown}" "${UPSTREAM_BRANCH:-unknown}" \
    0 "[]" 0 "[]" false false 0 0 0 \
    "未配置 upstream remote，请先执行 git remote add upstream <url>"
  exit 1
fi

# --- 2. 确定分支名 ---
if [[ -z "$LOCAL_BRANCH" ]]; then
  LOCAL_BRANCH=$(git branch --show-current)
fi
if [[ -z "$UPSTREAM_BRANCH" ]]; then
  UPSTREAM_BRANCH="$LOCAL_BRANCH"
fi

# --- 3. 工作区检查 ---
if [[ -n "$(git status --porcelain -uno)" ]]; then
  output_result "blocked" "$LOCAL_BRANCH" "$UPSTREAM_BRANCH" \
    0 "[]" 0 "[]" false false 0 0 0 \
    "工作区不干净，有未提交的变更。请先提交或 stash 后再执行同步。"
  exit 1
fi

# --- 4. Fetch ---
echo ">>> 正在 fetch origin ..."
git fetch origin
echo ">>> 正在 fetch upstream ..."
git fetch upstream

# --- 5. 检查上游分支是否存在 ---
if ! git rev-parse --verify "upstream/$UPSTREAM_BRANCH" &>/dev/null; then
  output_result "blocked" "$LOCAL_BRANCH" "$UPSTREAM_BRANCH" \
    0 "[]" 0 "[]" false false 0 0 0 \
    "upstream 上不存在分支 $UPSTREAM_BRANCH"
  exit 1
fi

# --- 6. 比较差异 ---
echo ">>> 比较差异 ..."
UA_COMMITS=$(collect_commits "HEAD..upstream/$UPSTREAM_BRANCH")
UA_COUNT=$(git rev-list --count "HEAD..upstream/$UPSTREAM_BRANCH" 2>/dev/null || echo 0)
UA_COUNT=$(echo "$UA_COUNT" | tr -d ' ')

OA_COMMITS=$(collect_commits "HEAD..origin/$LOCAL_BRANCH" 2>/dev/null || echo "[]")
OA_COUNT=$(git rev-list --count "HEAD..origin/$LOCAL_BRANCH" 2>/dev/null || echo 0)
OA_COUNT=$(echo "$OA_COUNT" | tr -d ' ')

# --- 7. 无变更则提前结束 ---
if [[ "$UA_COUNT" -eq 0 ]]; then
  output_result "no_change" "$LOCAL_BRANCH" "$UPSTREAM_BRANCH" \
    "$UA_COUNT" "$UA_COMMITS" "$OA_COUNT" "$OA_COMMITS" \
    false false 0 0 0 ""
  exit 0
fi

# --- 8. origin 领先检查 ---
if [[ "$OA_COUNT" -gt 0 ]]; then
  output_result "blocked" "$LOCAL_BRANCH" "$UPSTREAM_BRANCH" \
    "$UA_COUNT" "$UA_COMMITS" "$OA_COUNT" "$OA_COMMITS" \
    false false 0 0 0 \
    "origin/$LOCAL_BRANCH 领先本地 HEAD $OA_COUNT 个提交，说明 origin 上有本地未拉取的更新。请先执行 git pull 拉取后再重试。"
  exit 1
fi

# --- 9. Merge upstream ---
echo ">>> 正在合并 upstream/$UPSTREAM_BRANCH ..."
MERGE_OK=true
if ! git merge "upstream/$UPSTREAM_BRANCH" --no-edit; then
  git merge --abort 2>/dev/null || true
  output_result "conflict" "$LOCAL_BRANCH" "$UPSTREAM_BRANCH" \
    "$UA_COUNT" "$UA_COMMITS" "$OA_COUNT" "$OA_COMMITS" \
    false false 0 0 0 \
    "合并 upstream/$UPSTREAM_BRANCH 时出现冲突。已执行 git merge --abort，请手动解决冲突后重新执行。"
  exit 1
fi

# --- 10. 统计文件变更（merge 前后对比） ---
read F_ADDED F_MODIFIED F_DELETED <<< "$(count_files "HEAD@{1}..HEAD")"

# --- 11. Push ---
echo ">>> 正在推送 origin/$LOCAL_BRANCH ..."
PUSH_OK=true
PUSH_ERROR=""
if ! git push origin "$LOCAL_BRANCH" 2>&1; then
  PUSH_OK=false
  PUSH_ERROR="推送 origin/$LOCAL_BRANCH 失败。可能原因：远端有更新的提交（non-fast-forward），请先 git pull 再重试；或你对该分支没有推送权限。"
fi

# --- 12. 输出结果 ---
if $PUSH_OK; then
  output_result "success" "$LOCAL_BRANCH" "$UPSTREAM_BRANCH" \
    "$UA_COUNT" "$UA_COMMITS" "$OA_COUNT" "$OA_COMMITS" \
    true true "$F_ADDED" "$F_MODIFIED" "$F_DELETED" ""
else
  output_result "failure" "$LOCAL_BRANCH" "$UPSTREAM_BRANCH" \
    "$UA_COUNT" "$UA_COMMITS" "$OA_COUNT" "$OA_COMMITS" \
    true false "$F_ADDED" "$F_MODIFIED" "$F_DELETED" "$PUSH_ERROR"
  exit 1
fi
