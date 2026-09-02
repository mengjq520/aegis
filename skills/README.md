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

| Skill                 | tier      | 解决的问题类别                                           |
| --------------------- | --------- | -------------------------------------------------------- |
| `dev-inbox`           | core      | 我的待办唯一入口：拉取在办计划                           |
| `dev-clarify`         | core      | Dev 工作项的查询、澄清与可执行分解                       |
| `dev-backfill`        | core      | Dev 平台任务结果和状态回填                               |
| `git-commit`          | core      | 符合公司规范的完整代码提交闭环                           |
| `dev-retro`           | optional  | 从开发证据做编码复盘、学习行动和可选投递                 |
| `sync-upstream`       | optional  | fork 与 upstream 的安全同步                              |
| `grilling`            | optional  | 一个主题中开放决策的追问与闭合                           |
| `wiki-maintain`       | optional  | 把任务轨迹编译为持久经验 Wiki                            |
| `decompose-story`     | extension | 效能平台需求与任务工作项（受理/建单/启动/设计·开发分流） |
| `differential-review` | extension | 代码差异的安全审查                                       |
| `graphify`            | extension | 单个项目/语料知识图谱的构建、维护、查询与导出            |
| `graphify-publish`    | extension | 多仓局部图谱合并和团队统一图谱发布                       |
| `graph-navigate`      | extension | 基于代码图谱的结构理解与变更影响分析                     |
| `rockyas-integration` | extension | 为 XBRL 部署模块补齐 Rockyas Web 容器集成                |
| `tool-version-sync`   | extension | 多仓库多 VCS 版本间代码同步                              |

**入口边界（禁止抢题）：**

| 用户意图                       | 只走                            | 不要走                                   |
| ------------------------------ | ------------------------------- | ---------------------------------------- |
| 我的待办 / `/do-today`         | `dev-inbox`                     | `/dev-hub`、`decompose-story` 拉列表     |
| 效能编号（需求/T…）状态流转    | `decompose-story`（`/dev-hub`） | `dev-clarify` 单独查完就当已启动         |
| 只要详情或开发计划、不做 G0–G5 | `dev-clarify`                   | `decompose-story` 建单/启动              |
| 回填任务单                     | `dev-backfill`                  | `git-commit`                             |
| Git 提交                       | `git-commit`                    | `dev-backfill`                           |
| 建/更新 graphify 图谱          | `graphify`                      | `graph-navigate`、`graphify-publish`     |
| 谁调用了 / 影响范围 / 看懂架构 | `graph-navigate`                | `graphify` CLI                           |
| 多仓统一图谱发布               | `graphify-publish`              | 单仓 `graphify`                          |
| 安全差异审查                   | `differential-review`           | `graph-navigate` review 模式冒充安全报告 |
| 把任务轨迹编译进经验 wiki      | `wiki-maintain`                 | `dev-retro`、`graphify`                  |
| 个人编码成长复盘               | `dev-retro`                     | `wiki-maintain`                          |
| Rockyas 模块集成               | `rockyas-integration`           | 通用配置类 Skill                         |

判断是否拆分 Skill 时，先问“它是否在解决另一类可独立复用的问题”，而不是“它是否有另一个
步骤、命令或输出”。

**控制：** 新建走 `workflows/add-capability.yml`。落盘后 `python3 skills/scripts/aegis_harness.py validate` 硬拦——未进清单、多个 `responsibility`、已收拢的拆分路径复活，一律 FAIL。CI 已跑 validate。
