---
name: graphify
description: 按明确请求构建、更新或导出 Graphify 图谱，支持 /graphify、增量更新和监听。只读查询交给 graph-query。
---

# Graphify

先按请求选择操作。只生成图谱产物，不改业务源码逻辑。参考文件中的命令从工作目录执行，路径参数替换为本次实际值。

| 请求 | 处理后结束 |
| --- | --- |
| 单独传入 `--help` 或 `-h` | 原样输出 [用法](references/usage.md)，不执行命令 |
| 已有图谱问答、query、path、explain | 直接交给 [图谱检索](../graph-query/SKILL.md)。缺图时回到源码，不安装、不建图 |
| `--update` 或 `--cluster-only` | [核对解释器](references/interpreter.md) 后按 [增量与聚类](references/update.md) 执行 |
| add 或 `--watch` | add 先 [核对解释器](references/interpreter.md)，按 [添加与监听](references/add-watch.md) 执行 |
| 明确要求集成提交钩子或 CLAUDE.md | 读取 [集成说明](references/hooks.md) |

## 完整建图

仅明确要求建图时依次执行。默认目录为 `.`，保留原始参数，包括 `--mode deep`、`--directed` 和导出选项。

1. GitHub URL 或多路径先按 [来源与合并](references/github-and-merge.md) 解析扫描根。单个本地目录跳过。
2. 按 [建图步骤](references/build.md) 检测文件、提取关系、建图并导出。仅处理文档、论文、图片或转写稿时读取语义提取说明。
3. 核对实际产物和健康告警，报告原始内聚度与 token 成本。关系缺乏依据时标 AMBIGUOUS。
