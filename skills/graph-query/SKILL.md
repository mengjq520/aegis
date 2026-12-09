---
name: graph-query
description: >-
  Query the project's existing Graphify knowledge graph for architecture,
  callers, callees, dependencies, data flow, related concepts, and change
  impact. Use when graph context can help understand or investigate the codebase.
  适用于代码架构理解、调用链追踪、模块依赖、数据流和影响范围分析。
---

# Graph Query

Use the existing Graphify graph when it can help answer the current task. Graphify is a local CLI and graph artifact, not an MCP dependency.

Start from the question, not from a fixed workflow. If the project has a usable graph at `graphify-out/graph.json`, query it with the Graphify CLI:

```bash
graphify query "<question>"
```

Use a focused natural-language question. When a specific relationship or path needs tracing, use the CLI's supported query/path/explain capabilities described by the installed `graphify --help` and the `graphify` Skill. Do not assume MCP tools or invoke tools that are not configured in the environment.

Choose the exploration depth from what the result reveals. Follow useful relationships, ask a more specific follow-up query when it helps, and stop when further traversal is unlikely to change the understanding. Do not run every query mode for every task.

If the graph does not exist, is stale, or the CLI is unavailable, decide whether building/updating it is useful. Use `graphify` for graph construction or refresh when appropriate; otherwise continue with source search, file reading, tests, Git history, or other available evidence. Graph unavailability must not block useful work.

Treat graph results as navigational evidence, not ground truth. Verify consequential findings against current source code, tests, configuration, or runtime behavior. Distinguish extracted relationships from inferred relationships when the graph exposes that distinction. Mention likely staleness or contradictions rather than inventing relationships.

This Skill only queries and explores an existing graph. It does not build or refresh the graph unless that is separately requested or clearly needed and delegated to `graphify`; it does not modify application code.

Return relevant symbols, paths, relationships, and evidence concisely.