# Aegis Harness SOP

> 唯一权威规范。维护框架时读本文即可。

## 1. 定位

安装在业务项目 `.claude/` 中的研发 Harness：拉待办 → 计划确认 → 改代码 → 验证 → 审查 → 回填 → 显式提交。不管业务库表与部署。

**禁止**：Skill 绕过闸门；自动 `git commit` / `git push`。

## 2. 分层

| 层   | 目录         | 职责                          |
| ---- | ------------ | ----------------------------- |
| 入口 | `commands/`  | Slash → Workflow              |
| 流程 | `workflows/` | 步骤与闸门                    |
| 能力 | `skills/`    | 契约化能力包                  |
| 专家 | `agents/`    | 审查（默认只报告）            |
| 护栏 | `hooks/`     | 硬拦截                        |
| 规则 | `rules/`     | 常驻约束                      |
| 记忆 | `.aegis/`    | 运行记录 / lessons / patterns |

## 3. Skill 契约

模板：`skills/_templates/SKILL.contract.md`  
分档：`skills/install-manifest.json`（仅 core/optional/extension 名单；元数据读 SKILL.md）

**所有 Skill 必填：** `name` `type` `description`(≥20字) `version` `status` `risk` `triggers` `boundaries`  
**core 额外必填：** `inputs` `outputs` `failure_codes` `gates`  
`tier` 以 manifest 名单为准；frontmatter 若写了须一致。

新增：`/add-skill` → 写入名单 → `python3 skills/scripts/aegis_harness.py validate`

## 4. 闸门（Hook 硬拦）

策略文件：`workflows/risk-policy.yml`。写业务文件前 Hook 认运行记录文本：

| 闸门         | 认什么                        | 说明                                                      |
| ------------ | ----------------------------- | --------------------------------------------------------- |
| 计划确认     | `用户确认计划 \| done`        | hotfix 认问题确认；拦写业务文件                           |
| Pattern 选用 | `Pattern 选用确认 \| done`    | hotfix 豁免；拦写业务文件                                 |
| 高风险       | `高风险已确认 \| done`        | SQL/鉴权/生产配置                                         |
| 提交         | 验证+审查+回填 + **验证证据** | `pre-commit-task.sh`；`verification_skipped=yes` 须有原因 |
| P0 提交      | `P0已确认放行 \| done`        | `p0_count>0` 或审查表有 P0 时强制                         |

冒烟：

```bash
bash hooks/tests/test-pre-plan-write-guard.sh
bash hooks/tests/test-pre-commit-task.sh
```

## 5. 体检与 CI

```bash
python3 skills/scripts/aegis_harness.py list|search|info|validate|metrics
```

[`.gitlab-ci.yml`](.gitlab-ci.yml) 在 MR/分支推送时自动跑 `validate` + Hook 冒烟。  
本地先验同上两条命令，再 push。业务仓不必复制该 yaml。  
无 Pipeline 时查：CI 开关、Runner、文件是否已在当前分支。

## 6. 高频 Pattern

`add-db-field` / `add-api-endpoint` / `fix-bug`（见 `.aegis/memory/patterns-index.md`）。  
`/do-task` 分类后须完成 Pattern 选用确认才能开发。

`fix-bug`：须先有可红反馈环证据，再确认根因与修复面。  
计划前决策对齐：optional skill `grilling`（不代替「用户确认计划」）。
