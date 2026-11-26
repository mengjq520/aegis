---
name: agent-routing
version: 1.0.0
description: >-
  按工作类型、风险和依赖选择专业 Agent，并定义交付与独立验收边界。
  由 Workflow 协调者读取；它不是新的执行入口或业务 Skill。
---

# Agent 路由契约

主 Agent 是唯一协调者，负责识别工作类型、建立任务契约、决定是否需要委派、整合结果和最终验收。专业 Agent 只负责被指派的范围，并回传证据；不得自行扩展任务范围、提交或推送。

## 路由表

| 工作类型 | 主责 Agent | 交付物 | 独立验收 |
| --- | --- | --- | --- |
| 需求理解、范围、优先级、验收条件 | `product-manager` | 需求边界、待澄清项、AC | `architect`（涉及技术约束时）或主 Agent |
| 资料调研、事实核验、方案选项 | `research` | 来源证据、选项、未知项 | 主 Agent |
| 架构、接口、数据模型、技术选型 | `architect` | 设计方案、影响范围、风险与降级 | `architecture-reviewer` |
| 功能开发、明确范围的修复 | `developer` | 指定范围差异、实现说明、自测证据 | `test-engineer`；正式交付再加审查策略 |
| 测试设计、回归、质量评估 | `test-engineer` | 测试方案、用例、执行结果、缺陷 | 主 Agent；高风险时加 `security-reviewer` |
| 代码质量与维护性审查 | `code-reviewer` | P0/P1/P2 发现与 AC 覆盖 | 主 Agent |
| 安全专项 | `security-reviewer` | 安全风险与阻断结论 | 主 Agent |
| 性能专项 | `performance-reviewer` | 性能风险、指标与建议 | 主 Agent |
| 环境、部署、版本配置 | `configuration-manager` | 配置差异、验证、回滚方案 | 主 Agent；发布流程另按 delivery policy |
| 项目拆解、依赖与进度 | `project-manager` | 子任务、依赖、验收顺序 | 主 Agent |

## 指派记录

每次实际委派须在运行记录写入：`work_type`、`agent`、`scope`、`inputs`、`deliverables`、`acceptance`、`status`。仅列出 `agents/*.md` 不算实际委派。

## 选择规则

- 简单、单文件、范围明确且可直接验证的工作，由主 Agent 直接加载 Skill；不为并行而并行。
- 跨模块、公共接口、共享状态、高风险或需要独立判断时，才委派专业 Agent。
- 提出方案的 Agent 不得作为该方案或实现的唯一独立审查者。
- 写代码的 Agent 使用隔离 worktree；只读研究或审查可共用冻结版本。
- Agent 不可用时由主 Agent 承担其职责，并在运行记录标记 `fallback=coordinator`。
