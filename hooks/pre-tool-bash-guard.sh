#!/usr/bin/env bash
# PreToolUse (Bash): guard direct `git commit` usage and dangerous `rm -rf` commands.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/_json_utils.sh"

read_hook_input() {
  if [[ -n "${CLAUDE_HOOK_INPUT:-}" ]]; then
    printf "%s" "${CLAUDE_HOOK_INPUT}"
    return 0
  fi
  if [[ ! -t 0 ]]; then
    cat
    return 0
  fi
  return 1
}

ROOT_DIR="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
if [[ -d "${ROOT_DIR}/.claude/skills/git-commit-workflow" ]]; then
  FRAMEWORK_DIR="${ROOT_DIR}/.claude"
else
  FRAMEWORK_DIR="${ROOT_DIR}"
fi
SKILL_DIR="${FRAMEWORK_DIR}/skills/git-commit-workflow"
COMMIT_SCRIPT="${SKILL_DIR}/script/git-commit.sh"
STATUS_SCRIPT="${SKILL_DIR}/script/git-status.sh"
UPDATE_SCRIPT="${SKILL_DIR}/script/git-update.sh"
COMMIT_TEMPLATE="${SKILL_DIR}/template/commit-template.txt"

HOOK_INPUT="$(read_hook_input || true)"
[[ -z "${HOOK_INPUT}" ]] && exit 0
CMD="$(printf "%s" "${HOOK_INPUT}" | json_get "command")"

[[ -z "${CMD}" ]] && exit 0

if printf "%s" "${CMD}" | grep -qE 'git-commit\.sh|git commit -F '; then
  exit 0
fi

if printf "%s" "${CMD}" | grep -qE '^git commit(\s|$)'; then
  {
    echo "[GIT-COMMIT-GUARD] Direct 'git commit' is blocked."
    echo "[GIT-COMMIT-GUARD] You must use skill: git-commit-workflow."
    echo "[GIT-COMMIT-GUARD] Recommended flow:"
    echo "  1) sh \"${UPDATE_SCRIPT}\""
    echo "  2) sh \"${STATUS_SCRIPT}\""
    echo "  3) cp \"${COMMIT_TEMPLATE}\" /tmp/commit-msg.txt"
    echo "  4) fill /tmp/commit-msg.txt"
    echo "  5) sh \"${COMMIT_SCRIPT}\" -f /tmp/commit-msg.txt"
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qE '\brm\s+.*-rf\b'; then
  {
    echo "[RM-RF-GUARD] 'rm -rf' is blocked for safety."
    echo "[RM-RF-GUARD] This command can cause irreversible data loss."
    echo "[RM-RF-GUARD] If you are absolutely certain, manually review and run it yourself."
  } >&2
  exit 2
fi

exit 0
