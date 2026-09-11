#!/usr/bin/env bash
# PreToolUse (Bash): guard Git delivery, recursive deletion, and direct destructive database commands.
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
if [[ -d "${ROOT_DIR}/.claude/skills/git-commit" ]]; then
  FRAMEWORK_DIR="${ROOT_DIR}/.claude"
else
  FRAMEWORK_DIR="${ROOT_DIR}"
fi
SKILL_DIR="${FRAMEWORK_DIR}/skills/git-commit"
COMMIT_SCRIPT="${SKILL_DIR}/script/git-commit.sh"
STATUS_SCRIPT="${SKILL_DIR}/script/git-status.sh"
UPDATE_SCRIPT="${SKILL_DIR}/script/git-update.sh"
COMMIT_TEMPLATE="${SKILL_DIR}/template/commit-template.txt"

HOOK_INPUT="$(read_hook_input || true)"
[[ -z "${HOOK_INPUT}" ]] && exit 0
CMD="$(printf "%s" "${HOOK_INPUT}" | json_get "command")"

[[ -z "${CMD}" ]] && exit 0

if printf "%s" "${CMD}" | grep -qE 'git[[:space:]]+push.*(--force|-f)([[:space:]]|$)'; then
  {
    echo "[GIT-SAFETY-GUARD] Force Push is blocked."
    echo "[GIT-SAFETY-GUARD] Agent cannot bypass branch history safety; review and run manually only under an approved recovery procedure."
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qE 'git[[:space:]]+push.*([[:space:]/])(main|master)([[:space:]]|$)'; then
  {
    echo "[GIT-SAFETY-GUARD] Direct push to a protected branch is blocked."
    echo "[GIT-SAFETY-GUARD] Use the reviewed merge/CI delivery path."
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qiE 'git.*--no-verify|\[skip[[:space:]]+ci\]|\[ci[[:space:]]+skip\]'; then
  {
    echo "[GIT-SAFETY-GUARD] Bypassing Git hooks or CI is blocked."
    echo "[GIT-SAFETY-GUARD] Fix the failing gate or record an approved recovery procedure; Agent cannot bypass it."
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qE 'git[[:space:]]+reset[[:space:]]+--hard|git[[:space:]]+clean[[:space:]]+[^;&|]*-[^[:space:]]*f'; then
  {
    echo "[GIT-SAFETY-GUARD] Destructive Git reset/clean is blocked."
    echo "[GIT-SAFETY-GUARD] Preserve recoverability; inspect exact targets and use a reviewed recovery procedure."
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qE '^[[:space:]]*(sh[[:space:]]+)?"?[^;&|]*git-commit\.sh"?([[:space:]]+[^;&|]*)?[[:space:]]*$'; then
  exit 0
fi

if printf "%s" "${CMD}" | grep -qE '^git commit(\s|$)'; then
  {
    echo "[GIT-COMMIT-GUARD] Direct 'git commit' is blocked."
    echo "[GIT-COMMIT-GUARD] You must use skill: git-commit."
    echo "[GIT-COMMIT-GUARD] Recommended flow:"
    echo "  1) sh \"${UPDATE_SCRIPT}\""
    echo "  2) sh \"${STATUS_SCRIPT}\""
    echo "  3) COMMIT_MSG=\$(mktemp \"\${TMPDIR:-/tmp}/aegis-commit-XXXXXX\") && cp \"${COMMIT_TEMPLATE}\" \"\$COMMIT_MSG\""
    echo "  4) fill \"\$COMMIT_MSG\""
    echo "  5) sh \"${COMMIT_SCRIPT}\" -f \"\$COMMIT_MSG\""
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qE '(^|[[:space:]])rm[[:space:]]+([^;&|]*[[:space:]]+)?(-[[:alnum:]]*r[[:alnum:]]*|--recursive)([[:space:]]|$)'; then
  {
    echo "[RM-RECURSIVE-GUARD] Recursive rm is blocked for safety."
    echo "[RM-RECURSIVE-GUARD] This command can cause irreversible data loss."
    echo "[RM-RECURSIVE-GUARD] Review exact targets and use a recoverable operation when possible."
  } >&2
  exit 2
fi

if printf "%s" "${CMD}" | grep -qiE '(psql|mysql|sqlplus|beeline).*(DROP|TRUNCATE|DELETE|UPDATE)[[:space:]]+'; then
  {
    echo "[DATABASE-SAFETY-GUARD] Direct destructive database execution is blocked."
    echo "[DATABASE-SAFETY-GUARD] Review scope, backup/rollback and explicit authorization before running it manually."
  } >&2
  exit 2
fi

exit 0
