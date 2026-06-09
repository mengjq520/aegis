# Skills

`skills/` 是 Aegis 的能力层。普通开发人员不需要知道每个 Skill 的细节，Workflow 会在合适阶段调用它们。

## 核心任务能力

| Skill                    | 用途                              |
| ------------------------ | --------------------------------- |
| `dev-morning-task-fetch` | 从 dev-hub 获取当前用户待办和需求 |
| `devhub-task-decomposer` | 根据任务详情拆解可执行计划        |
| `update-task-info`       | 开发完成后回填任务单              |
| `git-commit-workflow`    | 用户明确要求后按规范提交代码      |

## 辅助能力

| Skill                       | 用途                       |
| --------------------------- | -------------------------- |
| `developer-growth-analysis` | 分析开发行为并输出成长建议 |

## 使用边界

- 任务单相关能力必须通过 dev-hub MCP。
- Git 提交必须由用户明确触发。
- 任务单回填与代码提交是两个不同动作：`update-task-info` 只回填任务单，`git-commit-workflow` 只提交代码。
- Skill 是能力包，不负责绕过 Workflow 的人工确认闸门。
- 新增 Skill 时必须说明触发场景、输入、输出和边界。
