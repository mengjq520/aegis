# Harness / 效能 AI + dev-cli（平台知识）

> **Agent 默认必读**：涉及任务绑流、`dev-cli flow`、节点 Skill、平台活动模板时，先读本文 + `.dev-cli/CLOSED-LOOP.md` + `.dev-cli/node-bridge.json`。  
> **官方文档（iknow）**：https://iknow.hs.net/portal/docView/sharing/150144 — 《快速上手指南》，作者金鑫，2024-11-04 更新。  
> **注意**：`/portal/docView/sharing` 或 `/sharing/1` **无分享 ID 时正文为空**；有效链接必须带数字 ID（本仓常用 **150144**）。

---

## 1. 平台是什么

三层协同：

| 层 | 职责 | 入口 |
| --- | --- | --- |
| Web 效能 AI | 工作流/活动模板、绑任务、看执行与产物 | `https://dev.hundsun.com/ai`；内网 `http://cloudindev.hundsun.com/ai/`、`frameV2/pms` |
| 本地客户端 + dev-cli | 登录态、WS、`flow run`、产物归档到工作区 | `dev-cli login`；桌面「AI效能开放平台客户端」 |
| AI 通道 | Claude Code / Cursor / Trae 等按 Skill 执行节点 | 项目 `.claude/skills/`；活动模板填 **Skill 名**（与 `SKILL.md` 一致） |

目标：流程合规可见、协同提效、Token/耗时可度量、模板标准化（Harness 表述）。

---

## 2. 官方四步（与本文仓闭环一致）

1. **装环境**：`irm https://dev.hundsun.com/devops-ai/cli/latest/install.ps1 | iex`（内网换 `cloudindev` 同源）；含 Node/Git/Claude Code 等。macOS 本机通常已装 dev-cli，**禁止** Agent 擅自下载 Gradle/换 CLI 版本。
2. **登录 + 工作区**：`dev-cli login -u <域账号>`；工作区 = 多 Git 仓根目录；`dev-cli init` → `.dev-cli/workspace.json`；也可用客户端绑定目录。
3. **Web 建流/模板**：画布或模板；活动模板配置 execute/check（AI/人工）、产品/智能体；执行/检查 Skill 填本地 skill 名。
4. **绑任务 + 执行**：建任务选流 / 任务列表「绑定 AI 工作流」/ 自然语言让 AI 绑。

---

## 3. 执行命令（官方 + 本仓习惯）

```bash
dev-cli flow run -f <tplCode> --task <T...> --local --json   # 本仓推荐：STEP 模式在 IDE 逐节点
dev-cli flow run -f <tplCode> --story <需求号>
dev-cli flow run -f <tplCode> --bug <缺陷号>
dev-cli flow current-node --run-code <runCode> --json
dev-cli flow run-detail --run-code <runCode> --json
```

**本仓绑流（勿手猜 tpl）**：

```bash
python3 .dev-cli/scripts/bind-recommended-workflow.py T202610280612
python3 .dev-cli/scripts/bind-recommended-workflow.py --mine --apply
```

**MCP 任务事实（FND-01 等必做序）**：见 `../../../../.claude/skills/dev-workitem` — `get_task_info` → `get_task_list`（**tproduct_id 必填**）→ 按需 `get_story_info`；状态以 list 为准。

```bash
dev-cli mcp get_task_info --param '{"task_number":"T..."}'
dev-cli mcp get_task_list --param '{"task_nums":"T...","tproduct_id":"CP-S001373-6.5","page_num":1,"page_size":5}'
```

---

## 4. 节点上报（flow-executor 铁律）

activity 节点：**execute 与 check 分两次上报**，`nodeId` 原样回传。

| 阶段 | 命令要点 |
| --- | --- |
| execute 开始 | `--status RUNNING --execute RUNNING` |
| execute 结束 | `--status RUNNING --execute COMPLETED --node-output "..." --files "绝对路径,..."`（**一条命令**；CLI 先归档再报 execute） |
| check 开始 | `--status RUNNING --check RUNNING` |
| check 结束 | `--status COMPLETED --check COMPLETED --check-result SUCCESS`；check 新文件再 `report-node-output --files` |
| 无 execute 产物 | 先 `report-node-output` 拿 `no-artifacts` 再报状态 |

产物归档目录：`{work_space}/.dev-cli/client/flows/{runCode}/outputs/{nodeId}/`。

**业务上报**：`--business-type` 仅随 **`--status COMPLETED`** 且必须与 **`--business-code`** 成对；execute 阶段 RUNNING 不要带 business-type。FND-01 避免 `warning` 导致整单 PAUSED，优先 info 或省略。

**同一 nodeId 再次下发且 phase=CHECK**：只跑 check，**禁止重跑 execute**。

详文：`skills/flow-executor/SKILL.md`；业务仓为 `.claude/skills/flow-executor/SKILL.md`。命令见 `.claude/commands/flow-command.md`。

---

## 5. 人类可读命名（勿再背 FND 字母）

**对照表**：`.dev-cli/node-lexicon.json`（工作流步骤 + 节点 activityName + 效能任务类型）。

| 内部码（脚本/check 仍用） | 对人名称（前缀 aegis-） | 工程阶段 |
| --- | --- | --- |
| FND-01 | aegis-任务启动 | 任务启动 |
| FND-02 | aegis-设计准备 | 设计准备（人工 check） |
| FND-03 | aegis-分析定位 | 分析定位 |
| FND-04 | aegis-变更基线 | 变更基线 |
| FND-05 | aegis-交付归档 | 交付归档 |
| REQ-01 | aegis-需求分析 | 需求分析 |
| DEV-02 | aegis-编码实现 | 编码实现 |

**任务类型 → 绑哪条流**（与 `workflow-bind-rules.json` 一致）：

| 效能 task_type_name（示例） | 平台下拉名（已推 tplName） | 步骤 |
| --- | --- | --- |
| 开发 / 编码 | **【开发任务】AI 辅助编码全流程（5 步）** | aegis-任务启动 → aegis-分析定位 → aegis-变更基线 → aegis-编码实现 → aegis-交付归档 |
| 概要设计 / 详细设计 | **【设计任务】概要/详细设计前置准备（4 步）** | aegis-任务启动 → aegis-设计准备 → aegis-分析定位 → aegis-变更基线 |
| 需求设计 / 需求分析 | **【需求任务】需求分析与产物归档（3 步）** | aegis-任务启动 → aegis-需求分析 → aegis-交付归档 |

改名脚本：`python3 .dev-cli/scripts/apply-workflow-lexicon-to-platform.py`。WF-SDEV 等 legacyId 只在 `node-lexicon.json` 给 Agent/脚本用，**不必背**。

平台 WF-01～07 长链见 lexicon `platformCatalog`；日常开发绑 **【开发任务】…** 那条，勿绑 WF-03 长链。

---

## 6. 本仓（xbrl6.0）短流与节点账本

| 流 | tplCode | 节点链 |
| --- | --- | --- |
| WF-SDEV（开发默认） | `tpl-1793931909149` | FND-01 → FND-03 → FND-04 → DEV-02 → FND-05 |
| WF-SFND（概要/详细设计） | `tpl-1793936397720` | FND-01 → FND-02 → FND-03 → FND-04 |
| WF-SDES | `tpl-1793934204637` | FND-01 → REQ-01 → FND-05 |

- **FND-02**：检查刻意 **人工**（WF-SDEV/SDES 不含 FND-02）。
- **FND-06 已删**；勿绑 WF-01/WF-03 长链做纯开发。
- **DEV-02 改代码前**：必须 `platform-flow-bootstrap`（Hook 会拦）。
- 节点 ↔ Skill：`.dev-cli/node-template-skills.json`、`.dev-cli/node-bridge.json`。
- 平台模板契约 v3：`.dev-cli/platform-activity-overrides.json` → `patch-platform-activities.py`。

**单节点推进（用户偏好）**：一次只验收一个节点；用 `--node FND-01` 等，见 CLOSED-LOOP「单节点推进」。

```bash
python3 .dev-cli/scripts/patch-platform-activities.py --node FND-01
python3 .dev-cli/scripts/sync-all-node-skills.py --node FND-01 [--tpl tpl-...]
python3 .dev-cli/scripts/verify-fnd01-platform.py   # 仅 FND-01 契约
```

---

## 7. FND-01 已固化契约（勿回退）

- **execute**：MCP 三步 + 三文件 `context.md`、`context-missing-items.md`、**`platform-task-facts.md`**。
- **modify_version**：平台未注入 → MCP `version_info.version_no` / list 的 versionNO 回填，标注 `来源=mcp`。
- **check**：`context-output-checker`；缺 facts 或 MCP 记录不全 → **FAIL**。
- **根因教训**：WF tplJson **内嵌旧 prompt** 不会随 ACT-CUSTOM 自动升级 → 改模板后必须 `sync-all-node-skills.py`；老 run 恢复仍可能是 V1.0 快照，执行以 Skill V1.1 为准。

---

## 8. 本地 Claude 未走 `.claude` 规定（排查）

| 现象 | 根因 | 处理 |
| --- | --- | --- |
| 只交付 context 两文件、不做 MCP | 平台 `data.other` 旧 V1.0 HTML 覆盖 Skill | 已 patch：清空 `other` + executePrompt 前置 `aegis-local-preamble.md` |
| 详细设计却跑 REQ/ARC 长链 | 任务绑 **WF-01/WF-03**（`tpl-1793150680699`），非 Aegis 短流 | `bind-recommended-workflow.py T… --apply`；详细设计应 `tpl-1793936397720` |
| Claude 不读 flow-executor | `/flow-command` 文档旧（`<stepId>.json`） | 已改：`<nodeId>-execute.json` + 必先 flow-executor |
| 节点 id 复用导致串节点 | 多模板共用 activity-179317… 实例 | 以 **tplCode** 为准看 workflow.json；失败 run 新开 run |

维护命令：`patch-platform-activities.py` → `clear-activity-other-on-templates.py` → `sync-all-node-skills.py --tpl …`

## 9. 看结果

- Web：左侧「工作流」+ 任务详情 AI 工作流区。
- 本地：`.dev-cli/client/flows/<runCode>/` 步骤 JSON + `outputs/`。
- 客户端需在线才能完整回传；文档称后续服务端持久化。

---

## 10. 相关文件索引

| 文件 | 用途 |
| --- | --- |
| `.dev-cli/CLOSED-LOOP.md` | 闭环主路径、单节点表 |
| `.dev-cli/node-lexicon.json` | 人类可读名 ↔ 内部码、任务类型绑流 |
| `.dev-cli/platform-short-flows.json` | 短流 tpl 清单 |
| `.dev-cli/workflow-bind-rules.json` | 自动绑流规则 |
| `.claude/skills/flow-executor/SKILL.md` | 上报状态机 |
| `.claude/skills/context-loader/SKILL.md` | FND-01 执行 |
| `.claude/skills/context-output-checker/SKILL.md` | FND-01 检查 |
