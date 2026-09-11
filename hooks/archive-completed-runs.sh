#!/usr/bin/env bash
# 将「COMPLETED 且已 git push」的运行记录移到 runs/archive/。
# 未推送的 COMPLETED 保留在 runs/，便于补记 run record。FAILED / 进行中 / 夹具不归档。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/_json_utils.sh"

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
