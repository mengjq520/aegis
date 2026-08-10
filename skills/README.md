# Skills

能力层。规范：`AEGIS_HARNESS.md`。

```bash
python3 skills/scripts/aegis_harness.py list
python3 skills/scripts/aegis_harness.py search <keyword>
python3 skills/scripts/aegis_harness.py info <skill-name>
python3 skills/scripts/aegis_harness.py validate
```

分档：`skills/install-manifest.json`（仅 core/optional/extension 名单）。元数据以各 `SKILL.md` 为准。

| Skill                           | tier      | 用途         |
| ------------------------------- | --------- | ------------ |
| `dev-morning-task-fetch`        | core      | 拉待办       |
| `devhub-task-decomposer`        | core      | 分解任务     |
| `update-task-info`              | core      | 回填任务单   |
| `git-commit-workflow`           | core      | 规范提交     |
| `developer-growth-analysis`     | optional  | 成长分析     |
| `sync-upstream`                 | optional  | 同步上游     |
| `grilling`                      | optional  | 决策树对齐   |
| `differential-review`           | extension | 安全差异审查 |
| `graphify` / `graphify-publish` | extension | 知识图谱     |

新增：`/add-skill`。改完跑 `aegis_harness.py validate`。
