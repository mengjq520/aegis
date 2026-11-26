---
name: graphify
type: rule
description: 知识图谱、graphify、建图、发布图谱、graph.json 的约束
version: 0.8.0
alwaysApply: false
paths: graphify/**, .claude/graphify/**, skills/graphify*/**, hooks/session.sh, hooks/pre-tool.sh, rules/common/graphify.md
---

# graphify

下列条款均为必须。未写出的习惯不作为闸门。

## 默认路径（零配置）

Hook 通过 `aegis_load_graphify_env` 自动解析，**无需** `graphify.env` 文件：

| 变量             | 缺省值                                                                                  | 覆盖方式                                  |
| ---------------- | --------------------------------------------------------------------------------------- | ----------------------------------------- |
| `GRAPHIFY_OUT`   | 有 `.claude/graphify/` 制品 → `.claude/graphify`；否则平台仓根 `graphify/` → `graphify` | `export GRAPHIFY_OUT=…`（会话前）         |
| `GRAPHIFY_BIN`   | PATH / `~/.local/bin` / Win 常见路径                                                    | `export GRAPHIFY_BIN=…`                   |
| `GRAPHIFY_REPOS` | 无（仅架构师发布时用）                                                                  | 发布脚本传参或本机 export，禁止写入框架仓 |

## 约束

- Hook 不把图谱写入上下文：不在 Read、Grep、改文件或每条用户消息上执行 `query`、`explain` 或 `update`。查结构时先命中本规则，再由用户显式运行 `graphify query`、`explain` 或 `path`。
- 仅当用户要求建图时，才允许运行 `graphify` 全量构建或 `graphify update`。SessionStart 只解压已有 `graph.json.gz`，不安装 `graphifyy`。
- 仅当用户要求发布时，才允许在 aegis-platform 源仓运行本机发布脚本。禁止在业务仓执行发布。
- 发布 Skill 不得出现在框架仓 `skills/` 或业务仓 `.claude/skills/`。
- 禁止在 `rules/`、Skill 缺省参数中写入仓库路径或产品线名称。
- Git 允许提交的图谱制品仅限 `graphify/graph.json.gz`、`graphify/team-manifest.json`（业务仓路径为 `.claude/graphify/`）。禁止提交 `GRAPH_REPORT.md`、`graph.json`、`graphify/cache/`、`graphify/.graphify_*`。查询走 `graph.json`，不要把报告当知识源。
- 只维护一份活图 `graph.json`。代码变更用 `graphify update` 原地增量，禁止再写 `graphify/YYYY-MM-DD/` 快照目录。
- 图谱与源码不一致时，必须以源码为准。禁止按与源码不符的图谱结论改代码。
