---
name: dev-inbox
type: skill
description: >
  我的待办唯一入口：从 Dev 平台拉取当前用户在办任务及关联需求，输出固定格式待办计划。
  触发：我的待办、我的任务、今天要做什么、/do-today。禁止经其他 Skill 或 Workflow 再拉一遍列表。
version: 2.1.0
status: stable
responsibility: 生成当前用户在 Dev 平台上的结构化在办待办计划
targets: [claude, cursor]
tier: core
risk: low
triggers:
  - 我的待办
  - 我的任务
  - 今天要做什么
  - 列一下我的工作
  - do-today
  - /do-today
dependencies:
  mcp:
    - dev-hub
  scripts:
    - scripts/fetch_todo.py
inputs:
  - name: modifier
    required: false
    description: 域账号；优先使用显式值或 CLAUDE.local.md 中的 devModifier
  - name: devProducts
    required: false
    description: 产品线；优先使用显式值或业务仓根目录 CLAUDE.local.md
outputs:
  - name: todo_plan
    format: markdown
    description: scripts/fetch_todo.py stdout 输出的固定格式待办计划
boundaries:
  - 唯一入口：自然语言「我的待办」与 `/do-today` 只加载本 Skill
  - 禁止经 `/dev-hub` 或 `decompose-story` 再查一遍待办
  - 只读取 Dev 平台任务与需求；不修改业务代码，不自动进入 do-task
  - 只读本地产品线配置；不写 CLAUDE.local.md 或其他项目文件
  - 关联需求必须使用 req_num 精确查询；禁止无 req_num 且无 story_handlers 的全量查询
  - 凭证只在脚本进程内使用，禁止输出、转述或写入文件
  - Agent 只运行入口脚本并原样展示 stdout，不自行编排 MCP、落盘 JSON 或改写输出
failure_codes:
  - code: PRODUCT_UNCONFIGURED
    meaning: exit 2；询问产品线后用 --products 重试，是否持久化由用户另行处理
  - code: ACCESS_KEY_MISSING
    meaning: exit 3；凭证环境变量缺失
  - code: MCP_UNAVAILABLE
    meaning: exit 4；MCP 配置、网络、鉴权或工具调用失败
  - code: INVALID_RESPONSE
    meaning: exit 5；业务码、响应字段或渲染结果无效
gates:
  - none
tags: [productivity, dev-hub]
updated: 2026-08-13
---

# 我的待办（唯一入口）

Slash：`/do-today`。自然语言：「我的待办」。都只执行下面这一步。

运行 `scripts/fetch_todo.py`（本 Skill 目录的绝对路径；Python 3.10+）。可选 `--modifier`、`--products`。

- exit `0`：原样展示 stdout，停止。不自动 start_task / do-task。
- exit `2`：问一次产品线，带 `--products` 重试。
- exit `3/4/5`：展示 stderr 并停止。

脚本内部完成配置、凭证、分页、校验、关联需求与渲染。不要读内部模块，不要自行调 MCP。选中某条后再把编号交给 `decompose-story`。
