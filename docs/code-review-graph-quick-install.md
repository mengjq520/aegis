# Aegis code-review-graph MCP

Aegis declares the pinned `code-review-graph==2.4.0` MCP server in the repository root `.mcp.json`. Claude Code starts it through `uvx`.

## Supported platforms

- Windows 10/11: Claude Code can be launched from either Command Prompt (CMD) or PowerShell. Aegis uses the built-in `powershell.exe` process for first-run preparation; it does not depend on the terminal that launched Claude Code.
- macOS: Aegis uses the system `/bin/sh` and `curl`.
- Linux is not a supported target for this integration.

## First launch

1. Install or update Aegis as usual and enable the plugin.
2. Start Claude Code.
3. If `uvx` is missing, the native Aegis hooks module installs Astral uv, prepares Python 3.12, and prefetches CRG 2.4.0.
4. Claude Code starts MCP servers before the session-start hook runs. Therefore, after a first-time installation, close Claude Code and the current terminal, open a new CMD/PowerShell window on Windows or a new Terminal window on macOS, then start Claude Code again so the MCP process inherits the updated PATH.
5. Run `/mcp` and confirm `code-review-graph` is connected.

If `uvx` is already available, no bootstrap is needed: the `.mcp.json` command lets `uvx` fetch and cache the pinned CRG package automatically.

## Requirements

- Claude Code **v2.1.287 or later**, which supports native JavaScript hooks modules (mods).
- First-time setup requires network access to `astral.sh` and the configured Python package index.
- Windows uses the built-in Windows PowerShell 5.1 executable, so neither Git Bash nor a separately installed PowerShell 7 is required.
- macOS uses its built-in `/bin/sh`; no Homebrew installation of PowerShell is required.

For restricted enterprise networks, use approved internal mirrors for the Astral installer and Python package index.

## Scope

- No standalone `scripts/` directory or external Node.js runtime.
- One native hooks module under the existing `hooks/` directory handles both platform selection and Aegis routing-context injection.
- No Linux branch.
- No automatic graph build, graph update, or watch process.
- Installation failure is reported but does not block the Aegis session.
