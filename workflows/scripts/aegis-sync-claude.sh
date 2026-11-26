#!/usr/bin/env bash
# 将框架资产同步到业务仓 .claude/。默认只打印差异，不写入；--apply 才落地。
# 禁止把本脚本的默认调用当成只读检查之外的隐式覆盖。
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$ROOT"

APPLY=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) APPLY=1 ;;
    --diff) APPLY=0 ;;
    -h|--help)
      echo "usage: aegis-sync-claude.sh [--diff|--apply]"
      exit 0
      ;;
    *)
      echo "unknown argument: $1" >&2
      exit 2
      ;;
  esac
  shift
done

if [[ -d "$ROOT/hooks" && -f "$ROOT/settings.json" ]]; then
  SRC="$ROOT"
elif [[ -d "$ROOT/.claude/hooks" && -f "$ROOT/.claude/settings.json" ]]; then
  echo "当前仓以 .claude/ 为框架根；若需更新请 pull submodule 或在 aegis-platform 源仓执行本脚本。" >&2
  SRC="$ROOT/.claude"
else
  echo "找不到 Aegis 框架资产（hooks/ + settings.json）" >&2
  exit 1
fi

DEST="$ROOT/.claude"
TRACE_SRC="$SRC/workflows/scripts/aegis_trace.py"
if [[ ! -f "$TRACE_SRC" ]]; then
  echo "缺少 $TRACE_SRC" >&2
  exit 1
fi

echo "同步计划 SRC=$SRC DEST=$DEST"
python3 "$TRACE_SRC" settings-sync --src "$SRC/settings.json" --dest "$DEST/settings.json" --mode diff

if [[ "$APPLY" -ne 1 ]]; then
  echo "未写入。确认差异后执行：bash workflows/scripts/aegis-sync-claude.sh --apply"
  exit 0
fi

mkdir -p "$DEST/hooks" "$DEST/workflows/scripts" "$DEST/.aegis/runs/raw"
rsync -a --exclude 'tests/' --exclude '.*' "$SRC/hooks/" "$DEST/hooks/"
python3 "$TRACE_SRC" settings-sync --src "$SRC/settings.json" --dest "$DEST/settings.json" --mode apply >/dev/null
for script in \
  aegis_trace.py \
  aegis_evolution_rollout.py \
  aegis-capability-adopt.py \
  aegis-skill-eval.py \
  aegis_wiki.py \
  aegis_skill_propose.py \
  aegis_wikiskill_loop.py \
  aegis_evolution_dataset.py \
  aegis_verify_exec.py \
  resolve_skill_path.py
do
  if [[ -f "$SRC/workflows/scripts/$script" ]]; then
    install -m 644 "$SRC/workflows/scripts/$script" "$DEST/workflows/scripts/$script"
  fi
done
install -m 755 "$SRC/workflows/scripts/aegis-sync-claude.sh" "$DEST/workflows/scripts/aegis-sync-claude.sh"
if [[ -f "$SRC/statusline" ]]; then
  install -m 755 "$SRC/statusline" "$DEST/statusline"
fi

mkdir -p "$DEST/skills" "$DEST/workflows/policies"
if [[ -d "$SRC/skills" ]]; then
  if [[ -f "$SRC/skills/install-manifest.json" ]]; then
    install -m 644 "$SRC/skills/install-manifest.json" "$DEST/skills/install-manifest.json"
  fi
  for node in "$SRC/skills"/*/; do
    [[ -d "$node" && -f "$node/SKILL.md" ]] || continue
    name="$(basename "$node")"
    mkdir -p "$DEST/skills/$name"
    rsync -a --exclude '.*' "$node" "$DEST/skills/$name/"
  done
fi
if [[ -d "$SRC/workflows/policies" ]]; then
  rsync -a --exclude '.*' "$SRC/workflows/policies/" "$DEST/workflows/policies/"
fi

echo "已同步 → $DEST"
RUNS_DIR="$ROOT/.aegis/runs"
if [[ ! -d "$RUNS_DIR" ]]; then
  RUNS_DIR="$DEST/.aegis/runs"
fi
python3 "$DEST/workflows/scripts/aegis_trace.py" healthcheck --runs-dir "$RUNS_DIR" --repo-root "$ROOT" || true
