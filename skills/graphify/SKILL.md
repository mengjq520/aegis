---
name: graphify
type: skill
description: >
  用 graphify CLI 把代码/文档建成可查询知识图谱（含增量更新、导出、watch）。
  触发：/graphify、建图谱、更新图谱、知识图谱。代码架构问答与影响分析走 graph-navigate。多仓发布是架构师本机动作，不在本框架。
version: 1.0.0
status: stable
responsibility: 将代码与文档构建为可查询知识图谱并支持增量更新与导出
targets: [claude]
tier: extension
risk: low
triggers:
  - graphify
  - 知识图谱
  - 代码图谱
inputs:
  - name: path
    required: false
    description: 要建图的路径；缺省为当前目录
outputs:
  - name: graph_report
    format: both
    description: graph.json 路径；查询用 graphify query，不要把 GRAPH_REPORT.md 当知识源
boundaries:
  - 不修改业务源码逻辑，只生成图谱产物
  - 代码「谁调用了 / 影响范围 / 看懂架构」走 graph-navigate，不要用本 CLI 冒充导航
  - 多仓团队统一图谱发布不在本框架；由架构师本机 skill 写入平台仓制品
  - 只更新同一份 graph.json；禁止按日另存 graphify/YYYY-MM-DD/
  - 不提交 GRAPH_REPORT.md；问答查 graph.json，不要读报告当事实
failure_codes:
  - code: BUILD_FAILED
    meaning: 图谱构建失败
gates:
  - none
tags: [graphify, knowledge-graph]
updated: 2026-08-13
---

# /graphify

把目录建成可查询图谱。调用链和影响分析走 graph-navigate。不要把 GRAPH_REPORT.md 当知识源。

先判断要做哪一件，只读那一篇参考。没有全量建图时，不要读 `references/pipeline.md`。

1. 已有 `graphify-out/graph.json`，用户在提问或要 path、explain，且没有要求重建：运行 `graphify query "<问题>"`。CLI 不可用，或带了 `--dfs`、`--budget`、`path`、`explain` 时，再读 `references/query.md`。不要重建。
2. `--update` 或 `--cluster-only`：只读 `references/update.md`。
3. `add` 或 `--watch`：只读 `references/add-watch.md`。
4. GitHub 地址或多目录合并：只读 `references/github-and-merge.md`。本地目录确定后，若还要全量建图，再进入第 6 步。
5. 音视频读 `references/transcribe.md`。`--wiki`、`--neo4j`、`--falkordb`、`--svg`、`--graphml`、`--mcp` 读 `references/exports.md`。提交钩子读 `references/hooks.md`。
6. 没有图谱且用户要求建图，或明确要求全量重建：运行 `graphify <路径>`，路径缺省为 `.`。命令失败时，只读 `references/pipeline.md` 里失败的那一步，不要通读。

查询只引用图谱输出里的 `source_location`。没有这条就标未知。
