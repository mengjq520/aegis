#!/usr/bin/env bash
# PreToolUse (Write|Edit): block direct .xml writes; use xml-encoding-safe-edit skill
set -euo pipefail

if [[ "${ALLOW_XML_DIRECT_WRITE:-0}" == "1" ]]; then
  exit 0
fi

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
SKILL_SCRIPT="${ROOT_DIR}/skills/xml-encoding-safe-edit/scripts/xml_edit.sh"
if [[ ! -f "${SKILL_SCRIPT}" ]]; then
  SKILL_SCRIPT="${HOME}/.claude/skills/xml-encoding-safe-edit/scripts/xml_edit.sh"
fi

HOOK_INPUT="$(read_hook_input || true)"
[[ -z "${HOOK_INPUT}" ]] && exit 0

CANDIDATE_PATHS="$(
  printf "%s" "${HOOK_INPUT}" | perl -0777 -ne '
    while (/"(?:file_path|filePath|target_file|targetFile|path)"\s*:\s*"([^"]+)"/g) {
      print "$1\n";
    }
  '
)"

while IFS= read -r raw_path; do
  [[ -z "${raw_path}" ]] && continue
  lower_path="$(printf "%s" "${raw_path}" | tr '[:upper:]' '[:lower:]')"
  if [[ "${lower_path}" == *.xml ]]; then
    cat >&2 <<EOF
[XML-GUARD] Direct XML editing is blocked (see CLAUDE.md policy).
[XML-GUARD] File: ${raw_path}
[XML-GUARD] Use: bash "${SKILL_SCRIPT}" --file "${raw_path}" --old "<old>" --new "<new>"
EOF
    exit 2
  fi
done <<< "${CANDIDATE_PATHS}"

exit 0
