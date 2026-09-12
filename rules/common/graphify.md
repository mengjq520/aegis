---
name: graphify
type: rule
description: 知识图谱、graphify、建图、发布图谱、graph.json 的约束
version: 0.7.0
alwaysApply: false
paths: graphify/**, **/graphify.env, skills/graphify*/**, hooks/session.sh, hooks/user-prompt.sh, hooks/pre-tool.sh, hooks/post-tool.sh, rules/common/graphify.md
---

# graphify

下列条款均为必须。未写出的习惯不作为闸门。

- 仅当用户要求建图时，才允许运行 `graphify` 全量构建或 `graphify update`。
- 仅当用户要求发布时，才允许在 aegis-platform 源仓运行本机发布脚本。禁止在业务仓执行发布。
- 发布 Skill 不得出现在框架仓 `skills/` 或业务仓 `.claude/skills/`。
- 禁止在 `rules/`、共享 `graphify.env`、Skill 缺省参数中写入仓库路径或产品线名称。
- Git 允许提交的图谱制品仅限 `graphify/graph.json.gz`、`graphify/team-manifest.json`。禁止提交 `GRAPH_REPORT.md`、`graph.json`、`graphify/cache/`、`graphify/.graphify_*`。查询走 `graph.json`，不要把报告当知识源。
- 只维护一份活图 `graph.json`。代码变更用 `graphify update` 原地增量，禁止再写 `graphify/YYYY-MM-DD/` 快照目录。
- 图谱与源码不一致时，必须以源码为准。禁止按与源码不符的图谱结论改代码。
