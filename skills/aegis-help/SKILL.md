---
name: aegis-help
description: 从统一入口解释项目用法和已有能力，回答帮助问题时不执行对应动作。
disable-model-invocation: true
---

# Aegis 使用指南

仅使用本项目 `.claude/`。按问题读取 [主路由](../aegis-mode/SKILL.md) 和相关清单，说明实际范围、输入和结果。用户询问使用方法时只给出一条适用示例，示例中的编号需要替换。

| 目的 | 调用示例 |
| --- | --- |
| 仅需求分析 | `/aegis-mode 只分析 T123 的需求，不操作平台` |
| 设计 | `/aegis-mode 仅为 T123 生成详细设计` |
| 工程调查 | `/aegis-mode 定位金额重复统计原因，不改代码` |
| 工程实现 | `/aegis-mode 修复空值处理，不提交` |
| 交付 | `/aegis-mode T123 完整需求交付，到设计任务启动并回读为止` |
| 能力查询 | `/aegis-mode 帮助 查看当前可用能力` |
| 模型设置 | `/aegis-mode setup-aegis` |
| 整理偏好 | `/aegis-mode automate-me` |

内部能力按用途或名称从同级目录定位。模型分工见 [委派参考](../aegis-mode/references/delegation.md)，平台操作见 [执行约束](../aegis-mode/references/context.md)。对无法确认的环境和平台状态说明限制。

按需参考[提示词写法](references/prompting.md)和[示例](references/recipes.md)。
