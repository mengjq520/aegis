---
name: example-skill
type: skill
description: 一句话说明做什么 + 触发场景（不少于 20 字）。触发：关键词 A、关键词 B。
version: 1.0.0
status: draft # draft | stable | deprecated
responsibility: 解决一类边界清晰且可重复出现的问题
targets: [claude]
tier: optional # 须与 install-manifest.json 分档一致；名单为准
risk: low # low | medium | high
triggers:
  - 触发短语一
  - 触发短语二
dependencies:
  mcp: [] # 如 [dev-hub]
  scripts: [] # 相对本 skill 目录的可执行入口
inputs:
  - name: task_id
    required: true
    description: 任务单编号
outputs:
  - name: result
    format: markdown # markdown | json | both
    description: 给用户看的结果摘要
boundaries:
  - 明确写出「做什么」与「不做什么」
  - 不得绕过 Workflow 人工确认闸门
failure_codes:
  - code: MISSING_INPUT
    meaning: 必填输入缺失，应停止并询问用户
  - code: MCP_UNAVAILABLE
    meaning: 依赖 MCP 不可用，应停止并说明原因
gates:
  - none # 可选：user-confirm | plan-confirm | commit-confirm
tags: [example]
updated: YYYY-MM-DD
---

# example-skill

> 唯一职责：解决一类边界清晰且可重复出现的问题。查询、分析、生成、验证和交付等必要步骤可以共存；跨问题类组合由 Workflow 负责。

## 何时触发

列出场景与关键词。

## 输入

| 名称    | 必填 | 说明       |
| ------- | ---- | ---------- |
| task_id | 是   | 任务单编号 |

## 输出

- 人类可读：Markdown 结构说明
- 机器可读（若 `outputs.format` 含 json）：字段列表

## 执行步骤

1. 校验输入
2. 执行能力
3. 按 gates 要求确认
4. 返回结果或 failure_codes

## 边界

- 允许：…
- 禁止：…
