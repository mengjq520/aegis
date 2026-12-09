---
name: graph-query
description: >-
  Explore the current repository's code knowledge graph with code-review-graph
  when architecture, symbol relationships, callers, callees, tests, data flow,
  debugging, review, or change impact can benefit from structural evidence.
  Use on demand; do not query or build a graph for every task.
---

# Graph Query

Use `code-review-graph` as a local structural index that helps decide what source code to inspect. It complements source reading; it does not replace it or establish business truth.

## Decide whether to use it

Use graph exploration when it can materially narrow or deepen the current task, for example:
- locating a symbol by meaning rather than exact name;
- tracing callers, callees, imports, inheritance, event handlers, or execution paths;
- understanding module boundaries and architecture;
- assessing the likely impact of a change or finding related tests;
- investigating a bug whose behavior crosses files or modules.

Skip it when the task is trivial, confined to an obvious single location, or graph context is unlikely to improve the answer. The agent chooses the tool and exploration depth from the task; there is no mandatory query sequence.

## MCP first

When the `code-review-graph` MCP server is present in the current tool inventory, prefer its structured tools. Discover the tools and read their current input schemas; never assume a tool is available merely because it is named here.

Useful tool families include:
- `get_minimal_context_tool` or `list_graph_stats_tool` for a compact, read-only health/context check when graph readiness is relevant;
- `semantic_search_nodes_tool` to find symbols and code entities;
- `query_graph_tool` to inspect callers, callees, imports, tests, inheritance, and paths;
- `traverse_graph_tool` to follow relationships when a focused query reveals a useful next question;
- `get_impact_radius_tool`, `get_affected_flows_tool`, and `detect_changes_tool` for change impact and review context;
- `get_architecture_overview_tool`, flow, and community tools when broader structure matters.

Resolve the repository root (for example, with `git rev-parse --show-toplevel`) and pass it as `repo_root` when the tool accepts that argument. A health check is useful on the first relevant graph task or when freshness is uncertain; do not poll graph status on every turn. Select only the tools that answer the question.

## Graph readiness and maintenance

A running MCP server does not mean a graph exists or is current. Treat a graph as unavailable when its database is missing or empty, and as potentially stale when its indexed commit does not match the current repository state.

Graph creation and maintenance are writes. Do not call `build_or_update_graph_tool`, `run_postprocess_tool`, `embed_graph_tool`, or start watch mode merely because the MCP is connected, the graph is missing, or a task would benefit from graph data. Build or update only when the user explicitly asks for graph creation/refresh or has clearly authorized that maintenance for the current task. The request to install or connect this MCP alone is not authorization to build the repository graph.

If the graph is missing, empty, stale, or unavailable and maintenance has not been authorized, report that limitation once and continue with source search, file reading, tests, Git history, or other available evidence. Do not let graph availability block useful work.

## Evidence discipline

- Graph edges are navigation leads, not verified behavior or business rules.
- Distinguish extracted, inferred, ambiguous, and unresolved relationships when the result exposes them.
- Check important relationships against current source code, configuration, tests, logs, or runtime behavior.
- If graph and source disagree, trust the current source/runtime and report the discrepancy.
- Keep results focused: cite repository-relative paths, symbols, relationship type, and relevant call-site locations where available.
- Never claim CRG was used if its MCP tools and CLI fallback both failed.

## CLI fallback

If MCP is unavailable, use the same pinned CRG package and Python version as the root `.mcp.json`. Run the following commands from the active repository root in PowerShell, Command Prompt, Bash, or Zsh; no shell-specific variable assignment is needed.

```text
uvx --python 3.12 code-review-graph@2.4.0 status
uvx --python 3.12 code-review-graph@2.4.0 search "payment settlement"
uvx --python 3.12 code-review-graph@2.4.0 query callers_of "TargetSymbol"
uvx --python 3.12 code-review-graph@2.4.0 impact
uvx --python 3.12 code-review-graph@2.4.0 architecture --detail-level minimal
```

Choose only the read-only command that fits the task. If running outside the repository root, pass `--repo` with the verified absolute root as a separate argument. If `uvx` is unavailable, continue with source inspection; do not silently install system tools or change PATH.

Claude Code starts the stdio server through `uvx` on Windows, macOS, and Linux. The initial run obtains the pinned CRG package and a compatible Python 3.12 runtime if needed; subsequent runs can reuse the cache. The shared prerequisite is a working `uvx` executable on Claude Code's PATH. See [uv installation](https://docs.astral.sh/uv/getting-started/installation/) for platform-specific setup. If a connection fails, check `uvx --version` and `uvx --python 3.12 code-review-graph@2.4.0 --version` before changing MCP configuration. First-run downloads require an accessible, approved package source.

Do not use `serve` as a one-shot query. Do not use mutating CLI commands such as `build`, `update`, `postprocess`, `embed`, `watch`, or refactor-apply operations without explicit user authorization.

## Boundaries

This Skill queries and reasons over the code graph. It does not install MCP servers, modify MCP configuration, build or refresh the graph without authorization, or modify application code. Graph construction and maintenance are available through CRG when explicitly requested; Graphify remains the separate general code/document graph capability.

Return concise findings with their source paths and evidence, and state whether the evidence came from CRG MCP or CLI fallback.
