#!/usr/bin/env bash
# 为单次 rollout case 导出 evolution raw 路由环境变量。
# 用法：eval "$(bash workflows/scripts/aegis-evolution-case.sh proposal-001 1 learn-001)"
set -euo pipefail

if [[ $# -ne 3 ]]; then
  echo "usage: aegis-evolution-case.sh <evolution-id> <iteration> <case-id>" >&2
  exit 2
fi

EVOLUTION_ID="$1"
ITERATION="$2"
CASE_ID="$3"

if [[ ! "$ITERATION" =~ ^[0-9]+$ ]] || (( 10#$ITERATION < 1 )); then
  echo "iteration must be a positive integer" >&2
  exit 2
fi

printf 'export AEGIS_EVOLUTION_ID=%q\n' "$EVOLUTION_ID"
printf 'export AEGIS_ITERATION=%q\n' "$ITERATION"
printf 'export AEGIS_CASE_ID=%q\n' "$CASE_ID"
printf 'export AEGIS_EVOLUTION_ROLE=inference\n'
printf 'unset AEGIS_TASK_ID\n'
ROUTE="Raw trace route: runs/raw/evolutions/$EVOLUTION_ID/iter-$ITERATION/cases/$CASE_ID/trace.jsonl"
printf 'printf "%%s\\n" %q\n' "$ROUTE"
