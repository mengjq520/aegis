---
paths:
  - "AEGIS.md"
  - "AGENTS.md"
  - "CLAUDE.md"
  - ".claude/agents/**"
  - ".claude/skills/**"
  - ".claude/workflows/**"
  - ".claude/hooks/**"
  - ".claude/scripts/**"
  - ".claude/commands/**"
  - ".claude/rules/**"
---

# 编码风格

下列条款均为必须。未写出的习惯不作为闸门。

- 文本文件统一 UTF-8。
- Markdown 面向开发人员时要直接、简洁、可执行。
- Workflow 写流程边界，不堆大段通用原则。
- Skill 写可调用能力、输入、输出和触发条件。
- Agent 写专家角色和审查标准，默认只报告不改代码。
- Hook 写安全护栏，不替代 Workflow 或开发人员判断。
- 稳定策略只写在 `AEGIS.md`，不要在 hooks/workflows 重复扩散。
