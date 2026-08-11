---
name: dev-morning-task-fetch
type: skill
description: 通过 dev-hub MCP 获取当前用户的任务与需求，整理成结构化待办计划。触发：我的任务、我的待办、拉任务、今天要做什么、列一下我的工作等。
version: 1.1.0
status: stable
targets: [claude]
tier: core
risk: low
triggers:
  - 我的任务
  - 我的待办
  - 我的待办计划
  - 拉任务
  - 看看有什么任务
  - dev 上有什么任务
  - 整理任务
  - 有哪些需求
  - 我负责的需求
  - 今天要做什么
  - 列一下我的工作
  - 开发我的今日待办
  - 按 do-today 流程
  - do-today
dependencies:
  mcp:
    - dev-hub
inputs:
  - name: modifier
    required: false
    description: 域账号；默认由 get_user_by_credential 解析
  - name: devProducts
    required: false
    description: 产品线列表；优先读业务仓根目录 CLAUDE.local.md
outputs:
  - name: todo_plan
    format: markdown
    description: 结构化待办与需求列表
boundaries:
  - 只拉取与整理待办，不修改业务代码
  - 不自动进入开发；需用户确认后再转 do-task
  - MCP 鉴权失败时停止并说明原因
failure_codes:
  - code: MCP_UNAVAILABLE
    meaning: dev-hub MCP 不可用或鉴权失败
  - code: USER_UNRESOLVED
    meaning: 无法解析当前用户 credential
  - code: PRODUCT_UNCONFIGURED
    meaning: 产品线未配置且用户未提供
gates:
  - none
tags: [productivity, dev-hub]
updated: 2026-08-01
---

# dev-task-fetch

## 执行步骤

### 0. 获取当前用户（首先执行）

调用 `get_user_by_credential`，传入环境变量 `HUNDSUN_DEVOPS_ACCESS_KEY` 的值作为 `credential`，从返回结果中提取 `user_id`（即域账号，如 `mengjq`），后续步骤用该值填充 `modifier` / `storyHandlers`。

### 0.5 解析产品线（零配置，首次自动询问）

读取业务仓根目录 `${CLAUDE_PROJECT_DIR}/CLAUDE.local.md`，查找 `devProducts` 配置行：

- **已配置** → 直接提取产品编号列表（如 `CP-S000001-1.0`、`CP-S000002-2.0`）
- **未配置** → 询问用户：「你在 dev-hub 上负责哪些产品线？请提供产品编号（如 CP-S000001-1.0），多个用逗号分隔。」拿到回答后，追加写入业务仓根目录 `CLAUDE.local.md` 的「dev-hub 产品线」节，格式：`- devProducts：CP-S000001-1.0、CP-S000002-2.0`，然后继续；不得写入 `.claude/CLAUDE.local.md`。

之后每次触发本 skill 自动复用，无需再问。

### 1. 并行调用（每个产品线 × 两个接口）

**get_task_list**

```json
{
  "question": "我的待办",
  "tproductId": "<产品线>",
  "modifier": "<步骤0获取的user_id>",
  "modifyStatus": "0,1,4,8",
  "pageNum": 1,
  "pageSize": 50
}
```

**get_story_list**

```json
{
  "question": "我的待办",
  "tproductId": "<产品线>",
  "storyHandlers": "<步骤0获取的user_id>",
  "pageNum": "1",
  "pageSize": "50"
}
```

### 2. 筛选

- 任务：保留 `modifyStatusName` ∈ `待启动、进行中、开发中、待集成、已暂停`
- 需求：保留 `statusName` ∈ `新增、处理中、待回复`

### 3. 排序

截止日期升序；同日期按状态：进行中 > 开发中 > 待集成 > 待启动；无截止日期排最后

### 4. 输出

```markdown
# 我的待办计划

**整理时间**：YYYY-MM-DD HH:mm

## 📋 任务（N 项）

| 任务编号 | 标题摘要 | 状态 | 截止日期 | 所属项目 | 关联需求 |
| -------- | -------- | ---- | -------- | -------- | -------- |

## 📝 需求（N 项）

| 需求编号 | 标题摘要 | 状态 | 回复截止 | 客户 |
| -------- | -------- | ---- | -------- | ---- |

## ⚡ 优先处理 Top 5

1. `编号` — 标题摘要，截止 MM-DD

## 编号汇总

任务编号：...
需求编号：...
```

---

## 附：modifyStatus 常用值

| 场景             | 值        |
| ---------------- | --------- |
| 研发在办（默认） | `0,1,4,8` |
| 仅待集成         | `8`       |

完整状态码：0 待启动 / 1 进行中 / 2 已完成 / 4 开发中 / 5 开发待集成 / 7 待提测 / 8 待集成 / 10 待测试 / 11 测试中 / 17 待审核 / 22 待评审

---

## 联动

- 「分解任务」→ 逐个调用 `get_task_info`
- 「展开需求」→ 调用 `get_story_info`
