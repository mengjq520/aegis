---
name: graph-query
description: >-
  Query the project's code knowledge graph for architecture, callers, callees,
  dependencies, data flow, tests, and change impact. Use for code navigation,
  understanding who calls a symbol, tracing behavior, or exploring impact.
  适用于代码架构理解、调用链追踪、谁调用了、影响范围、变更影响和图谱查询。
dependencies:
  mcp:
    - code-review-graph
---

# Graph Query

Use the `code-review-graph` MCP when graph evidence can help answer the current task.

Start from the question, not from a fixed workflow. Search for the most relevant symbol, file, module, or concept. Follow only the relationships that help resolve the question. Expand the query when the evidence reveals a useful next question; stop when additional graph traversal is unlikely to change the conclusion.

Useful tool families exposed by the graph MCP include:
- `semantic_search_nodes_tool` to locate relevant symbols and concepts.
- `query_graph_tool` to inspect callers, callees, imports, children, or test relationships.
- `get_flow` to trace an execution path.
- `get_affected_flows_tool` and `get_impact_radius_tool` to understand change impact.
- `detect_changes_tool` to relate graph findings to recent changes.
- Architecture and community tools when the task needs a broader structural view.

Use the smallest useful query first. Request minimal detail where supported and increase depth only when the initial evidence is insufficient. Do not run every tool family for every task.

Graph evidence is navigational evidence, not ground truth. Verify consequential findings against current source code, tests, configuration, or runtime behavior. Distinguish extracted relationships from inferred relationships when the graph exposes that distinction. If the graph is missing, stale, unavailable, or unhelpful, continue with source search and other available evidence; state the limitation rather than inventing a relationship.

This skill does not build or refresh the graph; use `graphify` for that. It does not modify application code. Security-focused differential reviews belong to the security review skill, not this query skill.

Return the relevant symbols, paths, relationships, and evidence concisely.