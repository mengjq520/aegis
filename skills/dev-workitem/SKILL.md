---
name: dev-workitem
type: skill
description: >
  效能平台工作项统一入口。触发：我的待办、今天做什么、查询或澄清需求/任务详情、生成工作计划、
  效能需求编号、任务编号 T…、受理、拆任务、启动任务、需求设计、开发、回填任务单、更新任务信息。
  仅给编号时也触发，先查询事实，不推定用户要求写入或启动。
version: 3.0.0
status: stable
responsibility: 查询和处理效能平台的需求与任务工作项
targets: [claude, cursor]
tier: core
risk: medium
triggers:
  - 我的待办
  - 我的任务
  - 今天要做什么
  - do-today
  - dev-hub
  - dev-workitem
  - 查询任务详情
  - 查询需求详情
  - 澄清任务
  - 生成工作计划
  - 需求编号
  - 任务编号
  - 需求分解
  - 拆任务
  - 任务安排
  - 待启动
  - start_task
  - 需求设计
  - 详细设计
  - 回填任务单
  - 更新任务信息
dependencies:
  mcp:
    - dev-hub
  scripts:
    - scripts/fetch_todo.py
inputs:
  - name: mode
    required: false
    description: inbox、detail、plan、workitem 或 backfill；缺省按明确用户意图路由
  - name: story_num
    required: false
    description: 12 位需求编号
  - name: task_id
    required: false
    description: T 开头的任务编号
  - name: task_detail
    required: false
    description: 已取得的规范化工作项事实；detail/plan 提供后不得重复查询
  - name: product_no
    required: false
    description: 产品编号；待办和工作项模式可按对应模块发现
  - name: output_path
    required: false
    description: plan 模式可选输出路径；缺省只返回结果
outputs:
  - name: workitem_result
    format: both
    description: 当前模式对应的待办、详情、计划、工作项操作或回填结果
boundaries:
  - 一个调用只进入一个模式，只加载该模式所需模块，完成后停止
  - 明确用户意图优先于编号形态；只给编号时进入 detail，不启动、不建单、不回填
  - inbox、detail、plan 是只读模式，不得触发 create_task、start_task 或 update_task_info
  - workitem 的 create_task/start_task 与 backfill 的 update_task_info 均须在调用前展示内容并取得用户确认
  - backfill 只接受用户明确回填意图或 Workflow 显式 mode=backfill，不因“代码完成”等模糊上下文自动写入
  - 不修改业务代码；编码、验证、独立审查和跨 Skill 交付由 Workflow 负责
  - MCP 查询失败时停止，不猜测工作项事实；凭证不得输出、转述或落盘
failure_codes:
  - code: MISSING_INPUT
    meaning: 当前模式缺少编号、详情或待办所需配置
  - code: PRODUCT_UNCONFIGURED
    meaning: inbox/workitem 无法确定产品线
  - code: MCP_UNAVAILABLE
    meaning: dev-hub MCP 配置、网络或鉴权失败
  - code: TASK_NOT_FOUND
    meaning: 任务不存在或当前用户无权访问
  - code: STORY_NOT_FOUND
    meaning: 需求不存在或当前用户无权访问
  - code: DETAIL_INCOMPLETE
    meaning: 目标、范围或验收标准不足以形成计划
  - code: USER_REJECTED
    meaning: 用户取消写操作
  - code: CREATE_FAILED
    meaning: create_task 或 start_task 被拒绝
  - code: UPDATE_FAILED
    meaning: update_task_info 被拒绝
gates:
  - user-confirm
tags: [dev-hub, inbox, analysis, planning, task-management, backfill]
updated: 2026-09-12
---

# 效能工作项统一入口

先确定用户意图，再看编号类型和必要的平台状态。禁止用编号形态覆盖明确意图。

## 模式路由

| 用户意图                              | 模式       | 首次只读文件                | 完成条件                                  |
| ------------------------------------- | ---------- | --------------------------- | ----------------------------------------- |
| “我的待办”或 `/do-today`              | `inbox`    | `references/inbox.md`       | 原样展示列表后停止                        |
| 查询编号、解释任务、核对事实          | `detail`   | `references/detail-plan.md` | 返回规范化事实和信息缺口后停止            |
| 拆成计划、范围或 AC                   | `plan`     | `references/detail-plan.md` | 返回可执行计划后停止                      |
| 受理、分解、建单、启动、设计/开发分流 | `workitem` | `references/workitem.md`    | 执行用户授权的当前阶段后停止或交 Workflow |
| 回填、更新任务信息                    | `backfill` | `references/backfill.md`    | 用户确认后回填并报告结果                  |

路由规则：

1. Workflow 显式传入合法 `mode` 时直接使用该模式。
2. 用户明确表达操作意图时按上表路由；同一句存在多个操作时，只执行用户要求的第一个操作，完成后再询问是否继续。
3. 只有 12 位需求编号或 `T…` 任务编号、没有操作动词时，进入 `detail`。
4. 无法唯一判断时只询问意图，不先调用写工具。

## 按需加载

- 选定模式后只读该模式的首次文件；该文件明确要求时才继续读取其下游 reference 或 template。
- 不预读其他模式。尤其 `inbox` 不加载工作项状态、计划和回填材料。
- `detail` 与 `plan` 共享规范化事实；已有 `task_detail` 时不得再次查询。
- `workitem` 先查状态，再由 `references/workitem.md` 选择当前阶段材料。
- `backfill` 在生成自测说明时才读 `template/self-test.txt`。

## 权限边界

- 只读模式无需写操作确认。
- `workitem` 和 `backfill` 的每次平台写入都必须展示目标、非空字段及影响，并取得当次用户确认。
- 包级 Skill 允许自然语言触发；原 `disable-model-invocation` 的限制收敛到 `backfill` 模式：只有明确回填意图或 Workflow 显式调用才能进入，不能从完成状态自行推断。
- 每种模式都可独立调用，不要求从待办开始走完整生命周期。
