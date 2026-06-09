# Hooks

`hooks/` 是 Aegis 的安全护栏层，用来约束 Claude Code 的工具使用行为。

## 当前 Hook

| 文件                          | 作用                                           |
| ----------------------------- | ---------------------------------------------- |
| `session-start.sh`            | 会话启动时展示上下文摘要和项目状态             |
| `session-compact-restore.sh`  | 会话压缩后恢复 Aegis 关键上下文                |
| `pre-plan-write-guard.sh`     | 未建立任务上下文或计划未确认前阻止修改业务代码 |
| `pre-tool-bash-guard.sh`      | 阻止直接 `git commit` 和危险 `rm -rf`          |
| `pre-commit-task.sh`          | 运行记录未完成时阻止 `git commit`              |
| `xml-write-guard.sh`          | 阻止直接写 XML，要求使用安全编辑流程           |
| `post-tool-write-reminder.sh` | 写文件后提醒验证和运行记录                     |
| `stop-notify.sh`              | 会话停止通知                                   |

## 闸门规则

- 当项目根 `.aegis/runs/` 没有运行记录时，阻止修改业务文件；维护框架资产请修改 `.claude/` 下文件。
- 当 `.aegis/runs/<task_id>.md` 中未标「用户确认计划 | done」或 hotfix「问题确认：done」时，阻止修改业务代码。
- 当运行记录中未完成验证、审查和任务单回填时，阻止 `git commit`；无关联任务单的 hotfix 必须显式记录「回填任务单 | skipped：无关联任务单」。
- 直接 `git commit` 被阻止，必须通过 `git-commit-workflow` skill 的脚本提交。
- PostToolUse 的 Prettier 仅作用于 `.claude/` 框架资产，避免静默改业务文件。

## 设计边界

Hook 只负责安全提醒和阻断，不替代 Workflow 和开发人员判断。修改 hooks 或 `settings.json` 后需人工确认注册路径仍然正确。
