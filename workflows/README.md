# Workflows

`.yml` = 端到端流程；`commands/` = Slash 入口。规范：`AEGIS.md`。

| Command                | Workflow                  | 说明           |
| ---------------------- | ------------------------- | -------------- |
| `/do-today`            | `do-today.yml`            | 拉待办         |
| `/do-task`             | `do-task.yml`             | 主开发闭环     |
| `/hotfix`              | `hotfix.yml`              | 紧急修复       |
| `/fetch-tasks`         | `fetch-tasks.yml`         | 仅拉任务       |
| `/decompose-task`      | `decompose-task.yml`      | 分解任务       |
| `/create-feature`      | `create-feature.yml`      | 新功能         |
| `/code-review`         | `code-review.yml`         | 代码审查       |
| `/architecture-review` | `architecture-review.yml` | 架构审查       |
| `/submit-task`         | `submit-task.yml`         | 回填           |
| `/git-commit`          | `git-commit.yml`          | 提交           |
| `/memory-search`       | `memory-search.yml`       | 检索记忆       |
| `/add-pattern`         | `add-pattern.yml`         | 沉淀 pattern   |
| `/add-agent`           | `add-agent.yml`           | 新 Agent       |
| `/add-skill`           | `add-skill.yml`           | 新 Skill       |
| `/validate-harness`    | `validate-harness.yml`    | 结构与闭环体检 |

改 workflow 后：`python3 skills/scripts/aegis_harness.py validate`。

端到端闭环冒烟：`bash hooks/tests/test-e2e-task-lifecycle.sh`。

月度回顾：`python3 skills/scripts/aegis_harness.py metrics`。

GitLab CI：`.gitlab-ci.yml` 在 MR/分支流水线强制 validate。
