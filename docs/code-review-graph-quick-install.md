# Aegis code-review-graph quick install

Aegis starts the pinned `code-review-graph` MCP server through the project-level `.mcp.json`. No repository installer scripts are needed.

## 1. Install uv (skip if `uvx` is already available)

Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

macOS / Linux:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

After installation, open a new terminal so the updated PATH is loaded.

## 2. Prefetch CRG and its Python runtime

Run the same command on Windows, macOS, and Linux:

```sh
uvx --python 3.12 code-review-graph@2.4.0 --version
```

This obtains the managed Python 3.12 runtime and the pinned CRG 2.4.0 package. The package is cached for subsequent MCP starts.

## 3. Start Claude Code

From the Aegis repository root:

```sh
claude
```

Run `/mcp` and confirm `code-review-graph` is connected.

## Notes

- `.mcp.json` remains the single MCP startup configuration for all supported platforms.
- No extra repository scripts, Hooks, vendor Skills, or Workflow changes are required.
- Installing the MCP does not build or update the code graph.
- First-time setup requires access to the official Astral installer and the configured Python package index. For restricted enterprise networks, use approved internal mirrors.
- Review the [official uv installation guide](https://docs.astral.sh/uv/getting-started/installation/) before executing installer commands if required by your organization's software supply-chain policy.
