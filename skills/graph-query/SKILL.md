---
name: graph-query
description: >-
  Explore the project's knowledge graph when code structure, symbols,
  dependencies, callers, data flow, architecture, or change impact may help
  answer the task. Use when graph evidence can shorten or deepen investigation.
---

# Graph Query

Use the code-review-graph MCP to explore relationships in the project graph.

Start from the question you need to answer. Search for the most useful node or concept, then follow relationships that help explain the answer. Choose the depth and direction of exploration from what you discover; do not run every graph operation by default.

Useful questions include:
- Where is this behavior implemented?
- What calls this symbol, and what does it call?
- Which modules, flows, tables, or tests are related?
- What could be affected by this change?
- What does the graph reveal that is not obvious from the current file?

Use the available graph tools that fit the question. Begin with a focused query and expand when a result raises a useful next question. If the graph is incomplete, stale, unavailable, or unhelpful, continue with source search, file reading, tests, Git history, or other evidence. Do not let graph availability determine whether useful work can continue.

Treat graph results as navigational evidence, not unquestionable truth. Distinguish extracted relationships from inferred ones when the source exposes that distinction. Verify consequential findings against current source code or runtime behavior, and mention likely staleness or contradictions.

Return concise findings with the relevant symbols, paths, relationships, and evidence. Do not modify application code as part of a graph query. Graph construction and refresh belong to the `graphify` skill.
