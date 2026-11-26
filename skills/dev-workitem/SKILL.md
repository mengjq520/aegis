---
name: dev-workitem
type: skill
description: >
  效能平台工作项入口。触发：我的待办、今天做什么、查询需求或任务、生成工作计划、需求编号、任务编号、
  受理、拆任务、启动、需求设计、架构设计、概要设计、详细设计、回填、更新任务信息。
  只给编号时只查询。已明确设计或开发且任务待启动时自动 start_task，只改平台状态。
  设计正文交给 dev-design，完成和工时交给 task-completion。
version: 3.3.0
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
  - 待分解
  - 拆任务
  - 任务安排
  - 待启动
  - start_task
  - 需求设计
  - 架构设计
  - 概要设计
  - 详细设计
  - 设计类型
  - 回填任务单
  - 更新任务信息
dependencies:
  mcp:
    - dev-hub
  scripts:
    - scripts/fetch_todo.py
    - scripts/bind_ai_flow.py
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
  - 一次只进一个模式，只读该模式的首次文件
  - 只给编号时进入 detail，不启动、不建单、不回填
  - inbox、detail、plan 只读，不调用 create_task、start_task、update_task_info
  - 任务待启动且用户已要求设计或开发时直接 start_task，失败则展示原文并停止
  - 建单和回填不逐项询问；建单回查后执行 scripts/bind_ai_flow.py，绑定失败不撤单
  - backfill 只在用户明确要求或 Workflow 传入 mode=backfill 时进入
  - 不改业务代码；MCP 失败即停止，不猜测事实，不输出凭证
failure_codes: [MISSING_INPUT, PRODUCT_UNCONFIGURED, MCP_UNAVAILABLE, TASK_NOT_FOUND, STORY_NOT_FOUND, DETAIL_INCOMPLETE, USER_REJECTED, CREATE_FAILED, UPDATE_FAILED, BIND_FAILED, FLOW_UNMATCHED]
gates:
  - none
tags: [dev-hub, inbox, analysis, planning, task-management, backfill]
updated: 2026-11-12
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
| 回填、更新任务信息                    | `backfill` | `references/backfill.md`    | 整理字段后直接回填并报告结果              |

路由规则：

1. Workflow 显式传入合法 `mode` 时直接使用该模式。
2. 用户明确表达操作意图时按上表路由；同一句存在多个操作时，只执行用户要求的第一个操作，完成后再询问是否继续。
3. 只有 12 位需求编号或 `T…` 任务编号、没有操作动词时，进入 `detail`。
4. 编号 + 明确工作意图（编写设计方案、开发、处理、续做）时进入 `workitem`；任务待启动则自动 start_task，不设 G0 确认。
5. 无法唯一判断时只询问意图，不先调用写工具。

## 按需加载

- 选定模式后只读该模式的首次文件；该文件明确要求时才继续读取其下游 reference 或 template。
- 不预读其他模式。尤其 `inbox` 不加载工作项状态、计划和回填材料。
- `detail` 与 `plan` 共享规范化事实；已有 `task_detail` 时不得再次查询。
- `workitem` 先查状态，再由 `references/workitem.md` 选择当前阶段材料。
- `backfill` 在生成自测说明时才读 `template/self-test.txt`。

## 权限边界

缺编号、项目或 Version 多候选时才问一次。建单和回填直接执行并回查。回填不能从「代码完成」自行推断。四种模式都可以单独进入。
