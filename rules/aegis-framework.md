# Aegis 框架规则

硬约束见 `AEGIS.md` 中 `<policy id="aegis-policy">`。

## 入口文件分工


| 位置                                           | 文件                | 用途                                            |
| -------------------------------------------- | ----------------- | --------------------------------------------- |
| 本目录（源仓根 / 业务仓 `.claude/`）                    | `AEGIS.md`        | 唯一政策源                                         |
| 同上                                           | `CLAUDE.md`       | Claude Code 入口，只 `@AEGIS.md` + Claude Code 专属 |
| 同上                                           | `CLAUDE.local.md` | 个人本地配置（gitignore）                             |
| 同上                                           | `.mcp.json`       | dev-hub MCP 生效配置                              |
| 源仓 `.aegis/runs/`；业务仓 `.claude/.aegis/runs/` | 运行记录              | Hook 读取                                       |
| 业务仓根目录                                       | `AGENTS.md`       | 跨工具公共规则 + 业务技术栈/命令/分层                         |
| 业务仓根目录                                       | `CLAUDE.md`       | `@AGENTS.md` + 业务 Claude Code 专属              |


首次安装到业务仓：填写根目录 `AGENTS.md`（参考 `.aegis/templates/project-AGENTS.md`），配置 `.mcp.json`，创建运行记录目录。

## 三层规则分工


| 层次  | 载体                                                                 | 解决什么问题                |
| --- | ------------------------------------------------------------------ | --------------------- |
| 入口  | 业务 `AGENTS.md` + 业务 `CLAUDE.md`；框架 `AEGIS.md`（经本目录 `CLAUDE.md` 导入） | Agent 第一眼需要的项目边界与框架契约 |
| 按需  | `rules/`、Skills、Workflows、Memory                                   | 特定目录或流程才需要的细节         |
| 硬门禁 | Hooks、`settings.json` permissions、CI                               | 漏一次就出事故的动作            |


- **蓝色（项目事实）** → `AGENTS.md`
- **绿色（完成证据）** → `workflows/policies/verification.yml`、`.aegis/runs/`（含变更契约与 AC 覆盖）、完成报告模板
- **红色（高风险）** → `workflows/policies/risk.yml` + Hook + permissions deny



## 资产编写边界

- Skill 写可调用能力，**含该能力自身的状态流转与确认闸门**。
- Workflow 只写**多个 Skill 协作**时的编排顺序，不重复单个 Skill 已声明的步骤。
- Skill 不负责绕过协作 Workflow 的人工确认。
- Agent 写审查标准，默认只报告；例外见 `AEGIS.md` `<policy id="aegis-policy">`。
- Hook 写拦截逻辑，规则变更时同步 `workflows/policies/risk.yml`。
- 稳定策略只写在 `AEGIS.md`，不在 hooks/workflows 重复扩散。



## 验证与审查

- 验证命令选择顺序见 `workflows/policies/verification.yml`。
- Sensor 清单见同文件 `required_sensors`；结果必须写入 `.aegis/runs/<task_id>.md`。
- 确定性工具结果优先于主观判断；跳过 sensor 须说明原因。
- 业务项目应在 `AGENTS.md` 或 README 中提供可执行的 build/test/lint 命令；Agent 不应臆造命令。



## 规则维护节奏

1. **从真实错误加规则** — 第二次犯同类错才写入 `AGENTS.md` 或 `rules/`。
2. **写成可检查行为** — 「注意边界」改为「改动超出 `src/auth/` 前先说明原因」。
3. **定期删** — 已被 Hook 或 CI 接管的约束，从入口文件移除或改为一行指向。
4. **经验沉淀** — 可选写入 `.aegis/memory/lessons.md` 或 `workflows/patterns/`；不必全部上升为入口规则。



## 混合改动

同一次任务同时改框架资产与业务代码时：

1. 必须先有 `.aegis/runs/<task_id>.md` 且 `用户确认计划 | done`（业务侧门槛不因改框架而免除）。
2. 框架文件（本目录 agents/skills 等）Hook 直接放行；业务文件仍受运行记录约束。
3. 建议顺序：先完成计划确认 → 改框架（若需要）→ 改业务 → 验证 → 审查。
4. 提交时分开描述框架变更与业务变更，避免一次 commit 混两类意图。



## 确认协议（Workflow 软层 + Hook 硬层）


| 层        | 职责                                  |
| -------- | ----------------------------------- |
| Workflow | 展示计划，等待用户显式确认，**之后**才写 `用户确认计划      |
| Hook     | 只 grep 运行记录，有 done 才放行业务 Write/Edit |


用户确认信号示例：「确认」「同意」「go」「继续」「按计划执行」。Claude 不得替用户推断同意。

## 越界止损


| 场景           | 动作                                                            |
| ------------ | ------------------------------------------------------------- |
| Hook deny    | 读 deny 原因 → 补运行记录或请用户确认 → 重试，勿循环硬闯                            |
| 业务文件误改       | `git restore <file>` → 运行记录标 `blocked` 记原因 → 重新确认计划           |
| 框架/Hooks 误改  | `git restore` → `bash -n hooks/*.sh` 验证 → 确认 settings.json 注册 |
| P0 审查未处理即想提交 | `pre-commit-task.sh` 阻断 commit，先修或获用户豁免                       |


