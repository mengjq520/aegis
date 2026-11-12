# 工作项操作模式

本模式处理需求受理、分解建单、任务启动及设计/开发分流。进入后先查状态，再加载当前阶段文件。

## 最小加载

| 当前操作               | 下一步只读                                      | 暂不加载                     |
| ---------------------- | ----------------------------------------------- | ---------------------------- |
| 需求受理或分解         | `story-status.md`，再按其状态表加载一份对应材料 | 任务、计划、回填材料         |
| 任务查状态或启动       | `task-query.md` → `task-status.md` → `gates.md` | 六类分解、设计方案、回填材料 |
| 任务已启动/续做需定模式 | 再读 `task-modes.md`                            | 与所选模式无关的材料         |

## 执行原则

1. 编号确定需求或任务分支。
2. 平台状态确定当前允许的操作。
3. 分解建单先按默认规则自动填满所有字段（拆分粒度、设计类型、工时、应用线、负责人、优先级、提效方式、Version/项目），输出完整任务清单后直接批量建单；禁止对可推导字段逐项发起选项询问，禁止建单前等待确认。
4. 只加载状态表指定的 reference。
5. create_task 与回填均无需确认：输出完整清单后直接批量建单并逐单回查，回查通过后按 `ai-flow-bind.md` 绑定 AI 工作流；回填整理字段后直接 `update_task_info` 并回查；任务待启动（modifyStatus=0）且用户已表达工作意图时，start_task 自动执行，失败展示原文并停止。

禁止根据标题、描述关键词或单次详情查询推断平台状态。

## 需求分支

```
get_story_list → 回报编号、产品线和 status
→ story-status.md → 当前状态对应 reference
```

- 受理：读取 `story-handling-opinion.md`，根据背景和描述形成处理意见；不得 create_task。
- 待分解（`status=35` / 待排期）：读取 `project-version-discovery.md`、匹配的一份六类分解材料，以及 `design-type.md`。按需求规模和修改点选定架构设计、概要设计或详细设计，按 `task-creation.md` 建单，`task_type` 使用识别结果。回查通过后按 `ai-flow-bind.md` 绑定 AI 工作流。不读 `design-proposal.md`。
- 安排模式：读取 `project-version-discovery.md` 和匹配的一份六类分解材料；确认后按 `task-creation.md` 建单。不读 `design-type.md`。
- `story_version_list` 为空时停止并提示需手工排期。
- 需求描述中的技术名词不改变本 Skill 路由。

六类分解材料：

- `functional-development.md`
- `deployment-implementation.md`
- `data-migration.md`
- `compliance-retrofit.md`
- `platform-integration.md`
- `fault-troubleshooting.md`

## 任务分支

```
task-query.md → 回报 modifyStatus → task-status.md
→ 待启动且已表达工作意图：直接 G1 start_task（不设 G0 确认）
→ task-modes.md 判定模式 A/B → G2
```

- 模式 A：G3 后读取 `design-proposal.md` 和 `template/design-proposal.md` 形成方案；需要调研时交 `design-task.yml`；交付回填显式调用 `mode=backfill`。
- 模式 B：G2 后交 `do-task.yml` 完成编码、验证和审查；交付回填显式调用 `mode=backfill`。
- 未回报 `modifyStatus` 不得进入 G2，确认文案以 `gates.md` 为准。

## 常见错误

| 错误做法                      | 正确做法                           |
| ----------------------------- | ---------------------------------- |
| 只调 get_task_info 就当待启动 | 按 `task-query.md` 补查列表状态    |
| 标题含“开发”就当开发中        | 状态只认列表 `modifyStatus`        |
| 固定第一个产品线              | 按查询材料遍历产品线直至命中       |
| 设计直接生成 Excel 或代码 | 模式 A 只形成设计方案              |
| 待处理需求直接建单            | 先形成处理意见，不调用 create_task |
| 只有任务编号就直接 start_task | 仅编号走 detail；有工作意图才自动启动 |
