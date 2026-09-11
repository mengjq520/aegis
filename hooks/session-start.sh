#!/usr/bin/env bash
# SessionStart: show Aegis developer entry, repo status, and pending task detection
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"
source "${SCRIPT_DIR}/_domain_rules.sh"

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
- 开发我的今日待办（唯一入口：/do-today → dev-inbox）
- 效能工作项（唯一入口：/dev-hub <需求或T编号>）

Slash 命令：
- /do-today
- /dev-hub <需求编号或T编号>
- /design-task <task_id>
- /do-task <task_id>
- /create-feature <功能描述>
- /hotfix <问题描述>

项目: $(basename "$PWD")
分支: $BRANCH
未提交改动: $CHANGES 个文件
策略: AEGIS.md <policy id="aegis-policy">
INFO

aegis_emit_domain_rules "$ROOT"

RUN_DIR="$(aegis_runs_dir "$AEGIS_DIR")"
bash "${SCRIPT_DIR}/archive-completed-runs.sh" "$RUN_DIR" || true

shopt -s nullglob
active_in_progress=()
for _rec in "$RUN_DIR"/*.md; do
  grep -q "<!-- aegis:sample-fixture -->" "$_rec" 2>/dev/null && continue
  aegis_record_is_in_progress "$_rec" && active_in_progress+=("$_rec")
done
shopt -u nullglob
if [[ ${#active_in_progress[@]} -eq 1 ]]; then
  aegis_write_active_task "$RUN_DIR" "$(basename "${active_in_progress[0]}" .md)"
fi

TRACE_SCRIPT="$AEGIS_DIR/workflows/scripts/aegis_trace.py"
if [[ -f "$TRACE_SCRIPT" ]]; then
  health_out=""
  if health_out="$(python3 "$TRACE_SCRIPT" healthcheck --runs-dir "$RUN_DIR" --repo-root "$ROOT" 2>/dev/null)"; then
    if [[ -n "$health_out" ]]; then
      echo ""
      echo "$health_out"
    fi
  fi
fi

# === 检测未完成任务 ===
if [[ ! -d "$RUN_DIR" ]]; then
  exit 0
fi

shopt -s nullglob
all_records=("$RUN_DIR"/*.md)
shopt -u nullglob
[[ ${#all_records[@]} -eq 0 ]] && exit 0

pending_tasks=()
blocked_tasks=()
ac_gap_tasks=()
ac_ambiguous_tasks=()

for record in "${all_records[@]}"; do
  task_id=$(basename "$record" .md)
  [[ "$task_id" == ".gitkeep" ]] && continue
  grep -q '<!-- aegis:sample-fixture -->' "$record" 2>/dev/null && continue

  in_progress=false
  if grep -qE '当前阶段[[:space:]]*\|[[:space:]]*in-progress|状态：in-progress|\| in-progress|任务状态[[:space:]]*\|[[:space:]]*(PENDING|ANALYZING|PLANNING|EXECUTING|VALIDATING|REVIEWING|WAITING_GATE|WAITING_HUMAN|FAILED)|status:[[:space:]]*FAILED' "$record" 2>/dev/null; then
    in_progress=true
  fi
  [[ "$in_progress" == true ]] || continue

  if grep -qE '^## 变更契约' "$record" 2>/dev/null; then
    if ! grep -qE 'AC 跳过原因：[[:space:]]*\S' "$record" 2>/dev/null; then
      if ! grep -qE 'AC-[0-9]+' "$record" 2>/dev/null; then
        ac_gap_tasks+=("$task_id")
      fi
    fi
    lint_out=""
    if ! lint_out=$(aegis_ac_lint "$record" "$AEGIS_DIR" 2>/dev/null); then
      ac_ambiguous_tasks+=("$task_id：$(printf '%s' "$lint_out" | tr '\n' '；')")
    fi
  fi

  if grep -qE '任务状态[[:space:]]*\|[[:space:]]*FAILED|^status:[[:space:]]*FAILED' "$record" 2>/dev/null; then
    pending_tasks+=("$task_id（FAILED，继续修复）")
  elif grep -qE '\| blocked' "$record" 2>/dev/null; then
    blocked_stage=$(grep -E '\| blocked' "$record" 2>/dev/null | head -1 | awk -F'|' '{print $1}' | xargs)
    blocked_tasks+=("$task_id（阻断于：${blocked_stage}）")
  else
    pending_stage=$(grep -E '\| pending' "$record" 2>/dev/null | head -1 | awk -F'|' '{print $1}' | xargs || true)
    if [[ -n "$pending_stage" ]]; then
      pending_tasks+=("$task_id（下一步：${pending_stage}）")
    else
      pending_tasks+=("$task_id（in-progress）")
    fi
  fi
done

if [[ ${#blocked_tasks[@]} -gt 0 || ${#pending_tasks[@]} -gt 0 || ${#ac_gap_tasks[@]} -gt 0 || ${#ac_ambiguous_tasks[@]} -gt 0 ]]; then
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "检测到未完成任务："
  for t in "${pending_tasks[@]}"; do
    echo "   $t → 输入 /do-task $(echo "$t" | cut -d'（' -f1) 继续"
  done
  for t in "${blocked_tasks[@]}"; do
    echo "   $t → 需先处理阻断原因"
  done
  for t in "${ac_gap_tasks[@]}"; do
    echo "   $t 变更契约缺少 AC-n，编码前请补验收条款或「AC 跳过原因」"
  done
  for t in "${ac_ambiguous_tasks[@]}"; do
    echo "   $t"
  done
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
fi
