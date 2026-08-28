# Workflows

根目录 `.yml` 只放**多个 Skill 协作**的入口 Workflow；单 Skill 由 `commands/` 直接加载。规范见 `AEGIS.md`。

| Command                | Canonical Workflow   | 固定模式/说明                                         |
| ---------------------- | -------------------- | ----------------------------------------------------- |
| `/do-today`            | （Skill 入口）       | **待办唯一入口** `dev-inbox`                          |
| `/dev-hub`             | （Skill 入口）       | **工作项唯一入口** `decompose-story`（需求或 T 编号） |
| `/design-task`         | `design-task.yml`    | 模式 A；插调研/grilling/交付                          |
| `/do-task`             | `do-task.yml`        | `task`；模式 B；经 decompose-story                    |
| `/create-feature`      | `do-task.yml`        | `feature`，无任务单新功能                             |
| `/hotfix`              | `hotfix.yml`         | 紧急修复                                              |
| `/code-review`         | `review.yml`         | `code-readonly`                                       |
| `/architecture-review` | `review.yml`         | `architecture-readonly`                               |
| `/submit-task`         | （Skill 入口）       | `dev-backfill`                                        |
| `/git-commit`          | （Skill 入口）       | `git-commit`                                          |
| `/memory-search`       | （helper）           | `aegis-memory.js`                                     |
| `/add-pattern`         | `add-pattern.yml`    | 沉淀 Pattern                                          |
| `/add-agent`           | `add-capability.yml` | `agent`，新增 Agent                                   |
| `/add-skill`           | `add-capability.yml` | `skill`，新增 Skill                                   |
| `/validate-harness`    | （命令内联）         | 结构校验 + 端到端冒烟                                 |

目录职责：

- `policies/`：跨 Workflow 共用的验证、审查、交付、风险定义。
- `patterns/`：可复用实现 Pattern。
- `.aegis/templates/`：仅框架级、Hook 要扫的产出格式（运行记录）。Skill 自己的交付物格式放在该 Skill 的 `references/`，随 Skill 一起迁移。人工 dry-run 见 `hooks/tests/manual-dry-run.md`。

改 Workflow 后运行：

```bash
python3 skills/scripts/aegis_harness.py validate
bash hooks/tests/test-e2e-task-lifecycle.sh
```

月度回顾：`python3 skills/scripts/aegis_harness.py metrics`。GitLab CI 在 MR/分支流水线强制 validate。
