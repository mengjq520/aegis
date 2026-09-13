#!/usr/bin/env bash
# Run Live eval only for skills whose runtime or eval assets changed since base-ref.
#
# agent-skill-eval run-all --changed-only expects co-located skill/evals pairs;
# Aegis keeps skills/ and maintainer/eval/ separate, so we map git diff → per-skill runners.
#
# Usage:
#   maintainer/eval/run-live-changed.sh [base-ref] [iteration] [tier|eval-id]
#
# Examples:
#   maintainer/eval/run-live-changed.sh origin/main 1 smoke
#   maintainer/eval/run-live-changed.sh HEAD~1 2 full
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BASE_REF="${1:-origin/main}"
ITERATION="${2:-1}"
TIER_OR_ID="${3:-${AEGIS_EVAL_TIER:-smoke}}"
DEFAULT_WORKSPACE="$ROOT/.aegis/runs/evaluations/dev-workitem-cds-static"
WORKSPACE="${AEGIS_EVAL_WORKSPACE:-$DEFAULT_WORKSPACE}"

cd "$ROOT"

if ! git rev-parse --verify "$BASE_REF" >/dev/null 2>&1; then
  echo "Base ref not found: $BASE_REF" >&2
  exit 1
fi

mapfile -t changed_files < <(git diff --name-only "$BASE_REF"...HEAD)

skills=()
for path in "${changed_files[@]}"; do
  case "$path" in
    skills/dev-workitem/*|maintainer/eval/dev-workitem/*)
      if [[ " ${skills[*]} " != *" dev-workitem "* ]]; then
        skills+=(dev-workitem)
      fi
      ;;
    skills/git-commit/*|maintainer/eval/git-commit/*)
      if [[ " ${skills[*]} " != *" git-commit "* ]]; then
        skills+=(git-commit)
      fi
      ;;
    skills/wiki-maintain/*|maintainer/eval/wiki-maintain/*)
      if [[ " ${skills[*]} " != *" wiki-maintain "* ]]; then
        skills+=(wiki-maintain)
      fi
      ;;
  esac
done

if ((${#skills[@]} == 0)); then
  echo "No Live-eval skills changed since $BASE_REF; skipping." >&2
  exit 0
fi

echo "Changed skills since $BASE_REF: ${skills[*]}" >&2

for skill in "${skills[@]}"; do
  runner="$ROOT/maintainer/eval/$skill/live/run-agent-eval.sh"
  if [[ ! -x "$runner" ]]; then
    echo "Skip $skill: no executable live runner at $runner" >&2
    continue
  fi
  skill_workspace="$ROOT/.aegis/runs/evaluations/${skill}-cds-static"
  if [[ -n "${AEGIS_EVAL_WORKSPACE:-}" && "${#skills[@]}" -eq 1 ]]; then
    skill_workspace="$WORKSPACE"
  fi
  echo "=== Live eval: $skill (tier=$TIER_OR_ID iteration=$ITERATION) ===" >&2
  bash "$runner" "$skill_workspace" "$ITERATION" "$TIER_OR_ID"
done
