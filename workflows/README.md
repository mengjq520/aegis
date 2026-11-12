# Workflows

根目录 `.yml` 只放**多个 Skill 协作**的入口 Workflow；单 Skill 由 `commands/` 直接加载。Slash 只保留 AEGIS ENTRY。规范见 `AEGIS.md`。

| Command           | Canonical Workflow | 固定模式/说明                           |
| ----------------- | ------------------ | --------------------------------------- |
| `/do-today`       | （Skill 入口）     | `dev-workitem mode=inbox` 待办快捷入口  |
| `/dev-hub`        | （Skill 入口）     | `dev-workitem` 统一入口，按意图选择模式 |
| `/design-task`    | `design-task.yml`  | 模式 A；插调研/grilling/交付            |
| `/do-task`        | `do-task.yml`      | `task`；模式 B；经 dev-workitem         |
| `/create-feature` | `do-task.yml`      | `feature`，无任务单新功能               |
| `/hotfix`         | `hotfix.yml`       | 紧急修复                                |

提交走 `skills/git-commit`；回填走 `skills/dev-workitem mode=backfill`；审查策略走 `policies/review.yml`；新增 Agent/Skill 走 `add-capability.yml`；沉淀 Pattern 走 `add-pattern.yml`；Skill 行为演化走 `skill-evolve.yml`（闭环，再人工采纳）；校验走 AEGIS §8 / CI。这些不是 Slash。

效能平台节点对照表是 `platform-node-bridge.json`。平台只编排两条短流程：设计 `FND-01 → REQ-01 → FND-05`，开发 `FND-01 → DEV-02 → FND-05`。Skill 正文留在本仓库，运行产物落在业务仓 `.dev-cli`。业务仓执行步骤时读该表的副本 `.dev-cli/node-bridge.json`。

目录职责：

- `policies/`：跨 Workflow 共用的验证、审查、交付、风险定义。
- `patterns/`：可复用实现 Pattern。
- `scripts/`：仅被 yml 调用的确定性收集脚本，不写编排。
- Skill 自己的交付物格式放在该 Skill 的 `references/`。人工 dry-run 见 `maintainer/hooks-tests/manual-dry-run.md`。运行记录见 AEGIS RUN-RECORD。

改 Workflow 后运行：

```bash
python3 skills/scripts/aegis_harness.py validate
bash maintainer/hooks-tests/test-pre-tool.sh
```

业务仓 commit 前会自动跑 `aegis_verify_exec.py`（真实 compile/test，结果写入运行记录 `[verify-exec]` 行）。跳过：`verification_skipped=yes` + 原因，或 `AEGIS_VERIFY_EXEC=0`（维护者）。

改 `workflows/scripts/*.py` 后运行：

```bash
python3 -m unittest discover -s maintainer/workflow-scripts-tests -p 'test_aegis_*.py' -v
```

月度回顾：`python3 skills/scripts/aegis_harness.py metrics`。GitLab CI 在 MR/分支流水线强制 validate。
