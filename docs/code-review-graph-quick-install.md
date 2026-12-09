# Aegis code-review-graph MCP

Aegis configures the pinned `code-review-graph==2.4.0` MCP server in the root `.mcp.json`.

## Installation

No separate installer command or `scripts/` directory is required.

1. Install or update Aegis as usual.
2. Start Claude Code in a project where the Aegis plugin is enabled.
3. On the first session, the existing Aegis `SessionStart` hook checks for `uvx`. If it is missing, it installs Astral uv using the official platform installer, then prefetches Python 3.12 and CRG 2.4.0.
4. Because Claude Code starts MCP servers before running `SessionStart` hooks, close Claude Code and start it again from a new terminal after the first-time bootstrap message.
5. Run `/mcp` and confirm `code-review-graph` is connected.

The hook is idempotent: when `uvx` is already available, it does not reinstall uv. The MCP configuration then lets `uvx` manage the pinned CRG package and its cache.

## Platform handling

- Windows: the existing Bash hook invokes the official Astral PowerShell installer.
- macOS and Linux: the hook downloads and runs the official Astral shell installer.
- All platforms use the same `.mcp.json`, Python 3.12, and CRG 2.4.0.

First-time setup requires network access to `astral.sh` and the configured Python package index. Restricted enterprise environments should use approved internal mirrors.

## Scope

- No separate repository installer scripts or `scripts/` directory.
- No extra CRG Hooks, vendor Skills, or Workflow changes.
- No automatic graph build, graph update, or watch process.
- If installation fails, the session continues and reports the issue; graph-query can continue with source inspection.
