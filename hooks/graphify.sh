#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

bootstrap() {
  mkdir -p "$GRAPHIFY_OUT"

  PYTHON="python3"
  if ! "$PYTHON" -c "import graphify" 2>/dev/null; then
    "$PYTHON" -m pip install graphifyy -q 2>/dev/null \
      || "$PYTHON" -m pip install graphifyy -q --break-system-packages 2>/dev/null \
      || true
  fi

  if [[ ! -f "$GRAPHIFY_OUT/graph.json" && -f "$GRAPHIFY_OUT/graph.json.gz" ]]; then
    gunzip -kf "$GRAPHIFY_OUT/graph.json.gz" 2>/dev/null || gzip -dk "$GRAPHIFY_OUT/graph.json.gz" 2>/dev/null || true
  fi
}

query() {
  local graph="${GRAPHIFY_OUT}/graph.json"
  [[ -f "$graph" ]] || return 0

  python3 -c '
import json
import re
import shutil
import subprocess
import sys

try:
    prompt = json.load(sys.stdin).get("prompt", "")
except (ValueError, AttributeError):
    sys.exit(0)

if not isinstance(prompt, str) or re.match(r"^/[A-Za-z]", prompt):
    sys.exit(0)
if len("".join(prompt.split())) < 6:
    sys.exit(0)

binary = shutil.which("graphify")
if not binary:
    sys.exit(0)

graph = sys.argv[1]

def lookup(args, seconds):
    try:
        result = subprocess.run(
            [binary, *args, "--graph", graph],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, timeout=seconds, check=True,
        )
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return ""
    return result.stdout.strip()

sections = []
result = lookup(["query", prompt, "--budget", "2000"], 16)
if result:
    sections.append("Graphify query\n" + result)

symbol = re.search(r"[A-Z][a-zA-Z0-9]{2,}", prompt)
if symbol:
    result = lookup(["explain", symbol.group()], 7)
    if result:
        sections.append("Graphify explain\n" + "\n".join(result.splitlines()[:25]))

if sections:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": "\n\n".join(sections),
    }}, ensure_ascii=False))
' "$graph"
}

case "${1:-}" in
  bootstrap|query)
    if [[ -n "${CLAUDE_PROJECT_DIR:-}" ]]; then
      cd "$CLAUDE_PROJECT_DIR" || exit 0
    fi
    # shellcheck disable=SC1091
    source "${SCRIPT_DIR}/graphify-env.sh"
    "$1"
    ;;
  *)
    exit 2
    ;;
esac
