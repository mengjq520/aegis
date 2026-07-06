#!/usr/bin/env bash
# SessionStart: show Aegis developer entry, repo status, and pending task detection
set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

ROOT="$(pwd)"
if [[ -d "$ROOT/.claude" ]]; then
  AEGIS_DIR="$ROOT/.claude"
else
  AEGIS_DIR="$ROOT"
fi

BRANCH=$(git branch --show-current 2>/dev/null || echo "-")
CHANGES=$(git status --short 2>/dev/null | wc -l | xargs)

cat <<INFO
Aegis 开发环境已就绪

开发者入口：
- 开发我的今日待办
- 按 do-task 流程处理 RW-xxxxx

Slash 命令：
- /do-today
- /do-task <task_id>
- /hotfix <问题描述>

项目: $(basename "$PWD")
分支: $BRANCH
未提交改动: $CHANGES 个文件
策略: CLAUDE.md <policy id="aegis-platform-policy">
INFO

# === 检测未完成任务 ===
RUN_DIR="$AEGIS_DIR/.aegis/runs"
if [[ ! -d "$RUN_DIR" ]]; then
  exit 0
fi

shopt -s nullglob
records=("$RUN_DIR"/*.md)
shopt -u nullglob
[[ ${#records[@]} -eq 0 ]] && exit 0

pending_tasks=()
blocked_tasks=()

for record in "${records[@]}"; do
  task_id=$(basename "$record" .md)
  [[ "$task_id" == ".gitkeep" ]] && continue

  # 已全部完成则跳过
  if grep -qE '回填任务单 \| done|是否已回填：是' "$record" 2>/dev/null; then
    completed_steps=$(grep -cE '\| done' "$record" 2>/dev/null || echo 0)
    total_steps=$(grep -cE '\| (done|pending|blocked|skipped)' "$record" 2>/dev/null || echo 0)
    if [[ "$completed_steps" -ge "$total_steps" && "$total_steps" -gt 0 ]]; then
      continue
    fi
  fi

  if grep -qE '\| blocked' "$record" 2>/dev/null; then
    blocked_stage=$(grep -E '\| blocked' "$record" 2>/dev/null | head -1 | awk -F'|' '{print $1}' | xargs)
    blocked_tasks+=("$task_id（阻断于：${blocked_stage}）")
  elif grep -qE '\| pending' "$record" 2>/dev/null; then
    pending_stage=$(grep -E '\| pending' "$record" 2>/dev/null | head -1 | awk -F'|' '{print $1}' | xargs)
    pending_tasks+=("$task_id（下一步：${pending_stage}）")
  fi
done

if [[ ${#blocked_tasks[@]} -gt 0 || ${#pending_tasks[@]} -gt 0 ]]; then
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "?  检测到未完成任务："
  for t in "${pending_tasks[@]}"; do
    echo "   ? $t → 输入 /do-task $(echo "$t" | cut -d'（' -f1) 继续"
  done
  for t in "${blocked_tasks[@]}"; do
    echo "   ? $t → 需先处理阻断原因"
  done
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
fi
