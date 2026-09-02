#!/usr/bin/env bash
# Skill 验证门控：失败只回滚参数中的 Skill/Agent 文件，禁止回滚 Wiki。
# 用法: aegis-skill-gate.sh <file> [<file>...]
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "usage: aegis-skill-gate.sh <file> [<file>...]" >&2
  exit 2
fi

for f in "$@"; do
  case "$f" in
    *.aegis/wiki/*|.aegis/wiki/*|*/.aegis/wiki/*|*/wiki/patterns/*|wiki/*)
      echo "aegis-skill-gate: refusing wiki path: $f" >&2
      exit 2
      ;;
  esac
  if echo "$f" | grep -qE '(^|/)\.aegis/wiki(/|$)|(^|/)\.claude/\.aegis/wiki(/|$)'; then
    echo "aegis-skill-gate: refusing wiki path: $f" >&2
    exit 2
  fi
done

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$ROOT"

validate() {
  if [[ -n "${AEGIS_GATE_VALIDATE_CMD:-}" ]]; then
    # 测试注入；生产路径不设此变量。
    bash -lc "${AEGIS_GATE_VALIDATE_CMD}"
    return $?
  fi
  python3 skills/scripts/aegis_harness.py validate
  local touches_hooks=false
  for f in "$@"; do
    case "$f" in
      hooks/*|*/hooks/*) touches_hooks=true ;;
    esac
  done
  if [[ "$touches_hooks" == true ]]; then
    bash -n hooks/*.sh
  fi
}

if ! validate "$@"; then
  git checkout -- "$@"
  exit 1
fi

exit 0
