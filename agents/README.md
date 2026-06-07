# Agents

`agents/` 是 Aegis 的专家审查层，用来把普通开发人员缺少的工程经验补进 Claude 工作流。

## 定位

- Agent 默认只输出报告，不直接改代码。
- Agent 用于审查、研究、简化建议和风险识别。
- P0 风险必须暴露给用户判断，不能被 Claude 自动忽略。

## 当前 Agent

| 文件 | 专家能力 |
| --- | --- |
| `code-reviewer.md` | 代码质量、可维护性、测试风险 |
| `security-reviewer.md` | 安全、注入、越权、敏感信息风险 |
| `performance-reviewer.md` | 性能和复杂度风险 |
| `architecture-reviewer.md` | 模块边界、依赖方向、扩展性风险 |
| `code-simplifier.md` | 简化建议，只报告不重构 |
| `research.md` | 技术调研和方案依据 |

## 与端到端流程的关系

`/do-task` 在验证后进入专家审查阶段。审查结果写入运行记录和完成报告，开发人员负责最终判断是否处理 P0/P1。
