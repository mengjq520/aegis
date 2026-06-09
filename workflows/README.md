# Workflows

Aegis 工作流源资产目录。所有 `.yml` 文件描述一个 Claude Code 可执行的端到端流程；`commands/` 提供对应的 Slash Command 入口。

## Slash Command 列表

| Command                | Workflow                  | 说明                                             |
| ---------------------- | ------------------------- | ------------------------------------------------ |
| `/do-today`            | `do-today.yml`            | 普通开发入口：拉待办、推荐任务、确认后转 do-task |
| `/do-task`             | `do-task.yml`             | 单任务端到端专家开发流程（主入口）               |
| `/hotfix`              | `hotfix.yml`              | 生产问题紧急修复快速通道                         |
| `/fetch-tasks`         | `fetch-tasks.yml`         | 仅拉任务，不开发                                 |
| `/decompose-task`      | `decompose-task.yml`      | 分解 dev-hub 任务单/需求单                       |
| `/create-feature`      | `create-feature.yml`      | 新功能标准开发流程                               |
| `/code-review`         | `code-review.yml`         | 代码质量与安全审查                               |
| `/architecture-review` | `architecture-review.yml` | 架构合理性审查                                   |
| `/submit-task`         | `submit-task.yml`         | 向 dev-hub 提交任务单更新                        |
| `/git-commit`          | `git-commit.yml`          | 按项目规范安全提交代码                           |
| `/memory-search`       | `memory-search.yml`       | 检索历史运行记录、pattern 和经验教训             |
| `/add-pattern`         | `add-pattern.yml`         | 将已完成任务沉淀为可复用开发 pattern             |
| `/add-agent`           | `add-agent.yml`           | 新增 Agent 资产                                  |
| `/add-skill`           | `add-skill.yml`           | 新增 Skill 资产                                  |

## 策略文件（无对应 Command）

| 文件              | 说明                                                                         |
| ----------------- | ---------------------------------------------------------------------------- |
| `risk-policy.yml` | 变更风险分级策略（LOW/MEDIUM/HIGH），被 `hooks/pre-plan-write-guard.sh` 引用 |

## 开发模式库

| 目录                        | 说明                                                                 |
| --------------------------- | -------------------------------------------------------------------- |
| `patterns/`                 | 项目特定操作规范（添加字段、新增接口等），由 `/do-task` 提示人工确认 |
| `patterns/README.md`        | 模式库使用说明和贡献指南                                             |
| `patterns/_template.md`     | 新建 pattern 的格式参考                                              |
| `patterns/add-db-field.yml` | 为已有数据库表新增字段的分步流程                                     |

## 支撑文档（运行时引用）

| 文件                            | 说明                         |
| ------------------------------- | ---------------------------- |
| `clarification-template.md`     | 需求不清时的澄清输出格式     |
| `verification-policy.md`        | 验证命令选择规则             |
| `sensor-checklist.md`           | 测试/构建/lint/类型检查清单  |
| `completion-report-template.md` | 任务完成汇报格式             |
| `dry-run-cases.md`              | 端到端和阻断路径人工演练用例 |

## 设计边界

- Slash Command 对应 `/do-today` 和 `/do-task` 是主入口，其余为辅助命令
- **不**在这里放业务代码
- **不**新增外部 Task Engine 来替代 Claude 执行
- `aegis-*.js` 是上下文 helper，不是自动并行编排引擎
- `patterns/` 中的 pattern 文件由开发团队根据实际任务积累，不由框架维护者预设
- 修改 workflow 后人工确认对应 command、skill、agent、hook 引用仍然成立
