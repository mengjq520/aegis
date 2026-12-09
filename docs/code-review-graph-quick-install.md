# Aegis code-review-graph quick install

Aegis uses the project-level `.mcp.json` to start the pinned `code-review-graph` MCP server. The quick-install scripts bootstrap Astral `uv` only when `uvx` is missing, then prefetch the pinned CRG package and managed Python runtime.

This is a one-time setup per developer machine. After it succeeds, start Claude Code from the Aegis repository root; Claude Code loads `.mcp.json` and starts the MCP server. No CRG Hooks, extra Skills, automatic graph build, or watch process are installed.

## Windows (PowerShell)

Run from the Aegis repository root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-crg.ps1
```

## macOS / Linux

Run from the Aegis repository root:

```sh
sh ./scripts/install-crg.sh
```

## Verify

After the script reports success:

1. Restart Claude Code from the Aegis repository root.
2. Run `/mcp`.
3. Confirm `code-review-graph` is connected.

The scripts pin CRG to `2.4.0` and the managed Python runtime to `3.12`, matching the repository `.mcp.json`.

## Requirements and security

- Internet access to the official Astral installer and the configured Python package index is required on first setup.
- The scripts install `uv` only if `uvx` is not already on PATH; they do not replace an existing installation.
- The official Astral installer is downloaded and executed when uv is absent. Review it at https://docs.astral.sh/uv/getting-started/installation/ before running if your organization's endpoint policy requires script inspection or internal mirroring.
- No administrator privileges are requested by these scripts.
- No graph database is built or updated. MCP connectivity and graph initialization are separate operations.
- In managed corporate environments, mirror the Astral installer and PyPI package into approved internal repositories if public egress is restricted.
