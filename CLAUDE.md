@AGENTS.md

# Aegis Framework

<policy id="aegis-platform-policy">

Aegis 是本目录下的专家开发 Harness，不是业务代码本身。

## 边界

- 改本目录框架资产（agents、skills、workflows、rules、hooks）= 维护 Harness，无需 `.aegis/runs/` 运行记录。
- 改业务代码（src、配置、SQL 等）= 必须先通过 `/do-task`、`/create-feature` 或 `/hotfix` 建立 `.aegis/runs/<task_id>.md`。
- 业务事实（技术栈、构建命令、模块分层）写在同目录 `AGENTS.md`，不在此重复。
- 同一次任务若混合改动：框架资产可直接改；业务文件仍须运行记录 + 计划确认；建议先框架后业务、分步提交。

## 分层职责

| 资产     | 职责               | 强制力               |
| -------- | ------------------ | -------------------- |
| Workflow | 流程与人工确认闸门 | 软约束（流程步骤）   |
| Skill    | 可调用能力         | 软约束               |
| Agent    | 专家审查           | 软约束（默认只报告） |
| Hook     | 工具调用拦截       | **硬约束**（见下）   |
| Rule     | 稳定边界           | 软约束（上下文规则） |

**Hook 不是文字约定。** `settings.json` 注册 PreToolUse/PostToolUse 脚本（`hooks/pre-plan-write-guard.sh` 等），Write/Edit/Bash 前返回 `permissionDecision: deny` 即硬阻断。

## 开发闸门

- 计划未确认前不得改业务代码。Hook 只认运行记录中的 **`用户确认计划 | done`**（hotfix 认 **`问题确认：done`**），不认 Claude 主观判断。
- Pattern 未确认前不得改业务代码。Hook 只认 **`Pattern 选用确认 | done`**（采用或明确不采用均可）；hotfix 在问题确认后豁免。
- 用户确认信号（满足其一后，方可写入上述 done）：用户显式回复「确认」「同意」「go」「继续」「按计划执行」等，或 Slash 命令 `/do-task` 在计划展示后的明确批准。
- 禁止在未收到上述信号前自行将运行记录标为 done。
- SQL、生产配置、安全/鉴权模块 = 高风险，运行记录须标 **`高风险已确认 | done`**（须用户显式确认风险）。
- 无命令输出、测试结果或 diff 证据，不得声称任务完成；commit 前 Hook 还要求运行记录含验证实操行（或 `verification_skipped=yes`+原因）。
- 审查存在 P0 时，须用户确认并标记 **`P0已确认放行 | done`** 后才允许 `git commit`。
- 任务单回填（`update-task-info`）与 Git 提交（`git-commit-workflow`）是两个动作，不可混用或跳过。

## 风险等级（审查输出）

| 等级 | 含义                                           | 默认处理               |
| ---- | ---------------------------------------------- | ---------------------- |
| P0   | 阻断级：安全、数据丢失、明显越权、破坏模块边界 | 默认阻断，不得自动忽略 |
| P1   | 重要：可维护性、性能、测试缺口                 | 暴露给用户判断         |
| P2   | 建议：风格、小优化                             | 记录即可               |

细则见各 `agents/*-reviewer.md`；维护框架资产时见 `rules/aegis-framework.md`。

## Agent 默认行为

- 审查类 Agent 输出 P0/P1/P2 报告；P0 默认阻断。
- 仅当用户明确要求修 P0，或调整本目录框架元数据时，Agent 才可改文件。
- 不顺手重构无关代码；改动范围超出任务模块前先说明。

## 越界与止损

- Hook 阻断后：修正运行记录状态或补确认，再重试；禁止反复硬闯同一检查。
- 业务文件被误改：`git checkout -- <file>` / `git restore` 回滚，在运行记录标 `blocked` 并写明原因，重新走计划确认。
- 框架文件误改：同上，用 git 回滚；若影响 Hook 注册，优先恢复 `settings.json` 与 `hooks/`。

</policy>

## Claude Code 专属

- 开发者入口：`/do-today`、`/do-task <task_id>`、`/hotfix`
- 首次安装：填写本目录 `AGENTS.md`，配置 `.mcp.json`，创建 `.aegis/runs/`；参考 `.aegis/templates/project-AGENTS.md`
- 个人配置：`CLAUDE.local.md`（gitignore，与 CLAUDE.md 同级）
- 详细原则：维护框架资产时自动加载 `rules/aegis-framework.md`
- 会话压缩后若规则缺失：运行 `/memory` 或重读本文件 `<policy id="aegis-platform-policy">`

## graphify（团队模式，架构师统一维护）

统一图谱制品在 `graphify/`（`graph.json.gz`、`GRAPH_REPORT.md`、`team-manifest.json`）。

- 开发：各业务仓 `git pull && git submodule update --init .claude` 后，直接提问即可自动检索
- 架构师：配置 `graphify-repos.conf` 后，调用 `/graphify-publish` 或直接执行 `bash skills/graphify-publish/scripts/run_all.sh`
- 补充：`.claude/bin/graphify explain "<类名>"` / `path "<A>" "<B>"`
