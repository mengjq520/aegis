#!/usr/bin/env bash
# Maintainer-only live eval for dev-workitem (not shipped with the Skill package).
#
# Usage:
#   maintainer/eval/dev-workitem/live/run-agent-eval.sh [workspace] [iteration] [tier|eval-id]
#
# Tiers:
#   full   — all 9 cases (default; release sign-off)
#   smoke  — 3 representative cases (~$1.1 vs ~$3.5)
#
# Env overrides: see agent-env.example.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
EVAL_DIR="$(cd "$(dirname "$0")" && pwd)"
WRAPPER_BIN="$EVAL_DIR/bin"
SKILL_DIR="$ROOT/skills/dev-workitem"
EVALS_FILE="$EVAL_DIR/evals/evals.json"
DEFAULTS_FILE="$EVAL_DIR/defaults.json"

if [[ -f "$EVAL_DIR/agent-env.local.sh" ]]; then
  # shellcheck source=/dev/null
  source "$EVAL_DIR/agent-env.local.sh"
fi

WORKSPACE="${1:-$ROOT/.aegis/runs/evaluations/dev-workitem-cds-static}"
ITERATION="${2:-1}"
TIER_OR_ID="${3:-${AEGIS_EVAL_TIER:-full}}"

HARNESS_BASE_URL="${AEGIS_EVAL_HARNESS_BASE_URL:-${ANTHROPIC_BASE_URL:-https://api.deepseek.com/anthropic}}"
AGENT_MODEL="${AEGIS_EVAL_AGENT_MODEL:-claude-code=deepseek-flash}"
MAX_TOTAL_TOKENS="${AEGIS_EVAL_MAX_TOTAL_TOKENS_PER_CASE:-80000}"
MAX_COST_PER_CASE="${AEGIS_EVAL_MAX_COST_PER_CASE:-0.60}"
BUDGET_ACTION="${AEGIS_EVAL_BUDGET_ACTION:-fail}"

if [[ -f "$DEFAULTS_FILE" ]]; then
  read -r MAX_TOTAL_TOKENS MAX_COST_PER_CASE BUDGET_ACTION SMOKE_IDS_CSV <<EOF
$(python3 - "$DEFAULTS_FILE" <<'PY'
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
budget = data.get("budget", {})
print(
    budget.get("max_total_tokens_per_case", 80000),
    budget.get("max_cost_per_case", 0.60),
    budget.get("budget_action", "fail"),
    ",".join(data.get("smoke_eval_ids", [])),
)
PY
)
EOF
  IFS=',' read -r -a DEFAULT_SMOKE_IDS <<< "${SMOKE_IDS_CSV}"
else
  DEFAULT_SMOKE_IDS=(inbox-routing plan-with-task-detail negative-control-unrelated)
fi

MAX_TOTAL_TOKENS="${AEGIS_EVAL_MAX_TOTAL_TOKENS_PER_CASE:-$MAX_TOTAL_TOKENS}"
MAX_COST_PER_CASE="${AEGIS_EVAL_MAX_COST_PER_CASE:-$MAX_COST_PER_CASE}"
BUDGET_ACTION="${AEGIS_EVAL_BUDGET_ACTION:-$BUDGET_ACTION}"

export PATH="$WRAPPER_BIN:$PATH"
export ANTHROPIC_BASE_URL="${ANTHROPIC_BASE_URL:-$HARNESS_BASE_URL}"

preflight() {
  agent-skill-eval validate "$EVALS_FILE" --strict
  agent-skill-eval doctor \
    --skill "$SKILL_DIR" \
    --evals "$EVALS_FILE" \
    --agent claude-code
}

preflight

args=(
  agent-skill-eval run
  -s "$SKILL_DIR"
  -e "$EVALS_FILE"
  --agent claude-code
  --harness-base-url "$HARNESS_BASE_URL"
  --side-effect-level static
  --no-baseline
  --timeout "${AEGIS_EVAL_TIMEOUT:-300}"
  --concurrency 1
  --max-total-tokens-per-case "$MAX_TOTAL_TOKENS"
  --max-cost-per-case "$MAX_COST_PER_CASE"
  --budget-action "$BUDGET_ACTION"
  -w "$WORKSPACE"
  -i "$ITERATION"
)

if [[ -n "$AGENT_MODEL" ]]; then
  args+=(--agent-model "$AGENT_MODEL")
fi

case "$TIER_OR_ID" in
  full)
    ;;
  smoke)
    smoke_ids=("${AEGIS_EVAL_SMOKE_IDS[@]:-${DEFAULT_SMOKE_IDS[@]}}")
    for eval_id in "${smoke_ids[@]}"; do
      args+=(--eval-id "$eval_id")
    done
    echo "Live tier=smoke cases=${smoke_ids[*]}" >&2
    ;;
  *)
    args+=(--eval-id "$TIER_OR_ID")
    echo "Live tier=single eval-id=$TIER_OR_ID" >&2
    ;;
esac

echo "Live budget: max_total_tokens_per_case=$MAX_TOTAL_TOKENS max_cost_per_case=$MAX_COST_PER_CASE action=$BUDGET_ACTION" >&2

"${args[@]}"
