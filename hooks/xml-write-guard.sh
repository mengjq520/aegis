#!/usr/bin/env bash
# PreToolUse (Write|Edit|MultiEdit): block direct .xml writes; use a safe XML edit process.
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
if [[ -d "${ROOT_DIR}/.claude" ]]; then
  FRAMEWORK_DIR="${ROOT_DIR}/.claude"
else
  FRAMEWORK_DIR="${ROOT_DIR}"
fi
SKILL_SCRIPT="${FRAMEWORK_DIR}/skills/xml-encoding-safe-edit/scripts/xml_edit.sh"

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
[XML-GUARD] Direct XML editing is blocked (see AEGIS.md policy).
[XML-GUARD] File: ${raw_path}
[XML-GUARD] Use a confirmed safe XML edit process before changing XML files.
$(if [[ -f "${SKILL_SCRIPT}" ]]; then printf '[XML-GUARD] Local helper: bash "%s" --file "%s" --old "<old>" --new "<new>"\n' "${SKILL_SCRIPT}" "${raw_path}"; else printf '[XML-GUARD] No project helper found. Use a trusted global xml-encoding-safe-edit skill or ask the user to approve a safe byte-preserving edit script.\n'; fi)
EOF
    exit 2
  fi
done <<< "${CANDIDATE_PATHS}"

exit 0
