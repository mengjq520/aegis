# Skills

Skill 按“问题类别”划分，而不是按操作步骤拆分。每个 Skill 声明一个公开 `responsibility`，并可
包含解决该类问题所需的查询、分析、生成、验证、交付、工具集成、状态流转和闸门。多个 Skill
协作时才由 Workflow 编排。

```bash
python3 skills/scripts/aegis_harness.py list
python3 skills/scripts/aegis_harness.py search <keyword>
python3 skills/scripts/aegis_harness.py info <skill-name>
python3 skills/scripts/aegis_harness.py validate
```

Skill 包**只含运行时**（`SKILL.md`、`references/`、`scripts/`、`template/`）。测评用例、报告、Live eval 一律在 `maintainer/eval/<skill-name>/`，见该目录 README。

| Skill                 | tier      | 解决的问题类别                                |
| --------------------- | --------- | --------------------------------------------- |
| `dev-workitem`        | core      | 效能工作项：待办、详情、计划、状态操作与回填  |
| `git-commit`          | core      | 符合公司规范的完整代码提交闭环                |
| `sync-upstream`       | optional  | fork 与 upstream 的安全同步                   |
| `grilling`            | optional  | 一个主题中开放决策的追问与闭合                |
| `wiki-maintain`       | optional  | 把任务轨迹编译为持久经验 Wiki                 |
| `security-review`     | extension | 代码差异的安全审查                            |
| `graphify`            | extension | 单个项目/语料知识图谱的构建、维护、查询与导出 |
| `graph-navigate`      | extension | 基于代码图谱的结构理解与变更影响分析          |
| `task-completion`     | extension | 设计任务完成：先完成任务，再确认工时，最后创建开发任务 |
| `rockyas-integration` | extension | 为 XBRL 部署模块补齐 Rockyas Web 容器集成     |
| `tool-version-sync`   | extension | 多仓库多 VCS 版本间代码同步                   |

**入口边界（禁止抢题）：**

| 用户意图                        | 只走                         | 不要走                                   |
| ------------------------------- | ---------------------------- | ---------------------------------------- |
| 我的待办 / `/do-today`          | `dev-workitem mode=inbox`    | 加载详情、计划、状态或回填模块           |
| 只有效能编号（需求/T…）         | `dev-workitem mode=detail`   | 推定用户要求启动或写入                   |
| 详情或开发计划                  | `detail` / `plan`            | 只读请求进入状态流转                     |
| 受理、建单、启动、设计/开发分流 | `workitem`                   | 跳过状态或用户确认                       |
| 回填任务单                      | `backfill`                   | 从“代码完成”自行推定写入                 |
| Git 提交                        | `git-commit`                 | 跳过 `dev-workitem mode=backfill`        |
| 建/更新 graphify 图谱           | `graphify`                   | `graph-navigate`                         |
| 谁调用了 / 影响范围 / 看懂架构  | `graph-navigate`             | `graphify` CLI                           |
| 多仓统一图谱发布                | 架构师本机 skill（不在本仓） | 业务仓、单仓 `graphify`                  |
| 安全差异审查                    | `security-review`            | `graph-navigate` review 模式冒充安全报告 |
| 把任务轨迹编译进经验 wiki       | `wiki-maintain`              | `graphify`                               |
| 设计任务完成并登记工时          | `task-completion`            | 用回填代替工时，或直调 `submit_task_workload` |
| Rockyas 模块集成                | `rockyas-integration`        | 通用配置类 Skill                         |

判断是否拆分 Skill 时，先问“它是否在解决另一类可独立复用的问题”，而不是“它是否有另一个
步骤、命令或输出”。

**控制：** 新建走 `workflows/add-capability.yml`。落盘后 `python3 skills/scripts/aegis_harness.py validate` 硬拦——未进清单、多个 `responsibility`、已收拢的拆分路径复活，一律 FAIL。CI 已跑 validate。
