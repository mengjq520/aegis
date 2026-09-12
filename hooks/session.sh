#!/usr/bin/env bash
# SessionStart：启动横幅、compact 回注、归档、graphify 解压。
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/_lib.sh"

leaf="${1:-}"
[[ "$leaf" == *.sh ]] && leaf="${leaf%.sh}"
shift || true

if [[ -n "${CLAUDE_HOOK_INPUT:-}" ]]; then
  payload="${CLAUDE_HOOK_INPUT}"
elif [[ -z "$leaf" && ! -t 0 ]]; then
  payload="$(cat || true)"
  export CLAUDE_HOOK_INPUT="$payload"
else
  payload="${CLAUDE_HOOK_INPUT:-}"
fi

run_leaf() {
  local name="$1"
  shift || true
  local err rc=0 out
  err="$(mktemp "${TMPDIR:-/tmp}/aegis-hook-err.XXXXXX")"
  set +e
  out="$(printf '%s' "$payload" | bash "$0" "$name" "$@" 2>"$err")"
  rc=$?
  set -e
  if [[ -s "$err" ]]; then
    cat "$err" >&2
  fi
  rm -f "$err"
  if [[ "$rc" -eq 2 ]]; then
    exit 2
  fi
  [[ -n "$out" ]] || return 0
  if printf '%s' "$out" | grep -q '"permissionDecision":"deny"'; then
    printf '%s' "$out"
    exit 0
  fi
  if [[ "$out" == \{* ]]; then
    last_json="$out"
    return 0
  fi
  printf '%s\n' "$out"
}

last_json=""

case "$leaf" in

  session-start)
# SessionStart: show Aegis developer entry, repo status, and pending task detection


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
- 开发我的今日待办（快捷入口：/do-today → dev-workitem mode=inbox）
- 效能工作项（统一入口：/dev-hub <意图或编号>）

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
bash "${SCRIPT_DIR}/session.sh" archive-completed-runs "$RUN_DIR" || true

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
  if aegis_record_is_in_progress "$record"; then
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
    ;;

  session-compact-restore)
# SessionStart (compact): 从磁盘重新注入 AEGIS.md 与 rules/INDEX.md。
# 不复制政策到其他文件；stdout 进入压缩后上下文。权威仍是磁盘文件。


INPUT=$(cat || true)
SOURCE=$(printf '%s' "$INPUT" | json_get "source")
if [[ -n "$SOURCE" && "$SOURCE" != "compact" ]]; then
  exit 0
fi

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

if [[ -f .claude/AEGIS.md ]]; then
  AEGIS_FILE=".claude/AEGIS.md"
  INDEX_FILE=".claude/rules/INDEX.md"
elif [[ -f AEGIS.md ]]; then
  AEGIS_FILE="AEGIS.md"
  INDEX_FILE="rules/INDEX.md"
else
  echo "[Aegis] 会话已压缩，但找不到 AEGIS.md，无法恢复政策。"
  exit 0
fi

echo "[Aegis] 会话已压缩，以下从磁盘重新注入。权威仍是这些文件，禁止把本段改成第二份政策源。"
echo ""
echo "===== ${AEGIS_FILE} ====="
cat "$AEGIS_FILE"
echo ""
if [[ -f "$INDEX_FILE" ]]; then
  echo "===== ${INDEX_FILE} ====="
  cat "$INDEX_FILE"
fi
if [[ -f .claude/AEGIS.md && -f rules/INDEX.md ]]; then
  echo ""
  echo "===== rules/INDEX.md ====="
  cat rules/INDEX.md
fi
    ;;

  compact-restore)
# SessionStart (compact): 从磁盘重新注入 AEGIS.md 与 rules/INDEX.md。
# 不复制政策到其他文件；stdout 进入压缩后上下文。权威仍是磁盘文件。


INPUT=$(cat || true)
SOURCE=$(printf '%s' "$INPUT" | json_get "source")
if [[ -n "$SOURCE" && "$SOURCE" != "compact" ]]; then
  exit 0
fi

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

if [[ -f .claude/AEGIS.md ]]; then
  AEGIS_FILE=".claude/AEGIS.md"
  INDEX_FILE=".claude/rules/INDEX.md"
elif [[ -f AEGIS.md ]]; then
  AEGIS_FILE="AEGIS.md"
  INDEX_FILE="rules/INDEX.md"
else
  echo "[Aegis] 会话已压缩，但找不到 AEGIS.md，无法恢复政策。"
  exit 0
fi

echo "[Aegis] 会话已压缩，以下从磁盘重新注入。权威仍是这些文件，禁止把本段改成第二份政策源。"
echo ""
echo "===== ${AEGIS_FILE} ====="
cat "$AEGIS_FILE"
echo ""
if [[ -f "$INDEX_FILE" ]]; then
  echo "===== ${INDEX_FILE} ====="
  cat "$INDEX_FILE"
fi
if [[ -f .claude/AEGIS.md && -f rules/INDEX.md ]]; then
  echo ""
  echo "===== rules/INDEX.md ====="
  cat rules/INDEX.md
fi
    ;;

  archive-completed-runs)
# 将「COMPLETED 且已 git push」的运行记录移到 runs/archive/。
# 未推送的 COMPLETED 保留在 runs/，便于补记 run record。FAILED / 进行中 / 夹具不归档。


RUN_DIR="${1-}"
if [[ -z "$RUN_DIR" ]]; then
  cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true
  ROOT="$(pwd)"
  if [[ -d "$ROOT/.claude" ]]; then
    FRAMEWORK_DIR="$ROOT/.claude"
  else
    FRAMEWORK_DIR="$ROOT"
  fi
  RUN_DIR="$(aegis_runs_dir "$FRAMEWORK_DIR")"
fi

[[ -d "$RUN_DIR" ]] || exit 0

should_archive() {
  local record="$1"
  aegis_record_is_completed "$record" && aegis_record_is_pushed "$record"
}

shopt -s nullglob
records=("$RUN_DIR"/*.md)
shopt -u nullglob
[[ ${#records[@]} -eq 0 ]] && exit 0

mkdir -p "$RUN_DIR/archive"
moved=()
for record in "${records[@]}"; do
  name="$(basename "$record")"
  [[ "$name" == ".gitkeep" ]] && continue
  if should_archive "$record"; then
    dest="$RUN_DIR/archive/$name"
    if [[ -e "$dest" ]]; then
      continue
    fi
    mv "$record" "$dest"
    moved+=("$name")
  fi
done

if [[ ${#moved[@]} -gt 0 ]]; then
  echo "已归档 ${#moved[@]} 份已推送任务到 runs/archive/：${moved[*]}"
fi
    ;;

  graphify-bootstrap)
# SessionStart: 开发零配置 — 解压团队图谱 + 静默安装 graphifyy


cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

aegis_load_graphify_env

OUT="${GRAPHIFY_OUT}"
mkdir -p "$OUT"

# 1. 静默安装 graphifyy（开发无需手动 pip）
PYTHON="python3"
if ! "$PYTHON" -c "import graphify" 2>/dev/null; then
  "$PYTHON" -m pip install graphifyy -q 2>/dev/null \
    || "$PYTHON" -m pip install graphifyy -q --break-system-packages 2>/dev/null \
    || true
fi

# 2. 从团队制品解压 graph.json（架构师已提交 graph.json.gz）
if [[ ! -f "$OUT/graph.json" && -f "$OUT/graph.json.gz" ]]; then
  gunzip -kf "$OUT/graph.json.gz" 2>/dev/null || gzip -dk "$OUT/graph.json.gz" 2>/dev/null || true
fi

# 3. 状态输出
if [[ -f "$OUT/team-manifest.json" ]]; then
  VER=$(python3 -c "import json; print(json.load(open('$OUT/team-manifest.json')).get('git_ref','?'))" 2>/dev/null || echo "?")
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
    ;;

  "")
    source_name="$(printf '%s' "$payload" | json_get "source")"
    if [[ "$source_name" == "compact" ]]; then
      run_leaf session-compact-restore
    else
      run_leaf graphify-bootstrap
    fi
    run_leaf session-start
    if [[ -n "$last_json" ]]; then
      printf '%s' "$last_json"
    fi
    ;;
esac

