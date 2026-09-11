# Workflows

根目录 `.yml` 只放**多个 Skill 协作**的入口 Workflow；单 Skill 由 `commands/` 直接加载。Slash 只保留 AEGIS ENTRY。规范见 `AEGIS.md`。

| Command           | Canonical Workflow | 固定模式/说明                                         |
| ----------------- | ------------------ | ----------------------------------------------------- |
| `/do-today`       | （Skill 入口）     | **待办唯一入口** `dev-inbox`                          |
| `/dev-hub`        | （Skill 入口）     | **工作项唯一入口** `decompose-story`（需求或 T 编号） |
| `/design-task`    | `design-task.yml`  | 模式 A；插调研/grilling/交付                          |
| `/do-task`        | `do-task.yml`      | `task`；模式 B；经 decompose-story                    |
| `/create-feature` | `do-task.yml`      | `feature`，无任务单新功能                             |
| `/hotfix`         | `hotfix.yml`       | 紧急修复                                              |

提交走 `skills/git-commit`；回填走 `skills/dev-backfill`；审查策略走 `policies/review.yml`；新增 Agent/Skill 走 `add-capability.yml`；沉淀 Pattern 走 `add-pattern.yml`；Skill 行为演化走 `skill-evolve.yml`（闭环，再人工采纳）；校验走 AEGIS §8 / CI。这些不是 Slash。

目录职责：

- `policies/`：跨 Workflow 共用的验证、审查、交付、风险定义。
- `patterns/`：可复用实现 Pattern。
- `scripts/`：仅被 yml 调用的确定性收集脚本，不写编排。
- `.aegis/templates/`：仅框架级、Hook 要扫的产出格式（运行记录）。Skill 自己的交付物格式放在该 Skill 的 `references/`，随 Skill 一起迁移。人工 dry-run 见 `hooks/tests/manual-dry-run.md`。

改 Workflow 后运行：

```bash
python3 skills/scripts/aegis_harness.py validate
bash hooks/tests/test-e2e-task-lifecycle.sh
```

月度回顾：`python3 skills/scripts/aegis_harness.py metrics`。GitLab CI 在 MR/分支流水线强制 validate。
