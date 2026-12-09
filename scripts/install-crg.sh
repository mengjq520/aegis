#!/usr/bin/env sh
set -eu

CRG_VERSION="2.4.0"
PYTHON_VERSION="3.12"

say() { printf '%s\n' "[Aegis CRG] $*"; }
fail() { say "ERROR: $*" >&2; exit 1; }

if ! command -v uvx >/dev/null 2>&1; then
  say "uv/uvx not found; installing uv with the official Astral installer..."
  command -v curl >/dev/null 2>&1 || fail "curl is required to bootstrap uv."
  INSTALLER_FILE="$(mktemp)"
  trap 'rm -f "$INSTALLER_FILE"' EXIT HUP INT TERM
  curl -fLsS https://astral.sh/uv/install.sh -o "$INSTALLER_FILE" || fail "Could not download the official uv installer."
  sh "$INSTALLER_FILE" || fail "The official uv installer failed."

  # The installer updates the user PATH for future shells. Resolve the binary
  # directly so this script works without restarting the current shell.
  UVX_BIN="${HOME}/.local/bin/uvx"
  [ -x "$UVX_BIN" ] || UVX_BIN="${HOME}/.cargo/bin/uvx"
  [ -x "$UVX_BIN" ] || fail "uvx was installed but could not be found. Open a new terminal and rerun this script."
else
  UVX_BIN="$(command -v uvx)"
fi

say "Preparing code-review-graph ${CRG_VERSION} with Python ${PYTHON_VERSION}..."
"$UVX_BIN" --python "$PYTHON_VERSION" "code-review-graph@${CRG_VERSION}" --version

say "Done. CRG is cached and ready for Claude Code."
say "Restart Claude Code from the Aegis repository root, then run /mcp."
