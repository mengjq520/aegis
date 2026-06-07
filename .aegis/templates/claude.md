# Aegis Claude Runtime Context

本文件由 Aegis 安装到目标项目的 `.claude/claude.md`。

## 使用边界

- 普通任务从 `/do-today` 或 `/do-task <RW-xxxxx>` 开始。
- 需求不清时必须先澄清，不允许猜测开发。
- 代码修改完成后先验证和审查，再按需回填任务单。
- 只有用户明确要求时才提交代码。

## 资产说明

- `commands/`：Claude Code slash commands。
- `agents/`：质量、安全、性能、架构等专家审查角色。
- `skills/`：dev-hub、任务分解、任务回填、提交等能力。
- `workflows/`：本地 JS 编排脚本。
- `hooks/`：工具使用安全护栏。
- `rules/`：持续生效的项目规则。
- `output-styles/`：输出风格。

项目专属背景请维护目标项目根目录的 `CLAUDE.md`。
