---
name: graphify
type: rule
description: Graphify 通用知识图谱的运行目录、构建边界与制品管理约束
version: 0.9.0
alwaysApply: false
paths: graphify-out/**, graphify/**, .claude/graphify/**, skills/graphify*/**, hooks/register.js, hooks/hooks.json, skills/graph-query/**, rules/common/graphify.md
---

# Graphify

下列条款用于保持 Graphify 通用知识图谱能力的一致性，不构成自动执行门禁。

## 目录边界

Graphify 是统一图谱引擎，运行制品与团队共享制品应分开：

| 目录 | 用途 | Git 策略 |
|---|---|---|
| `graphify-out/` | Graphify Skill 在当前扫描项目中使用的运行目录，包含 `graph.json`、`GRAPH_REPORT.md`、中间文件和本地缓存 | 本地运行产物，整体忽略，不提交 |
| `graphify/` | 框架仓库中的团队共享图谱发布制品目录 | 仅允许提交 `graph.json.gz`、`team-manifest.json` |
| `.claude/graphify/` | 业务仓库中的团队共享图谱发布制品目录 | 仅允许提交 `graph.json.gz`、`team-manifest.json` |

Graphify Skill 的运行目录以 `skills/graphify/SKILL.md` 及其引用文档为准，缺省为扫描项目下的 `graphify-out/`。不要通过 SessionStart Hook 将它重定向到 `.claude/graphify/`。

## 执行边界

- Graphify 的安装、建图、增量更新和导出由 `skills/graphify` 按需执行；现有图谱只读检索由 `skills/graph-query` 承担。
- 只有用户明确要求建图或更新时，才执行全量构建或 `graphify update`；不得因为 Claude Code 启动、MCP 连接或普通代码问答而自动建图。
- Watch、Git post-commit Hook、CLAUDE.md 集成等额外能力，只有用户明确要求时才启用。
- Claude Code 生命周期 Hook 不负责安装 Graphify、解压图谱、自动查询 Graphify 或维护 Graphify 图谱。生命周期 Hook 只处理 Aegis 会话路由提示。

## 制品与证据约束

- 团队共享图谱只维护一份当前有效的 `graph.json.gz` 和对应 `team-manifest.json`，不创建按日期堆积的快照目录。
- 禁止提交运行目录中的 `graphify-out/GRAPH_REPORT.md`、未压缩的 `graph.json`、缓存和 `.graphify_*` 中间文件。
- 查询应读取图谱数据，不得把 `GRAPH_REPORT.md` 当作权威知识源。
- 图谱只提供导航线索和结构化索引，不自动构成业务事实或可信证据。图谱与当前源码、配置、测试或运行事实不一致时，以当前可验证来源为准，并说明差异。
- 禁止在框架仓库的规则或 Skill 默认参数中写入具体业务仓库路径、客户名称或产品线名称。
