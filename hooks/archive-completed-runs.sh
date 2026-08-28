#!/usr/bin/env bash
# 将「已完成且完成日早于今天」的运行记录移到 runs/archive/。
# 只归档 COMPLETED。FAILED 未干完，留在 runs/ 继续改。不归档进行中任务、夹具。
# 无完成时间时用文件 mtime 的日历日。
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
  python3 - "$1" <<'PY'
import os, re, sys
from datetime import date

path = sys.argv[1]
today = date.fromisoformat(os.environ.get("AEGIS_TODAY", date.today().isoformat()))
text = open(path, encoding="utf-8").read()
if "<!-- aegis:sample-fixture -->" in text:
    sys.exit(2)
status = ""
m = re.search(r"\|\s*任务状态\s*\|\s*([^|]+)\|", text)
if m:
    status = m.group(1).strip()
if not status:
    m = re.search(r"(?m)^status:\s*(\S+)", text)
    if m:
        status = m.group(1).strip()
if status != "COMPLETED":
    sys.exit(2)
comp = ""
m = re.search(r"\|\s*完成时间\s*\|\s*([^|]+)\|", text)
if m:
    comp = m.group(1).strip()
if not re.match(r"\d{4}-\d{2}-\d{2}", comp):
    m = re.search(r"(?m)^(?:完成时间|completed_at):\s*(\S+)", text)
    if m:
        comp = m.group(1).strip()
day = None
if re.match(r"\d{4}-\d{2}-\d{2}", comp):
    day = date.fromisoformat(comp[:10])
if day is None:
    day = date.fromtimestamp(os.path.getmtime(path))
sys.exit(0 if day < today else 2)
PY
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
  echo "已归档 ${#moved[@]} 份结束任务到 runs/archive/：${moved[*]}"
fi
