---
disable-model-invocation: true
name: flow-executor
description: >
  --local 模式工作流执行编排器。按 STEP 循环协议执行：向平台取当前节点（currentNode），
  执行后上报节点状态，再依据上报应答的 nextNodes/hasNext 取下一节点。
  每轮只处理一个节点，流转顺序完全由平台决定。
  正确处理 activity 节点的 execute->check 双阶段执行与 manual check 的人工确认。
type: skill
author: 效能研发工具团队
version: 3.3.0
status: "stable"
responsibility: "按平台节点循环执行工作流并上报节点状态"
risk: "medium"
triggers: ["flow-executor"]
inputs: ["工作流运行上下文与当前节点"]
outputs: ["节点执行结果与流转状态"]
boundaries: ["只处理当前节点，不决定流转顺序"]
failure_codes: ["NODE_EXECUTE_FAILED", "MANUAL_CONFIRM_REQUIRED"]
gates: ["人工确认节点须等待用户确认"]
---

# Flow Executor

## 概述

在 `dev-cli flow run --local` 模式下，按 **STEP 循环协议**编排节点的本地执行：

> 平台每次只下发**一个**节点（`runModel:"STEP"`），流程流转由平台控制。
> AI 只做三件事：**取节点 → 执行节点 → 上报节点**，不持有完整节点列表，不自行编排顺序。

Claude Code 只负责执行和上报。所有数据加工（token 提取、文件落盘、history 回放）由 desktop-client 完成。

`flow run --local` 调用时会自动初始化 `workflow-records/<runCode>/` 本地存储，无需手动处理。

## 产物归档与上下文传递

### 归档约束（每个节点必须遵守）

**⛔ 顺序铁律：产物归档 → 再报终态。** 节点执行完、产物写好，**先**归档上报产物，**再**发该节点的终态上报（COMPLETED / execute COMPLETED）。
原因：终态上报的应答会立刻带回 `nextNodes`，模型看到"下一个节点"就会自然往下走，产物这步被整体跳过 —— 实测 `T202608240007-F5EB`、
`T202608240007-12B8` 两次整条流程跑完、终端总结里写着"产物：太阳.txt"，但 `report-node-output` **零调用**，平台零产物。

执行每个节点时，请保持 skill 原有的产物输出行为不变--按各 skill 自身的约定目录正常生成并写入产物文件。在此基础上，将【已生成的产物文件】复制一份到本节点独立归档目录：
`{workspacePath}/.dev-cli/client/flows/{runCode}/outputs/{nodeId}/`
（runCode、workspacePath 取自 `flow run --local --json` 返回，nodeId 为当前节点 `currentNode.nodeId` 原样值）
⚠️ 该目录下**只有 `outputs/`**：本节点的归档产物在这里，但 `metadata.json` **不在**这里
（记录在 `~/.devops/client/workflow-records/<runCode>/`，见「上下文注入」一节）。

> ✅ **推荐做法（一条命令完成"归档 + 报状态"）**：不要手写复制路径、不要指望事后想得起来。**有产物时把产物并入该节点的状态上报**：
> ```bash
> dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status COMPLETED --node-output "<执行摘要>" \
>   --files "<产物绝对路径>,<产物绝对路径>" --json
> ```
> CLI 内部**先归档上报产物、再报状态**：`--files` 会由 dev-cli/desktop-client 把文件自动复制进上述归档目录（**复制**，原文件保留）、
> 扫描上传后才发状态，因此**不可能出现"状态报完了、产物忘了报"**。展开节点（`A@2`）另加 `--origin-node-id <originNodeId>`。
> `--json` 应答里会多一个 `artifactReport` 键（`{ok,summary,failures}`）—— **`ok` 为 false 表示产物没上报成功**，命令同时以非零退出码结束。
>
> **没有产物时**：仍必须执行一次不带 `--files` 的 `dev-cli flow report-node-output --run-code <runCode> --node-id <nodeId> --json`，
> 应答 `"status": "no-artifacts"` 即"本节点确实无产物"。

注意事项：
- 仅复制实际已生成的产物文件。若本节点未产生任何文件产物，无需向归档目录写入任何内容，不要为归档而强行造文件。
- 是【复制】，不是剪切/迁移。原产物目录中的文件必须保留，不得删除或移动。
- 归档目录仅用于客户端收集产物并归档至平台，不影响 skill 原本的产物输出路径与既有逻辑。
- ⛔ **产物未归档 = 节点未完成**：只要本节点生成过文件（含 activity 节点 execute 阶段生成的文件），就必须**先**完成归档上报，再报终态；
  漏收后补代价高（需重跑节点）。**禁止**在收到 `no-artifacts` / 上传成功应答之前，把节点当作已完成并向平台推进下一个节点。

### 上下文注入（执行节点前）

1. 读取 `nodeStatuses` 收集前序上下文，**就这一条命令，照抄即可**（Git Bash）：
   ```
   cat ~/.devops/client/workflow-records/<runCode>/metadata.json
   ```
   （Windows 路径等价于 `%USERPROFILE%\.devops\client\workflow-records\<runCode>\metadata.json`。）
   - 这个文件**一定存在**（客户端每跑一个 run 都会写它）。若报"不存在"，先确认 `<runCode>` 拼对了，
     **不要**改去别处找。
   - ⛔ **不要**读工作区里的 `.dev-cli/client/flows/<runCode>/metadata.json` —— 那个目录约定**只有
     `outputs/`，从来没有 metadata.json**，读了必然报"不存在"。
     两处路径的区别记住一句话：**记录在 `~/.devops/`，产物在工作区 `.dev-cli/`**。
2. 收集所有**前序节点**的 `outputAttachments`（filename + savedPath），作为本节点输入上下文告知 AI（文件内容按类型自行读取）。
3. 若当前节点有 outputs 契约（`currentNode` 配置 / context.outputs），声明"本节点要求产出以下 outputs"。
4. 流程首轮且用户提供了输入文件（inputAttachments），同样注入其路径。
5. **变量**：计划根级 `variables`、各节点 `variables`、以及 `context.variables` 均为客户端合并结果（工作区 `workflowJson.workspace.variables` ∪ 工作流 `context.variables`，同名以后者为准）。执行 prompt / skill / activity 时直接使用这些键值；也可读 `.dev-cli/workspace.json` 核对。

## 使用方法

```
/flow-executor --flow <工作流编号> --story <需求编号>
/flow-executor --flow <工作流编号> --bug <缺陷编号>
```

## 执行工作流（STEP 循环协议）

> ⚠️ **唯一合法执行模型**：local 模式下平台每次只下发**一个**节点，流程流转由平台控制。
> AI 只做三件事：**取节点 → 执行节点 → 上报节点**；不持有完整节点列表，不自行编排顺序。

### 1. 获取当前节点

```bash
dev-cli flow run -f <工作流编号> --story <需求编号> --local --json
# 或
dev-cli flow run -f <工作流编号> --bug <缺陷编号> --local --json
```

解析返回的 JSON（以下字段位于**根级**）：
- `runCode` - 平台运行编号（RUN-xxx），所有上报必须使用此编号
- `runModel` - 运行模式：`"STEP"` 或 `"FULL"`
- `currentNode` - 本轮**唯一**要执行的节点（对象），或 `null`（见 §2 的两种形态）
- `hasNext` - 平台是否还有后续节点
- `workspacePath` - 产物归档根目录
- `resumed` - 为 `true` 表示会话中断后续跑，从 `currentNode` 继续；**不得重新开始整个流程**
- `message` - 提示信息

> ⚠️ **STEP 判定只看 `runModel === "STEP"`**，不是看有没有 `currentNode`（`currentNode` 可能因等待态为 `null`）。
> STEP 下**不返回完整 `nodes[]` 执行计划**。若非 STEP（`runModel === "FULL"`），`message` 会带
> 「告警：平台返回了完整执行计划（非 STEP 模式）」：停止自行编排、提示升级 desktop-client，**不要按 `nodes[]` 排序执行**。

### 2. STEP 循环体（每轮处理且仅处理一个节点）

```
dev-cli flow run --local --json          # 第一步：取得首个/当前 currentNode
loop:
  ① 执行 currentNode（§3.1-§3.6，本轮只执行这一个节点）
  ② 【必须执行】report-node-status --node-id <currentNode.nodeId> --status <...> --json
  ③ 按上报应答 data.status 四态分派（见下表）：
     acked    → 依 nextNodes / hasNext 推进或结束
     queued   → WS 未连接（未上报平台），停止推进，等客户端 WS 恢复后用同 nodeId 重发取 nextNodes
     timeout  → 客户端已重试 3 次仍未确认，不要无限重试，用同业务单 flow run --local 续跑确认
     rejected → 平台确定性拒绝，不要重试，按 message 修正或人工介入
```

**取节点响应（`flow run --local --json`）字段**：

| 字段 | 说明 |
|------|------|
| `runCode` | 平台运行编号（RUN-xxx），所有上报必须使用 |
| `runModel` | `"STEP"` 或 `"FULL"`。**STEP 判定只看 `runModel === "STEP"`**，不是看有没有 `currentNode` |
| `hasNext` | 平台是否还有后续节点 |
| `currentNode` | 本轮唯一要执行的节点（对象）或 `null` |
| `workspacePath` | 产物归档根目录 |
| `resumed` | `true` 表示会话中断后续跑，从 `currentNode` 继续 |
| `message` | 提示信息；非 STEP（`runModel === "FULL"`）时会带「告警：平台返回了完整执行计划（非 STEP 模式）」 |

**`currentNode` 对象结构**：`nodeId`（**执行态展开值**，如 `n1@2`）/ `nodeName` / `nodeType` / `nodeConfig` /
`phase`（`EXECUTE` | `CHECK` | `null`）/ `status`（`READY` | `MANUAL_CHECK` | `MANUAL_EXECUTE` | `WAITING`），
以及提升到**根级**的 `executionPrompt` / `skillPath` / `execute` / `check`。

#### 2.1 `currentNode === null` 的两种形态

| 形态 | 判断 | 动作 |
|------|------|------|
| **合法等待态** | `currentNode === null && hasNext === true` | 平台仍有在途流程（如全节点 RUNNING，等待用户/外部事件）。**不是流程结束**；不要自行跑节点，提示用户或稍后用同业务单 `flow run --local` 续跑确认 |
| **流程终态** | `currentNode === null && hasNext === false` | 流程已结束；不再执行任何节点 |

#### 2.2 `currentNode.status` / `currentNode.phase` 的用法

| 取值 | 含义 | 动作 |
|------|------|------|
| `status = READY` | 待执行 | 按 §3 正常执行该节点 |
| `status = MANUAL_CHECK` | 该节点处于**等待用户确认**状态（activity 的 check 人工阶段） | 走 §3.3.2 manual 流程：先用 `AskUserQuestion` 取得用户结论，再带 `--check-confirm` 凭据上报；**不要从头重跑该节点** |
| `status = MANUAL_EXECUTE` | 该节点处于**等待用户人工执行**状态（activity 的 execute 人工阶段） | 引导用户完成人工执行后再上报；**不要从头重跑该节点** |
| `status = WAITING` | 该节点**等待用户/外部输入** | 提示用户，待输入后用**同一 `nodeId`** 继续；**不要从头重跑该节点** |
| `phase = CHECK` | execute 阶段已完成，**只需处理 check 阶段** | 直接从 §3.3.2 开始，**不要重复执行 execute 阶段** |
| `phase = null` | 非 activity 节点 | 按节点类型走 §3.1 / §3.2 / §3.4 |

> `MANUAL_CHECK` / `MANUAL_EXECUTE` / `WAITING` 都表示节点**处于等待用户的状态**，续跑时回到这个状态按 §3.3 继续，
> 结论：**不要从头重跑该节点**（重复执行 execute 会覆盖已有产物、重复消耗 token）。

#### 2.3 上报应答四态分派（`report-node-status --json` 的 `data`）

```json
{ "status": "acked|queued|timeout|rejected", "success": true, "platformSuccess": true,
  "message": "...", "nextNodes": [...]|null, "hasNext": true|false|null,
  "suspended": true|false, "progress": {"currentIndex":N,"totalNodes":M}|null, "attempts": 1, "tokenUsage": {}, "claudeSessionId": "..." }
```

| `data.status` | 含义 | AI 正确动作 | 禁止 |
|---------------|------|-------------|------|
| `acked` 且 `nextNodes` 非空 | 平台已确认落库并下发了下一批就绪节点 | **逐个**作为下一轮节点执行（并行就绪节点一次给全，**逐个执行、逐个上报**），回到 ①。`nextNodes[]` 元素与 `currentNode` **同构**：根级同样带 `executionPrompt`/`skillPath`/`execute`/`check`/`phase`/`status`，按 §3.1-§3.6 同一套规则执行 | 合并 `nextNodes`、跳过或只执行其中一个 |
| `acked` 且 `suspended === true` | **业务警告挂起**（2026-10-18 新增第五态）：节点上报业务警告(warning)且下游无 ifElse/switch 分支节点，run 已被平台置 PAUSED、待办已生成，等待用户在效能平台待办中决策（继续/暂停/终止）。此时应答 `nextNodes=[]`、`hasNext=false`，**但流程并未结束** | **立即停止执行循环**：明确告知用户「流程已挂起：请在效能平台待办中处理该业务警告（选项：继续/暂停/终止）」；用户处理「继续」后，经 `dev-cli flow current-node --run-code <runCode> --json` 获取下游节点续跑 | **⛔ 禁止上报 workflow 终态**（平台 STEP 模式对 workflow 级上报本就忽略，但仍须遵守）；不要原地重试/重报；不要继续执行任何节点 |
| `acked` 且 `hasNext === false` | 上报的节点已完成，run 已终态 | 上报 workflow 终态（§4），流程结束 | — |
| `acked` 但 `nextNodes` 缺省且 `hasNext` 不为 `false` | 本次应答**未含推进信息**（`hasNext` 可能缺省/为 `null`）——**这不等于超时** | **首选** `dev-cli flow current-node --run-code <runCode> --json` 只读查询当前待执行节点（幂等、无副作用）；若 `currentNode` 为 `null` 且 `hasNext === false` 即为流程结束；仍可用**同业务单**再次 `flow run --local` 续跑作为备选 | 原地无限重试；自行猜测下一节点 |
| `queued` | WS 未连接，状态已**落盘待重连重发**（**尚未上报平台**） | 停止本轮推进，等 desktop-client WS 恢复后用**同一 `nodeId`** 重新 `report-node-status`，据应答 `nextNodes` 取下一节点 | **不要推进执行下一节点**；不要自行造节点 |
| `timeout` | 客户端已按契约用**同 msgId 重试 3 次**仍未获平台确认；状态已落盘 | 不再无限重试；用同业务单 `flow run --local` 续跑确认 | 继续无限重试；自行上报终态 |
| `rejected` | 平台**确定性拒绝**，`message` 含原因（如缺少 `checkConfirm` 凭证 / 运行实例不存在） | 按 `message` 修正后重来，或人工介入 | 重试 |

> **`hasNext === null` 不等于超时**：只有 `data.status === "timeout"` 才是**真超时**（客户端已按契约重试 3 次）。
> `acked` 且 `hasNext` 缺省/为 `null` 只表示**本次应答未含推进信息**，正确动作是**首选** `dev-cli flow current-node --run-code <runCode> --json` 只读查询当前待执行节点，
> 或用同业务单 `flow run --local` 续跑确认；而不是原地重试、更不是据此上报终态。
>
> **重试与落盘都由 desktop-client 负责**（同 msgId 重发、pending 落盘、WS 重连后批量重发），**AI 不需要自己做重试循环**。

**硬性禁止**：
- ⛔ 跳过节点：只执行平台下发的 `currentNode` / `nextNodes`，不得自行挑选或跳过
- ⛔ 未上报就执行下一个节点：每个节点必须上报并拿到应答后才继续
- ⛔ 自行推测、自行决定下一节点，或按 `sortOrder`/`branchId` 等本地信息自行重排流转顺序
- ⛔ 合并 `nextNodes` 中的多个节点，或只执行其中一个
- ⛔ 遇到 `queued` 就推进下一节点，或遇到 `rejected`/`timeout` 就盲目重试
- ⛔ **重复上报**：对已上报过 COMPLETED/FAILED 的 `nodeId` 再次发同一条终态上报（平台会把它当成下一阶段的推进，制造"同一节点反复下发"的假循环；本次事故的高频错误）
- ⛔ **local run 进行中改走客户端模式**：`--local`（本地模式）run 尚未结束、或出现 `rejected: 流程已暂停` 时，**严禁**用去掉 `--local` 的 `dev-cli flow run` 去"恢复/重开"同一业务单——那会另起一个客户端模式 run 并让原 local run 被平台暂停，正确做法是 `dev-cli flow current-node --run-code <runCode> --json` 或用**同业务单 `flow run --local`** 续跑
- ⛔ **换任务/换模板就重新选工作区**：工作区只以当前目录 `.dev-cli/workspace.json` 的绑定为准；已绑定时禁止再问用户选工作区、禁止 `dev-cli init`

> **会话中断恢复**：有**两条路径**——① `dev-cli flow current-node --run-code <runCode> --json` 只读查询当前待执行节点（幂等、无副作用，推荐）；
> ② 同流程编号 + 同业务单（story/bug/task）再次执行 `dev-cli flow run --local`，返回 `resumed:true` + 当前 `currentNode`，从该节点继续；**不得重新开始整个流程**。

### 3. 节点执行（每轮只执行 `currentNode`）

> ⚠️ **强制要求**：以下所有标注 **【必须执行】** 的 `dev-cli flow report-node-status` 上报步骤，必须严格逐条执行，不可跳过、不可合并、不可省略。漏报任一状态会导致平台节点状态不一致、工作流卡死。无论使用何种 AI 工具或模型，都必须执行每一步上报。
>
> 本节所有 `report-node-status` / `report-node-output` 命令**必须追加 `--json`**，以便读取应答中的 `nextNodes`/`hasNext` 驱动 §2 循环。
> 所有 `<nodeId>` 一律取 `currentNode.nodeId` 的**原样值**（含 `n1@2` 这类展开值），禁止本地折叠、解析或改写。

#### 3.0 业务结果上报（businessCode/businessMessage/businessType，特性3 + 三级别）

业务结果键固定为 `businessCode`（业务码）/ `businessMessage`（人类可读描述）/ `businessType`（结果级别：`info`-继续 / `warning`-警告 / `error`-业务失败），仅 prompt/skill/activity 节点可上报、**仅随节点 COMPLETED 上报且非必填**，workflow 级禁止。`businessType` 可省略（省略=info）；**大小写不敏感**（`WARNING`/`Error` 等任意大小写等价，客户端与平台自动归一为小写）。**语义只归平台**：客户端/AI 不因 businessType 改变上报状态（一律上报 COMPLETED，error/warning 由平台判定处理——error 平台置节点 FAILED、warning 有分支传递下游/无分支挂起待人工决策）。**非法值（归一后不在值域内）平台降级为 warning**；**只配了 businessCode/businessMessage 而未配置 businessType 的（历史数据场景）同样按 warning 处理**（显式配置 `info` 仍为继续执行；2026-10-16 修订，原非法值降级 info）。两条通道单次命令互斥：

【通道 A｜显式自定义】调用方（用户指令/脚本）明确给出业务结果值时，直接按值上报，不受节点 outputs 契约限制：

```bash
dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status COMPLETED --pid <PID> --business-code <调用方给定值> --business-message "<调用方给定描述>" --business-type <info|warning|error>
```

【通道 B｜提取式兜底】调用方未显式给值时，skill/prompt/activity 节点从完成回复中的 ```json fenced 代码块自动提取 `businessCode`/`businessMessage`/`businessType` 后上报（参数名同上，值取自提取结果；**无需在网页模板配置节点输出契约**——skill 或 activity 引用的 skill 在自身说明中约定输出业务结果 JSON 即生效；回复无业务 JSON 则不提取不上报；回复含多个 ```json 块时取最后一个）。skill 输出三键契约示例：

```json
{"businessCode":"404","businessMessage":"找不到回家的路了!","businessType":"warning"}
```

约束：
- `--business-message` 必须与 `--business-code` 成对（只传 message 会被 CLI 拒绝）；
- `--business-type` 必须与 `--business-code` 搭配（只传 type 会被 CLI 拒绝）；值域 info|warning|error（CLI trim+小写归一后校验，非法值拒绝）；
- 业务参数仅随 `--status COMPLETED` 上报，其他状态（RUNNING/WAITING/FAILED/SKIPPED 等）携带会被 CLI 拒绝；`BUSINESS_FAILED` 状态通道本期不对 CLI 开放，不要使用该状态上报；
- 单次命令只走一条通道；命令行已显式携带 `--business-code` 时以命令行为准，不再从回复提取；
- 未主动上报时不携带参数（平台落库三列为 NULL，下游注入由引擎恒补默认空串键，与 server 模式一致）；
- **不要因为上报了 warning/error 而改变上报状态或自行停止/重试**——平台会通过应答驱动下一步（warning 无分支挂起时应答带 `suspended:true`，按 §2.3 第五态处理）。

#### 3.1 skill 节点

3.1.1 **【必须执行】上报 RUNNING**：
```bash
dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status RUNNING --pid <PID>
```

3.1.2 **执行**：调用对应的 skill（`currentNode.skillPath` 指向的技能文件，或 `skills/<name>/SKILL.md`；业务仓为 `.claude/skills/<name>/SKILL.md`）

3.1.3 **【必须执行】归档产物 + 上报 COMPLETED/FAILED**（**一条命令**；CLI 内部先归档产物再报状态，顺序不可拆）：
```bash
# 有产物：产物并入状态上报（--files），CLI 保证"先归档、后报状态"
dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status COMPLETED --pid <PID> \
  --node-output "<执行摘要>" --files "<产物绝对路径>,..." --json
```
- 无产物：先 `dev-cli flow report-node-output --run-code <runCode> --node-id <nodeId> --json` 拿到 `"status":"no-artifacts"` 确认，再执行上面**不带 `--files`** 的状态上报。
- `--files` 由 dev-cli 把产物自动【复制一份】到归档目录 `{workspacePath}/.dev-cli/client/flows/{runCode}/outputs/{nodeId}/`（复制，非迁移，原文件保留），不要手写 `cp`。
  ⚠️ 该目录下只有 `outputs/`，**没有** `metadata.json`；查前序上下文请读 `~/.devops/client/workflow-records/<runCode>/metadata.json`。
- ⛔ **不要拆成两步**（先报状态、再单独报产物）：终态上报的应答会**立刻带回 `nextNodes`**，模型看到"下一个节点"就会推进、把产物这步整体漏掉 —— 实测 `T202608240007-F5EB`、`T202608240007-12B8` 两次执行都是这样漏收（产物只留在工作区根目录，平台零产物）。
- 应答里的 `artifactReport.ok` 必须为 `true`；为 `false`（或命令非零退出）说明产物没上平台，先按 `failures`/`summary` 补齐再推进下一节点。

#### 3.2 prompt 节点

3.2.1 **【必须执行】上报 RUNNING**：
```bash
dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status RUNNING --pid <PID>
```

3.2.2 **执行**：将 `currentNode.executionPrompt` 作为当前任务执行。若节点带 `variables`（或 `currentNode`/`context.variables`），为合并后的工作区+工作流变量，执行时直接使用这些键值。

3.2.3 **【必须执行】归档产物 + 上报 COMPLETED/FAILED**（**一条命令**，CLI 内部先归档再报状态）：
```bash
dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status COMPLETED --pid <PID> \
  --node-output "<执行摘要>" [--files "<产物绝对路径>,..."] --json
```
- 有产物带 `--files`（自动复制进归档目录，免手工 `cp`）；无产物先 `dev-cli flow report-node-output --run-code <runCode> --node-id <nodeId> --json` 拿到 `no-artifacts` 确认，再不带 `--files` 报状态。
- ⛔ 不要拆成"先报状态、再报产物"两步：终态应答会立刻带回 `nextNodes`，产物这步极易被整体跳过（实测 `T202608240007-F5EB`、`T202608240007-12B8`）。

#### 3.3 activity 节点（双阶段：execute -> check）

activity 节点分两个阶段执行，**必须严格按顺序**。上报时 **nodeId 始终使用原始节点 ID**，不添加任何后缀。

> ⛔ **上报序列硬性清单（缺任何一步 = 平台状态机停在 EXECUTE，check 上报会被当成 execute 完成，从而出现"同一节点反复下发"的假死循环）**：
> | # | 时机 | 上报 |
> |---|------|------|
> | 1 | execute 开始前 | `--status RUNNING --execute RUNNING` |
> | 2 | execute 执行完、**产物已生成** | **一条命令**：`--status RUNNING --execute COMPLETED --node-output "<execute结果>" --files "<产物路径>"`（CLI 内部先归档产物、再报 execute 完成） |
> | 3 | check 开始前（AI check）| `--status RUNNING --check RUNNING` |
> | 4 | check 出结论后 | AI check：`--status COMPLETED --check COMPLETED --check-result SUCCESS`；manual check：见 3.3.2.3 的凭证上报 |
> | 5 | check 阶段**又生成了新文件**时 | 补一次 `dev-cli flow report-node-output ... --files "<产物路径>"`（无新增产物则不必重复；execute 阶段产物已在阶段 2 归档） |
>
> ⛔ **产物归档必须在终态上报之前**（阶段 2 先归档再报 execute COMPLETED）：终态上报的应答会立刻带回
> `nextNodes`（activity 是 `phase=CHECK/MANUAL_CHECK`），模型看到"下一步"就容易把产物这步整体漏掉。
> **关键认知**：execute 与 check 是**两次独立上报**（阶段 2 与阶段 4）。**不要**把 execute 干完的产物直接当作节点 COMPLETED 一次报完——
> 平台按"一次终态上报推进一个阶段"处理，一步到位会导致 execute 阶段被跳过、check 凭证上报被误判。

> ⛔ **收到"同一 nodeId 又下发"时的正确处理（防重复上报 / 防重跑）**：
> 上报应答 `nextNodes` 里出现**本次刚上报过的同一个 nodeId**，且 `phase === "CHECK"` / `status === "MANUAL_CHECK"` 时——
> 那是平台在说「execute 阶段已收妥，**现在只差 check 阶段**」，**属于正常推进，不是要你重跑节点**。
> 此时只做该节点**尚未完成的那一个阶段**（这里是按 3.3.2 做 check），并且：
> - ⛔ 禁止重报**任何**已上报过 COMPLETED 的节点（包括本流程的前序节点）；
> - ⛔ 禁止重跑该 activity 节点的 execute 阶段（不要再次调用 `execute.skill`、不要重新生成产物）；
> - ⛔ 禁止因为"节点还在列表里"就从头执行整条流程；前序节点已完成，一律不动。

**3.3.1 Phase 1 - execute（AI 执行阶段）**：

3.3.1.1 检查 `node.execute` 字段：
   - `execute.type == "manual"` -> 跳过 execute，直接进入 3.3.2
   - `execute.type == "AI"` -> 继续执行

3.3.1.2 **【必须执行】上报 RUNNING**（带 execute 子状态，按 WS 协议 §5.6 格式）：
```bash
dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status RUNNING --pid <PID> --execute RUNNING --json
```

3.3.1.3 **执行**：调用 `execute.skill` 指定的 skill；遵守节点 `other` / `inputDesc` / `outputDesc`（若有）；使用节点 `variables`（合并后的工作区+工作流变量）以及 `flowInputs`/`flowOutputs`（若有）作为上下文。将结果收集为 execute 输出

3.3.1.4 **【必须执行】归档 execute 阶段产物 + 上报 execute 完成**（**一条命令**；status 仍为 RUNNING，execute=COMPLETED）：
```bash
dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status RUNNING --pid <PID> \
  --execute COMPLETED --node-output "<execute结果>" --files "<产物绝对路径>,..." --json
```
- `--files` 让 CLI **先归档上报产物、再报 execute 完成**：execute 阶段生成的文件（本节点最常见的产物来源）必须在这一步归档。
- 无产物则先 `dev-cli flow report-node-output ... --json` 拿 `no-artifacts` 确认，再执行上面**不带 `--files`** 的上报。
- ⛔ **不要拆成"先报 execute 完成、再补产物"**：`--execute COMPLETED` 的应答会立刻把同一节点以 `phase=CHECK/MANUAL_CHECK` 下发，模型会马上转去处理人工确认，产物这步就被跳过了（实测 `T202608240007-F5EB`、`T202608240007-12B8` 两次漏收）。
- 拿到 `acked` 后才进入 check 阶段；若应答把**同一 nodeId 以 `phase=CHECK`/`status=MANUAL_CHECK` 下发**，按上方「同一 nodeId 又下发」规则处理，**不要重跑 execute**。
- execute 阶段产物**已在此归档**，check 阶段（3.3.2）不要重复上报。

**3.3.2 Phase 2 - check（验证阶段）**：

3.3.2.1 检查 `node.check` 字段，按 `check.type` 分支：

   **check.type == "AI"** -> 自动验证：
   3.3.2.2 **【必须执行】上报 check 开始**（仅上报 check 子状态，execute 已在 3.3.1 上报完毕，禁止再次混合上报）：
      ```bash
      dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status RUNNING --pid <PID> --check RUNNING --json
      ```
   3.3.2.3 基于 execute 阶段输出执行 AI 验证
   3.3.2.4 **【必须执行】上报节点整体完成**（check 终态，仅上报 check，不重复上报 execute）：
      ```bash
      dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status COMPLETED --pid <PID> --check COMPLETED --check-result SUCCESS --json
      ```

   3.3.2.5 产物归档（**execute 阶段产物已在 3.3.1.4 归档，此处不重复**）：仅当 check 阶段**又生成了新文件**时才补一次
      ```bash
      dev-cli flow report-node-output --run-code <runCode> --node-id <nodeId> --files "<产物绝对路径>,..." --json
      ```
      无新增产物时无需再报（重复调用只会返回 `no-artifacts`）。

   **check.type == "manual"** -> **会话内人工确认（必须先确认，再上报；execute 阶段已于 3.3.1 上报完毕）**：
   3.3.2.2 **【先确认】用 `AskUserQuestion` 向用户展示检查项**（节点名 `currentNode.nodeName`、`check.url`、检查内容/判据），等待用户给出「通过 / 驳回 / 暂停」结论。
      **在用户给出结论之前，禁止调用 `report-node-status`** —— 平台有 F1 防线，裸上报（无 `--check-confirm` 凭证）会被拒绝。
      > 「暂停」是人工节点三选项决策（对接手册 §2.3）。用户选「暂停」时**必须**同时问出暂停理由（`--check-comment` 必填），不能沿用"通过/驳回"的空意见。
      > 「暂停」仅对**三选项适用节点**生效：若平台回 `rejected` + 「该节点不支持三选项决策」，如实转达用户，并请其在通过/驳回中重新选择（**不要**默默改报通过）。
   3.3.2.3 **【拿到结论后必须执行】带凭证上报**（凭证参数：`--check-confirm APPROVED|REJECTED|PAUSE`、`--check-confirmed-by <当前登录用户>`；REJECTED 与 PAUSE 时 `--check-comment <说明>` 必填）：
      - 用户「通过」→
        ```bash
        dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status COMPLETED --check COMPLETED --check-result SUCCESS --check-confirm APPROVED --check-confirmed-by <当前登录用户> [--check-comment "<说明>"] --json
        ```
      - 用户「驳回」→ 上报 FAILED 并附原因（平台据此决定后续行为）：
        ```bash
        dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status FAILED --error-msg "<驳回原因>" --check-confirm REJECTED --check-confirmed-by <当前登录用户> --check-comment "<驳回原因>" --json
        ```
      - 用户「暂停」→ 节点维持等待态、不推进也不失败，由平台把 run 置为 PAUSED（恢复由平台侧【继续】触发，**不由本地续跑**）：
        ```bash
        dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status WAITING --check RUNNING --check-confirm PAUSE --check-confirmed-by <当前登录用户> --check-comment "<暂停理由>" --json
        ```
        上报后**停止推进**，转告用户「已暂停，恢复请在效能平台流程详情页点【继续】」。
        > 注意区分：这是"用户决策暂停"，与 §3.3.2.5 末尾"用户长时间未响应、AI 让出会话"的辅助手段（`--status WAITING --check RUNNING` 且**不带** `--check-confirm`）不是一回事，不要混用。
      - 若应答仍把**同一 nodeId 以 `phase=CHECK`/`status=MANUAL_CHECK` 下发**：说明本次上报只推进了 execute 阶段，**继续按 3.3.2.2 取人工结论 + 3.3.2.3 带凭证上报**即可；
        **不要**重报前序节点、**不要**重跑 execute、**不要**把同一条命令原样重发（原样重发会拿到 `hasNext=false` 之类的"假完成"，掩盖真实阶段）。
   3.3.2.4 产物归档（**execute 阶段产物已在 3.3.1.4 归档，此处不重复**）：仅当 check 阶段**又生成了新文件**时才补一次
      ```bash
      dev-cli flow report-node-output --run-code <runCode> --node-id <nodeId> --files "<产物绝对路径>,..." --json
      ```
   3.3.2.5 上报后按 §2.3 读取应答 `data.status` / `nextNodes` / `hasNext` 决定下一步。
      - **若平台回 `rejected`**（如缺少 `checkConfirm` 凭证、凭证不匹配、运行实例不存在、**或者 `message` 含「流程已暂停，请先恢复执行后再处理人工节点」**）：`message` 会带拒绝原因。
        AI 应**据此补齐/修正后重来**（凭证类：重新 `AskUserQuestion` 取得结论并带齐 `--check-confirm`/`--check-confirmed-by`，REJECTED 与 PAUSE 时补 `--check-comment`）；
        **「流程已暂停」无法靠重试解决** —— 该业务单的运行实例已被停止/被其它端接管，应停止上报并告知用户用 `dev-cli flow current-node --run-code <runCode> --json` 或用同业务单 `flow run --local` 续跑确认，**严禁改走客户端模式（去掉 `--local`）重开**。
      - 用户长时间未响应、需要让出会话时，才可用 `--status WAITING --check RUNNING` 上报暂停并停止本轮（辅助手段，非常规路径）。

#### 3.4 条件节点（ifElse / switch）— AI 判断分支

ifElse / switch 是"判断分支"节点，不是执行型节点：本地由 AI 依据 `evaluationTarget` 与 `branches[]`（label/condition/isDefault）判断走哪个分支端口，把选中分支 `branch-N` 上报平台，由平台选边推进下游。**本地不推进下一节点、不执行未命中支路。**

3.4.1 **【必须执行】上报 RUNNING**：
```bash
dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status RUNNING
```

3.4.2 **判断**：结合上游上下文与 `node.evaluationTarget`、`node.branches`，只选一个分支。所有显式条件都不满足时选 `isDefault=true` 分支。

3.4.3 **【必须执行】上报 COMPLETED（带 selectedBranch）**（本节点如产生文件，同一条命令带 `--files`，CLI 内部先归档再报状态）：
```bash
dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status COMPLETED \
  --selected-branch branch-N --node-output "<判断摘要>" [--files "<产物绝对路径>,..."] --json
```
- 无法归类且无 `isDefault=true` 兜底分支 → 上报 FAILED（`--error-msg` 说明原因），**不要替平台选 branch-0**。

#### 3.5 并行就绪节点（`nextNodes` 多个）— 逐个执行、逐个上报

平台一轮可能返回多个就绪节点（`nextNodes` 为数组，即 fan-out 并行分支）。此时**按数组顺序逐个执行、逐个上报**：
- 每个节点独立执行（规则同 §3.1-§3.4），完成后立即 `report-node-status`（+ `report-node-output`，如有产物），归档目录按各自 `nodeId` 隔离。
- 每个节点的上报应答同样按 §2.3 四态分派处理：可能继续给出各自的 `nextNodes`，继续循环。
- **不要自行合并、跳过或只挑一个执行**；分支链路与汇合（join）节点由平台通过 `nextNodes` 决定，本地不推断。

> STEP 模式下平台是唯一的流转决策方，AI 不再依据 `branchId` 自行派生子代理或编排并发。

#### 3.6 展开 nodeId（循环 / 重执行）— 原样回传，当作新节点执行

循环重入（如 `A@2`）与指定节点重执行（如 `n1~1`）下发的 `nodeId` 是**展开值**。对这类节点：
- `currentNode.nodeId` 一律**原样回传**给 `report-node-status` / `report-node-output`，**禁止本地折叠、解析或改写**（去掉 `@迭代/~次数` 后缀会挂错模板节点）。
- 一律**当作一个新节点执行**：本地归档目录按收到的 `nodeId` 隔离（`outputs/{nodeId}/`），不与首轮记录混淆。
- 文件类上报 `report-node-output` 需要源模板 ID 时，**只取节点自带的 `originNodeId` 字段**：`--origin-node-id <originNodeId>`；节点未携带该字段时**不要猜测、不要剥后缀**，如需指定请由平台补齐。示例：
```bash
dev-cli flow report-node-output --run-code <runCode> --node-id A@2 --origin-node-id A --json
```

### 4. 工作流终态上报（`hasNext=false` 时必须执行）

> ⚠️ **仅当**上报应答 `data.status === "acked"` 且 `hasNext === false`（§2.3）时，才上报 workflow 终态，不可省略，否则平台工作流永不结束。
> `data.status === "queued"`（WS 未连接，未上报平台）、`timeout`（已重试 3 次）或 `acked` 但 `nextNodes` 缺省/`hasNext` 为 `null`（本次应答未含推进信息）时，
> **均不得**据此上报终态：`queued` 等 WS 恢复后由客户端同 msgId 重发，其余**首选** `flow current-node` 只读查询、或用同业务单 `flow run --local` 续跑确认。
>
> ⛔ **例外（2026-10-18 业务警告挂起）**：应答 `suspended === true`（§2.3 第五态）时**同样禁止上报 workflow 终态**——
> 此时 run 处于业务警告挂起（PAUSED）而非结束，`hasNext=false` 只表示挂起期间无下游节点可派发；
> 正确动作是停止执行循环并引导用户去效能平台待办处理（继续/暂停/终止）。

**⛔ 产物自检（客户端自动做，你只读结果）**：

自检由客户端在上报 workflow 终态时**自动执行**；不通过就**不会**把终态转给平台。

| 应答 | 含义 | 你要做的 |
|------|------|---------|
| `status !== "artifact-check-failed"` | 自检通过，终态已上报平台 | 流程结束，**无需任何动作** |
| `status === "artifact-check-failed"` | 自检未通过，**终态未上报平台** | 对 `artifactSelfCheck.missing` 与 `artifactSelfCheck.failed` 里的**每个节点**各跑一次 `dev-cli flow report-node-output --run-code <runCode> --node-id <nodeId> --json`（该节点确有产物时加 `--files "<路径>"`），再**重新**上报 workflow 终态 |

- **不要**去读 `metadata.json`，也**不要**自己写脚本统计产物 —— 自检结论已在应答里。
- 补跑得到 `"status":"no-artifacts"` 属**正常结果**：**不要**重试、**不要**当成失败、也**不要**再补第二次。
- `missing` 里的节点是**从未上报过产物**的（控制类节点如 `ifelse` 也算），补一次即可。

> 实测两次整条流程跑完但平台零产物（`T202608240007-F5EB`、`T202608240007-12B8`）：AI 把产物写在工作区根目录，
> 从未调用 `report-node-output`，却在终端总结里写了"产物：太阳.txt"。**自检不通过就不要报终态**，先补齐产物上报。

```bash
dev-cli flow report-node-status --run-code <runCode> --node-id workflow --status <COMPLETED|FAILED> --pid <PID>
```

> 节点级失败但平台仍返回 `hasNext=true` 时，按平台下发的异常分支执行，不要在此上报终态。
> desktop-client 收到终态上报后完成 index.json 终态更新。

## 错误处理

| 场景 | 处理 |
|------|------|
| NODE_STATUS 上报失败 | dev-cli 自动重试（ApiClient 处理），仍失败则记录但不阻断执行 |
| 节点执行失败 | 上报 FAILED，再按 §2.3 读取应答：`acked`+`nextNodes` 非空则按平台下发的异常分支继续，`acked`+`hasNext=false` 时上报 workflow FAILED 终态 |
| activity execute 阶段失败 | 不再执行 check 阶段，直接上报 activity 节点整体 FAILED |
| activity check 阶段失败 | 上报 FAILED |
| activity check = manual | **先** `AskUserQuestion` 人工确认「通过 / 驳回 / 暂停」，拿到结论后带 `--check-confirm APPROVED\|REJECTED\|PAUSE` 上报（REJECTED 与 PAUSE 需 `--check-comment`）；确认前禁止上报。PAUSE 仅三选项适用节点生效，不支持时平台回 `rejected` |
| 上报应答 `data.status = queued` | WS 未连接、状态已落盘（**未上报平台**）：**不要推进执行下一节点**；等 WS 恢复后用同 `nodeId` 重新 `report-node-status` 取 `nextNodes` |
| 上报应答 `data.status = timeout` | 客户端已用同 msgId 重试 3 次仍未确认：**不要无限重试**；用同业务单 `flow run --local` 续跑确认 |
| 上报应答 `data.status = rejected` | 平台确定性拒绝：**不要重试**；按 `message`（缺 `checkConfirm` 凭证 / 运行实例不存在等）修正后重来或人工介入 |
| 上报应答 `acked` 但 `nextNodes` 缺省、`hasNext` 不为 `false` | 本次应答未含推进信息（**非超时**）：**首选** `dev-cli flow current-node --run-code <runCode> --json` 只读查询，或用同业务单 `flow run --local` 续跑确认；不要原地重试、不要自行猜下一节点 |
| PID 自动检测失败 | 使用 `0` 作为 PID，desktop-client 扫描 sessions 按 cwd fallback 定位 transcript |

## 注意事项

1. **节点状态上报必须执行**：每个 `report-node-status` 上报步骤（RUNNING/COMPLETED/FAILED/WAITING/execute/check 子状态/workflow 终态）都是**必须执行**的步骤，不可跳过、不可省略、不可遗忘。漏报会导致平台节点状态不一致、工作流卡死或永不结束。无论使用何种 AI 工具或模型，都必须严格逐条执行每一步上报。
2. **runCode 一致性**：必须使用 `flow run --local` 返回的平台 `runCode`（RUN-xxx），不可自行生成
3. **PID 自动检测**：`dev-cli mcp serve` 启动时自动注入 `DEV_CLI_CLAUDE_PID` 环境变量（`process.ppid`），`report-node-status` 自动使用正确的 Claude Code PID，**无需手动传 `--pid`**，也**禁止使用 `echo $$`**
4. **不重复上报**：同一节点只上报一次 RUNNING 和一次终态（重发由 desktop-client 按同 msgId 负责，`queued`/`timeout` 场景不要 AI 自行重试）
5. **等待上报完成**：`dev-cli` 命令是同步的，自动完成 HTTP 请求
6. **activity 节点上报**：execute 和 check 阶段都使用原始 nodeId 上报，不添加 `-execute`/`-check` 后缀
7. **manual check 先确认后上报**：遇到 `check.type=manual`（或续跑时 `currentNode.status = MANUAL_CHECK`）必须先用 `AskUserQuestion` 取得用户结论，再带 `--check-confirm` 凭证上报（通过→COMPLETED，驳回→FAILED+原因，暂停→WAITING+`--check-confirm PAUSE`+理由，节点不失败也不推进）；确认前禁止上报（平台 F1 防线会拒绝裸上报）。平台若回 `rejected` + 原因，据此补齐凭证后重来，**不要盲目重试**
8. **events.jsonl 自动生成**：desktop-client 在每个节点完成时按行增量追加 session transcript（同一 transcript 不会重复落盘），无需手动处理。
   注意：CLI local 模式的 `events.jsonl` 只是"节点完成时的快照"，**不是完整对话**；平台查历史（HISTORY）时客户端会对这类 run 直接返回空并提示"当前运行记录为 CLI（local）模式执行，查看会话详情请在原始 AI 客户端中打开"——这是有意的，不要据此认为消息丢了、更不要试图补写 events.jsonl。
9. **节点产物上报必须执行，且与状态上报合并成一条命令**：有产物时用 `report-node-status ... --status COMPLETED --files "<产物路径>"`（activity execute 阶段同理：`--status RUNNING --execute COMPLETED --files ...`）—— CLI 内部**先归档上报产物、再报状态**，从机制上消除"状态报完了、产物忘了报"。**不要**拆成"先报状态、再单独报产物"两步：终态应答会立刻带回 `nextNodes`，模型会直接推进，产物这步极易被整体跳过（实测 `T202608240007-F5EB`、`T202608240007-12B8` 两次漏收：文件只留在工作区根目录，平台零产物）。无产物的节点仍需单独跑一次 `report-node-output` 拿 `no-artifacts` 作证据；客户端会把它记进 `nodeStatuses/{nodeId}.artifactReport`，收尾**读该字段**核对、读得到即不必重跑（补报得到 `no-artifacts` 属正常结果，勿当异常重试）；上报 workflow 终态前必须过一遍 §4 的产物自检表，`artifactReport.ok=false` 时不得推进。
10. **STEP 循环不可自流转**：local 模式下平台每次只下发一个节点，必须严格遵守"取节点 → 执行 → 上报 → 按 `data.status` 四态分派"循环；禁止跳过节点、禁止未上报就执行下一节点、禁止自行推测或重排流转顺序。`data.status=queued` 时状态未上报平台，**不要推进下一节点**；`data.status=timeout`/`rejected` 不要无限重试；`acked` 但 `nextNodes` 缺省且 `hasNext` 不为 `false` 时**首选** `flow current-node` 只读查询（或用同业务单 `flow run --local` 续跑确认，**不是超时**）。
11. **续跑从当前节点继续**：会话中断后可走两条路径——① `dev-cli flow current-node --run-code <runCode> --json` 只读查询当前待执行节点（推荐，幂等无副作用）；② 用同流程编号 + 同业务单再次 `flow run --local`，返回 `resumed:true` + `currentNode`，从该节点继续。**不得重新开始整个流程**。`currentNode === null && hasNext === true` 属合法等待态（如全节点 RUNNING），**不是流程结束**；`currentNode === null && hasNext === false` 才是流程终态。
12. **等待态节点不重跑**：`currentNode.status` 为 `MANUAL_CHECK`/`MANUAL_EXECUTE`/`WAITING` 时，节点处于等待用户的状态，按 §3.3 继续处理即可，**禁止从头重跑该节点**；`currentNode.phase === "CHECK"` 表示 execute 已完成，只处理 check 阶段。
