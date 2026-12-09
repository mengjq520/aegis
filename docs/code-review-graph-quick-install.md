# Aegis code-review-graph MCP

Aegis starts the pinned `code-review-graph==2.4.0` MCP server directly with Python. It does not require uv, uvx, pipx, Node.js, or Git Bash.

## Supported platforms

- Windows 10/11: Claude Code can be launched from CMD or PowerShell. The hook invokes the `python3` command, which is provided as a compatibility alias by the current Python Install Manager.
- macOS: the hook invokes `python3` through the system shell.
- Linux is not a supported target for this integration.

## Requirements

- Python **3.10 or later** available as `python3` on PATH.
- Python's `pip` module. If it is missing, Aegis tries the standard-library `ensurepip` module.
- Network access to PyPI (or the configured Python package index) for the first package installation.
- Claude Code **v2.1.287 or later** for the native JavaScript hooks module.

## First launch

1. Install or update Aegis as usual and enable the plugin.
2. Start Claude Code.
3. The Aegis SessionStart hook checks the existing Python runtime. If CRG 2.4.0 is not already available, it installs the package and its Python dependencies into the plugin's persistent data directory using `python3 -m pip --target`.
4. MCP servers start before SessionStart hooks. After the first-time installation, close Claude Code and the current terminal, open a new CMD/PowerShell window on Windows or a new Terminal window on macOS, then start Claude Code again.
5. Run `/mcp` and confirm `code-review-graph` is connected.

The MCP entry runs `python3 -m code_review_graph serve`. Its `PYTHONPATH` points to the plugin data directory, so dependencies are isolated from the user's global Python packages and survive plugin updates.

## Runtime behavior

- CRG package version is pinned to 2.4.0.
- Python itself is not installed or upgraded by Aegis.
- Aegis does not install uv/uvx or modify the user's global Python environment.
- Package installation is idempotent: if the expected CRG version is already available in the plugin data directory, no installation is performed.
- If installation fails, the session continues and reports the error; the MCP can connect after the issue is corrected and Claude Code is restarted.

## Scope

- No standalone `scripts/` directory.
- No external package manager or external Node.js runtime.
- No Linux branch.
- No automatic graph build, graph update, or watch process.
