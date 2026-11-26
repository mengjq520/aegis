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
| `grilling`            | optional  | 一个主题中开放决策的追问与闭合                |
| `wiki-maintain`       | optional  | 把任务轨迹编译为持久经验 Wiki                 |
| `dev-design`          | optional  | 设计类型已确定后编写并保存设计文档            |
| `external-api-doc`    | optional  | 按公司模板把表结构、接口逻辑与出入参产出为对外接口文档 |
| `sync-requirement-versions` | optional | 把一个需求在已提交版本上的任务、工时和代码同步到其余挂载版本 |
| `xml-encoding-safe-edit` | optional | 按原编码安全修改 GBK/GB2312 XML，避免中文乱码 |
| `security-review`     | extension | 代码差异的安全审查                            |
| `graphify`            | extension | 单个项目/语料知识图谱的构建、维护、查询与导出 |
| `graph-navigate`      | extension | 基于代码图谱的结构理解与变更影响分析          |
| `task-completion`     | extension | 完成任务、登记工时并创建关联开发任务          |
| `version-switch`      | extension | 多仓库工作区统一切换到同一版本分支            |

全部 Skill 都在 `skills/<name>/`。这是 Claude 的发现目录，不要挪到别处。未进上表的 Skill 保留 `disable-model-invocation: true`，只按名字加载。同步到业务仓时原样复制到 `.claude/skills/<name>/`。

架构节点的共同约束在 `workflows/policies/architecture-node-contract.md`，节点正文不再各写一份。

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
| 设计任务完成并登记工时          | `task-completion`            | 用 `dev-workitem` 回填代替工时，或直调 `submit_task_workload` |
| 写设计正文                      | `dev-design`                 | 只用任务编号触发 `dev-design`；编号先走 `dev-workitem` |
| 多仓库切到同一版本              | `version-switch`             | 逐仓手写 `git checkout`                        |
| 生成/输出对外接口文档           | `external-api-doc`           | 裸写 docx                                        |
| 需求跨版本同步任务与代码        | `sync-requirement-versions`  | 在每个版本手工重做一遍                           |
| 修改 GBK/GB2312 XML             | `xml-encoding-safe-edit`     | 用普通编辑把中文写成乱码                         |

判断是否拆分 Skill 时，先问“它是否在解决另一类可独立复用的问题”，而不是“它是否有另一个
步骤、命令或输出”。

**控制：** 新建用户可触发 Skill 走 `workflows/add-capability.yml`，并写入 `install-manifest.json`。其余 Skill 留在 `skills/`，必须 `disable-model-invocation: true`。落盘后 `python3 skills/scripts/aegis_harness.py validate` 硬拦：清单内缺契约、未关闭自动触发的未登记 Skill、已收拢的拆分路径复活，一律 FAIL。CI 已跑 validate。
