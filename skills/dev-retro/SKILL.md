---
name: dev-retro
type: skill
description: 基于近期编码工作证据做复盘：识别模式与缺口，生成行动建议，并可补充公开学习资料或确认后投递。触发：编码复盘、成长分析、growth report、coding patterns、dev-retro。
version: 1.1.0
status: stable
responsibility: 解决从开发工作证据到编码复盘与学习行动方案的问题
targets: [claude]
tier: optional
risk: medium
triggers:
  - dev-retro
  - 编码复盘
  - 成长分析
  - growth report
  - coding patterns
  - 学习建议
dependencies:
  mcp: []
inputs:
  - name: history_source
    required: false
    description: 本地聊天历史或已导出的会话摘要；默认 ~/.claude/history.jsonl
  - name: lookback_hours
    required: false
    description: 回溯小时数，默认 48
  - name: include_resources
    required: false
    description: 是否为改进主题整理公开学习资料，默认 false
  - name: slack_destination
    required: false
    description: 可选 Slack 目标；发送前必须获得用户确认
outputs:
  - name: growth_report
    format: markdown
    description: 工作模式、优势、改进项、证据、行动建议及可选学习资源
  - name: delivery_result
    format: json
    description: 仅请求 Slack 投递时返回目标、消息标识和发送状态
boundaries:
  - 只读开发记录和公开资料，不修改业务代码或项目文件
  - 不把单次失败直接归因为能力缺口；每个结论必须有可追溯证据和置信度
  - 不读取或输出凭证、密钥、Cookie、完整粘贴内容和无关个人信息
  - 学习资料必须可验证来源；Slack 发送前必须展示目标和摘要并获得用户确认
  - 不替代正式 Code Review、绩效评价或安全审查
failure_codes:
  - code: HISTORY_UNAVAILABLE
    meaning: 历史来源不存在或无法读取
  - code: EMPTY_WINDOW
    meaning: 时间窗口内没有足够证据
  - code: EVIDENCE_INSUFFICIENT
    meaning: 无法形成有证据支持的成长结论
  - code: SEARCH_UNAVAILABLE
    meaning: 请求学习资料但当前没有公开检索能力
  - code: SLACK_UNAVAILABLE
    meaning: 请求投递但 Slack 连接或鉴权不可用
  - code: USER_REJECTED
    meaning: 用户未确认 Slack 投递
gates:
  - user-confirm
tags: [meta, analysis, learning]
updated: 2026-08-11
---

# Dev 编码复盘

本 Skill 解决“从近期开发工作证据得到可执行成长方案”这一类问题。历史分析、能力诊断、学习资料
整理和可选报告投递是同一复盘闭环的组成部分，不按操作步骤拆 Skill。

## 执行

1. 按 `lookback_hours` 只读筛选 `history_source`，仅提取任务主题、技术栈、问题类型、迭代次数、
   用户决策和验证结果；不复制完整对话或敏感粘贴内容。
2. 汇总重复出现的工作模式、优势和摩擦点。单次事件只记为观察，不提升为长期能力结论。
3. 形成 1–5 个改进项，每项包含观察、证据来源、影响、可执行行动和置信度。
4. 当 `include_resources=true` 时，围绕已识别的改进主题检索公开资料：优先官方文档、标准、论文和
   维护者资料，每个主题给出 2–5 项可验证链接、选择理由和建议顺序。检索失败时保留本地诊断并
   明确标记资料部分未完成。
5. 生成报告：分析窗口、证据范围、工作摘要、优势、改进项、下一周期行动和可选学习资料。
6. 提供 `slack_destination` 时，先展示目标与内容摘要，获得用户明确确认后发送完整报告；失败时
   不改发其他目标，也不影响已经生成的本地报告。

## 独立调用

默认只生成本地成长报告。用户可以通过参数选择是否补充学习资料或投递 Slack，无需额外 Workflow。
