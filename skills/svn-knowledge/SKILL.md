---
name: svn-knowledge
description: "Apply when a task touches table structure, DDL, entities, SQL, data migration, design docs or business rules that live in the svn working copy."
disable-model-invocation: true
---

# svn 私有知识加载

svn 里的表结构设计、设计文档、业务规则是本项目的领域知识。本技能规定怎么读、怎么引用、冲突怎么办。读哪里由 `references/svn-index.md` 决定。

**principle-ground-before-act** 管任务、需求、版本的核对，本技能管 svn 文档的落地。点名文件不算落地，要读到内容。

## 读取步骤

1. 打开 `references/svn-index.md`，按「何时加载」匹配当前任务，只取命中的路径。索引没有命中就写明「索引中无对应领域」，不猜路径。
2. 对目标子目录执行 `svn update <子路径>`。失败时改读本地副本，并在回复里写明未能更新。
3. 执行 `svn info <子路径>` 取 Last Changed Rev。
4. 小文件直接读。大文件先 grep 表名或关键词，只读命中片段。需要通读大量文档时交给子代理摘要，摘要必须带 `路径@r版本`，见 **principle-guard-the-context-window**。
5. 读之前写下要确认什么，读完逐条核对。

## 引用与标签

用到 svn 内容的结论，都写 `路径@r版本`，例如 `数据库设计/订单模块.md@r1234`。标签沿用本仓库约定：

- `[已核实]`：读到了 svn 原文，写出路径和版本。
- `[推断]`：只来自代码（实体类、DDL、配置），写出依据，并注明文档未见描述。
- `[未知]`：既无文档也无代码依据，写出受影响的步骤。不得当结论使用。

没有读到文档，就不能写「根据设计文档」。

## 冲突与缺失

- 路径不存在或目录为空：写「svn 中未找到相关文档」，按 `[推断]` 或 `[未知]` 处理。
- 文档与代码不一致，或多份文档互相矛盾：列出各自出处与版本，按 **principle-authority-order** 裁决并记录原因。裁决不了且阻止下一步时，才按 **principle-block-only-when-blocked** 暂停。
- 内容与 Dev Hub 权威需求矛盾、为空或是占位符：按 **principle-exclude-invalid** 排除。svn 文档是领域知识，需求范围以权威需求为准。
- 文档明显滞后于相关代码变更：提示「文档可能滞后」，写出判断依据。

## 边界

- svn 只读。允许 `svn update`、`svn info`、`svn log`、`svn list`、`svn cat`、`svn status`。禁止 `svn commit`、`add`、`delete`、`revert`、`move`，也不直接改工作副本里的文件。
- 需要更新文档时，输出修改建议，由用户自行提交。
- 子代理可以读取，不得执行写操作。Dev Hub 写入仍只由主导会话执行。