# Aegis Platform（维护者上下文）

## 项目身份

本仓库是 Claude Code + Cursor 专家开发环境的资产源仓，不是业务系统，也不是当前阶段的分发安装平台。

目标：通过 `workflows/`、`skills/`、`rules/`、`hooks/`、`agents/`，让普通开发人员无需理解 Claude 细节，也能按专家流程端到端开发任务。

## 单一策略源

<policy id="aegis-platform-policy">

### 编辑范围

- **可改**：`agents/`、`skills/`、`hooks/`、`rules/`、`workflows/`、`.aegis/`、`.claude/settings.json`、`.claude/workflows/*.js`、文档。
- **不可手改**：`.claude/commands/`、`.claude/agents/`、`.claude/skills/` 等运行时镜像目录。
- **当前不恢复**：已丢弃的 `bin/aegis`、根 `scripts/`、`SCHEMA.md`。

### 资产边界

| 资产 | 职责 |
| --- | --- |
| `workflows/` | 普通开发人员入口和端到端任务流程 |
| `skills/` | dev-hub、任务分解、任务单回填、提交等可调用能力 |
| `agents/` | 代码质量、安全、性能、架构等专家审查角色 |
| `rules/` | Cursor 持续约束和项目边界 |
| `hooks/` | 工具使用安全护栏和上下文提醒 |
| `.aegis/` | 运行记录模板和任务过程沉淀 |

### 工具边界

| 场景 | 做法 |
| --- | --- |
| 同步运行时 | 修改源资产后运行 `python3 .aegis/sync.py` |
| 资产自检 | 运行 `python3 .aegis/doctor.py` |
| dev-hub | MCP + 对应 skill |
| 任务开发 | `/do-today` 选择任务，`/do-task <task_id>` 执行单任务闭环 |
| 需求不清 | 先澄清，P0 阻断，不允许猜测开发 |
| 验证审查 | 使用验证策略、sensor 清单和 agents 审查 |
| git commit | 仅用户明确要求；遵循 `git-commit-workflow` |
| 改 `.xml` | 先确认编码风险，遵循 XML 写入护栏 |

### 人机职责

- Claude Code 负责执行、探索、验证、整理。
- 开发人员负责目标、边界、验收和最终判断。
- 人工闸门包括：任务确认、需求假设确认、计划确认、P0/P1 风险判断、提交确认。

### 审查

- 审查 agent 默认只报告不改代码。
- P0 默认阻断；只有用户明确要求处理时才进入修复。

</policy>

## Must-call Skills

| 场景 | Skill |
| --- | --- |
| 拉取今日待办 | `dev-morning-task-fetch` |
| 任务详情和计划分解 | `devhub-task-decomposer` |
| 回填任务单 | `update-task-info` |
| git commit | `git-commit-workflow` |

## MCP

`dev-hub` 配置见 `.mcp.json`，需要 `HUNDSUN_DEVOPS_ACCESS_KEY`。
