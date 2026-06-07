---
name: dev-morning-task-fetch
type: skill
description: 通过 dev-hub MCP 获取当前用户的任务与需求，整理成结构化待办计划。触发：我的任务、我的待办、拉任务、今天要做什么、列一下我的工作等。
version: 1.0.0
status: stable
targets: [claude]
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
tags: [productivity, dev-hub]
updated: 2026-05-31
---
# dev-task-fetch

## 默认参数

| 参数 | 值 |
|------|----|
| 域账号 `modifier` / `storyHandlers` | `mengjq` |
| 产品线 `tproductId` | `CP-S001373-6.5`、`CP-S001186-6.0` |

- 两条产品线**默认都拉**，结果按 `taskNums` / `reqNum` 合并去重
- 用户对话中指定时以对话为准

---

## 执行步骤

### 1. 并行调用（两条产品线 × 两个接口，共 4 次）

**get_task_list**
```json
{
  "question": "我的待办",
  "tproductId": "<产品线>",
  "modifier": "mengjq",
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
  "storyHandlers": "mengjq",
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
|----------|----------|------|----------|----------|----------|

## 📝 需求（N 项）
| 需求编号 | 标题摘要 | 状态 | 回复截止 | 客户 |
|----------|----------|------|----------|------|

## ⚡ 优先处理 Top 5
1. `编号` — 标题摘要，截止 MM-DD

## 编号汇总
任务编号：...
需求编号：...
```

---

## 附：modifyStatus 常用值

| 场景 | 值 |
|------|----|
| 研发在办（默认） | `0,1,4,8` |
| 仅待集成 | `8` |

完整状态码：0 待启动 / 1 进行中 / 2 已完成 / 4 开发中 / 5 开发待集成 / 7 待提测 / 8 待集成 / 10 待测试 / 11 测试中 / 17 待审核 / 22 待评审

---

## 联动

- 「分解任务」→ 逐个调用 `get_task_info`
- 「展开需求」→ 调用 `get_story_info`
