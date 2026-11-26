---
disable-model-invocation: true
name: dev-cli
type: "skill"
version: "1.0.0"
status: "stable"
responsibility: "按能力域提供研发效能平台的统一入口"
risk: "medium"
triggers: ["dev-cli"]
inputs: ["能力域与操作参数"]
outputs: ["工作流、工作待办、工作区与 MCP 调用结果"]
boundaries: ["只做平台能力路由与调用，不承载业务实现"]
failure_codes: ["MCP_UNAVAILABLE", "INVALID_ARGUMENT"]
gates: ["按正文已有前置条件与授权执行"]
description: >
  研发效能平台统一入口（dev-cli 技能包），按能力域组织，支持 CLI 与 MCP 双模式。
  ① 工作流：查询可用工作流、执行工作流（本地 local / 客户端两种模式）；
  ② 工作待办：任务通知的查询与处理（通过 / 驳回 / 关闭 / 标记）；
  ③ 工作区：创建、查询列表、资产同步、初始化绑定；
  ④ MCP 调用：按领域访问效能平台能力 —— 产品管理(product)、需求管理(story)、
     Version管理(version)、项目管理(project)、任务管理(task)、测试管理(test)、
     缺陷管理(bug)、流水线管理(pipeline)、环境管理(env)、软件资产(asset)、
     效能洞察(insight)、其他(other)。
  已安装 dev-cli 时走 CLI 子命令；未安装时按 references/mcp-domains.md 的
  领域→MCP 工具映射，经 效能提供MCP服务 访问。
---

# /dev-cli - 研发效能命令行工具

dev-cli 是效能平台的统一入口：**CLI 模式**下所有命令通过 `dev-cli <子命令>` 调用，AI 调用时始终加 `--json` 获取结构化输出；**MCP 模式**（未安装 dev-cli）下按领域路由到 MCP 工具，见「双模式路由」。

## 路由优先级（重要）

**`/dev-cli`** **是所有效能操作的统一入口**：已安装 dev-cli 时优先走 CLI 子命令；未安装时按「双模式路由」走 MCP 领域工具，不再回退到其他 skill。

当用户提出以下任意操作时，按下表路由：

| 操作类型     | 关键词语                                               | CLI 模式（已装 dev-cli）                                                                                                                                            | MCP 模式（未装 dev-cli）                                 |
| -------- | -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| 需求/Story | "需求"、"story"、"查看需求"、"需求详情"                         | `dev-cli mcp get_story_info(需求详情）/ dev-cli mcp get_story_list(需求列表）`                                                                                          | `get_story_list（需求列表）` / `get_story_info`（需求详情）    |
| 缺陷/Bug   | "缺陷"、"bug"、"查看缺陷"、"缺陷详情"                           | `dev-cli mcp get_bug_info(缺陷详情）/ dev-cli mcp get_bug_list(缺陷列表）`                                                                                              | `get_bug_list` （缺陷列表）/ `get_bug_info`（缺陷详情）        |
| 任务/Task  | "任务"、"task"、"查看任务"、"任务详情"、"T开头编号"                  | `dev-cli mcp get_task_info(任务详情）/ dev-cli mcp get_task_list(任务列表）`                                                                                            | `get_task_list（任务列表）` / `get_task_info`（任务详情）      |
| 待办/Todo  | "待办"、"todo"、"工作项"                                  | `dev-cli ai-work items`                                                                                                                                       | ❌ 无对应 MCP 工具                                       |
| 通知       | "通知"、"notification"、"notice"、"处理待办"、"处理通知"、"通过/驳回" | `dev-cli ai-work notice [--deal pass\|fail] --no <编号>`                                                                                                        | ❌ 无对应 MCP 工具                                       |
| 工作流绑定    | “绑定工作流”、"工作流绑定"                                    | `dev-cli ai-work items --add --task T001 --tpl-code tpl-1`                                                                                                    | `bind_ai_flow`（绑定任务与 AI 工作流）                       |
| 工作流执行    | "执行工作流"、"运行工作流"、"flow"                             | `dev-cli flow run -f <工作流编号>` + `/flow-executor`                                                                                                              | ❌ 无对应 MCP 工具                                       |
| 工作流查询    | "查看工作流"、"可用工作流"、"工作流列表"                            | `dev-cli flow list [-p <产品编号>]`                                                                                                                               | `get_product_flow_list`（产品工作流） |
| 工作流运行详情  | "运行详情"、"执行详情"、"执行记录"、"节点执行记录"、"run-detail"        | `dev-cli flow run-detail --run-code <runCode> [--json]`                                                                                                        | ❌ 无对应 MCP 工具                                       |
| 工作区管理    | "工作区"、"workspace"、"绑定"、"初始化"                       | `dev-cli init` / `dev-cli workspace list`                                                                                                                     | ❌ 无对应 MCP 工具                                       |
| 登录认证     | "登录"、"login"、"登出"、"logout"                         | `dev-cli login` / `dev-cli logout`                                                                                                                            | ❌ 无对应 MCP 工具                                       |
| 其他领域数据查询 | "mcp"、"调用接口"                                       | `dev-cli mcp <接口名> -h --json`（查入参inputSchema）+ `dev-cli mcp <接口名> --param '<JSON>'`（调用）；接口名从 [references/mcp-domains.md](references/mcp-domains.md) 映射表取，**不要跑** **`mcp list`** | 按名直接调用对应工具（映射表未命中时经 `call_tool` 兜底探测），覆盖 12 领域全部工具 |

<br />

**匹配规则**：

1. 识别用户意图 -> 按上表映射到对应模式的命令/工具
2. 确认前置条件（CLI 模式：已登录、已 init；MCP 模式：见下方「双模式路由」）
3. 执行命令（CLI 模式加 `--json`）
4. 上表标注 ❌ 的能力在对应模式下**不可用**，须如实告知用户，不得伪造或静默失败

***

## 双模式路由

### 模式判定

```
Step 1  探测：dev-cli --version（或 dev-cli -V）
        成功（exit 0）          -> CLI 模式
Step 2  失败（命令不存在/非 0） -> MCP 模式
Step 3  判定结果在本次会话内缓存，不重复探测；用户显式指定"用 MCP"时可跳过探测
```

> CLI 模式仍要求 desktop-client 在线（`dev-cli login -u <账号>` 可拉起），这是 CLI 模式的**运行时**前置，与模式判定无关。
> MCP 模式**不需要 dev-cli**，也不需要 desktop-client。

### 降级边界（必须显式声明）

MCP 模式下以下能力**不可用**，技能应直接告知用户并建议安装 dev-cli，**不得伪造、不得静默失败**：

- 工作流执行（本地编排依赖 desktop-client 的 WS 与产物归档）；
- 工作待办 / 通知的查询与处理（无对应 MCP 工具）；
- 工作区绑定与初始化（依赖本地 `.dev-cli/workspace.json`）。

### MCP 模式执行步骤

1. 按用户语义命中领域（别名见 [references/mcp-domains.md](references/mcp-domains.md) 第 1 节）；
2. 用中文描述把意图匹配到工具名（映射表见 references 第 2 节），**直接调用该工具**，参数 key 与工具自身入参定义完全一致，原样透传、不做中英文映射；
3. 映射表检索不到时走兜底探测：`list_tool_catalog(keyword?)` 探测候选 → `get_tool_schema(name)` 取 `inputSchema`（`name` 必须来自上一步目录）→ `call_tool(name, arguments)` 执行；
4. 写操作先展示「工具名 + 完整参数」并取得用户同意（清单见 [references/mcp-domains.md](references/mcp-domains.md) 第 4 节）。

### 领域 → 工具映射

12 个业务领域 + 默认空间的完整映射见 [references/mcp-domains.md](references/mcp-domains.md)（含领域别名表、带中文描述的工具方法清单、映射表未命中时的兜底探测）。

***

## 子命令详解

### 工作项（通知/任务）

| 命令                                                                                             | 说明                                                                            |
| ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `dev-cli ai-work notice`                                                                       | 查看当前工作区的通知列表                                                                  |
| `dev-cli ai-work notice --workspace-no <WS编号>`                                                 | 查看指定工作区的通知列表                                                                  |
| `dev-cli ai-work notice --workspace-no all`                                                    | 查看全部工作区的通知（详见下文 workspaceNo 使用规则）                                             |
| `dev-cli ai-work notice --biz-type <REQUIREMENT\|DEFECT>`                                      | 按业务类型过滤通知列表（可配合 `--page-no`/`--page-size` 分页）                                 |
| `dev-cli ai-work notice --show --no <通知编号>`                                                    | 查看指定通知详情                                                                      |
| `dev-cli ai-work notice --deal pass --no <通知编号>`                                               | 通过通知（完成/FINISH）                                                               |
| `dev-cli ai-work notice --deal fail --no <通知编号> --reason <原因>`                                 | 驳回通知（REJECT）                                                                  |
| `dev-cli ai-work notice --close --no <通知编号> [--remark <备注>]`                                   | 关闭通知（CLOSE，不推进工作流流转）                                                          |
| `dev-cli ai-work notice --mark --no <通知编号>`                                                    | 标记为已处理（MARK\_PROCESSED，不推进工作流流转）                                              |
| `dev-cli ai-work items`                                                                        | 查看全部工作项（任务；统一 BIZ 通道，bizType 不传查全部，不传 workspaceNo、无需 init）                    |
| `dev-cli ai-work items --task`                                                                 | 查询已绑定工作流任务列表（bizType=TASK）                                                    |
| `dev-cli ai-work items --task <任务编号>`                                                          | 查看已绑定工作流的任务详情                                                                 |
| `dev-cli ai-work items --status <PENDING\|RUNNING\|PAUSED\|COMPLETED\|FAILED> --keyword <关键词>` | 按工作流运行状态/关键字过滤工作项（任务）列表（可配合 `--page-no`/`--page-size` 分页）                     |
| `dev-cli ai-work items --owner-id-list <域账号,逗号分隔> --product-no-list <产品编号,逗号分隔>`               | 按负责人/产品筛选列表                                                                   |
| `dev-cli ai-work items --add --task T001 --tpl-code tpl-1`                                     | 添加任务并绑定工作流模板（task 只绑一个，重复先解绑再绑）                                               |
| `dev-cli ai-work items --add --task T001 --product-no P-001`                                   | 添加任务并记录产品编号快照（`--product-no` 仅任务生效；`--tpl-code`/`--product-no` 仅 `--add` 时可用） |

<br />

### 工作流执行

**⚠️ 触发工作流前确认执行模式**：优先使用 `AskUserQuestion` 询问用户选择执行模式。**若用户未明确指定执行模式，默认使用 local（本地）模式**，即通过 `/flow-executor` 在当前会话中逐节点执行。

**⛔ 工作区解析前置步骤（执行任何** **`flow run`** **/** **`/flow-executor`** **之前必须先做，不得跳过、不得颠倒顺序）**：

1. **先读当前目录（含逐级向上）的工作区绑定**：
   ```bash
   cat .dev-cli/workspace.json 2>/dev/null || echo "当前目录未绑定工作区"
   ```
   （也可用 `dev-cli status --json` 查看客户端侧的工作区绑定列表，二者取其一即可。）
2. **读到** **`workspaceId`** **即视为已绑定 → 直接沿用该绑定**，`flow run` 会自动识别（无需 `--workspace-no`，也不要覆盖）。
   - **禁止**因此在 `AskUserQuestion` 里再让用户"选择要使用的工作区"；
   - **禁止**执行 `dev-cli init`；
   - **禁止**先跑 `dev-cli workspace list` 让用户挑。
3. **只有确认读不到** **`.dev-cli/workspace.json`（该目录确实未绑定）时**，才允许走：`dev-cli workspace list` → `AskUserQuestion` 让用户选 → `dev-cli init <WS编号>`。
4. **任务绑定的工作流模板与"当前目录是否绑定工作区"无关**：工作项详情里的 `boundTemplates[].tplCode` 只是"该任务该跑哪条流程"，**换任务/换模板都不构成重新询问工作区的理由**。工作区只以**当前目录的绑定**为准（本文件第 7 条执行原则：禁止自主切换工作区）。

| 命令                                                                                           | 说明                                                                                                      |
| -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `dev-cli flow list [-p <产品编号>]`                                                              | 查询当前工作区可用工作流列表                                                                                          |
| `dev-cli flow run -f <工作流编号> --story <需求编号>`                                                 | 执行工作流（客户端模式，desktop-client 后台逐节点执行）                                                                     |
| `dev-cli flow run -f <工作流编号> --story <需求编号> --local --json`                                  | 执行工作流（local 模式，平台逐节点下发，AI 按 STEP 循环协议执行并上报）                                                             |
| `dev-cli flow run -f <工作流编号> --bug <缺陷编号> [--local]`                                         | 执行缺陷工作流                                                                                                 |
| `dev-cli flow run -f <工作流编号> --task <任务编号> [--local]`                                        | 执行任务工作流（与 --story/--bug 三选一，taskNo 优先级高于 storyNo）                                                       |
| `dev-cli flow current-node --run-code <runCode> --json`                                      | 查询 local 工作流当前待执行节点（会话恢复用，**幂等只读**、无副作用）                                                                |
| `dev-cli flow current-node -f <工作流编号> --story <需求编号> --json`                                 | 按业务单反查最新进行中 local run 的当前待执行节点（task 优先于 story；`--bug` 入口即拒）                                             |
| `dev-cli flow report-node-output --run-code <runCode> --node-id <节点ID> [--files "<路径>,..."]` | 【local 模式必须步骤】上报节点产物；`--files` 由客户端把产物**复制**进归档目录后再上报（推荐，免手工 cp）                                        |
| `dev-cli flow report-node-status ... [--force] [--files "<路径>,..."]`                         | 【local 模式必须步骤】上报节点状态；`--files` 让本命令**先归档上报产物、再报状态**（推荐：产物与状态一条命令完成，避免漏收）；`--force` 仅用于显式绕过"重复终态上报"客户端守卫 |
| `dev-cli flow run-detail --run-code <runCode> [--json]`                                        | 查询**运行详情**（运行概览 + 节点执行记录表，**只读**）；`--json` 输出原始 `data`。**问"这次跑得怎么样/跑到哪个节点/为什么卡住"时用它**——不要用 `flow list`（那是工作流**模板**列表，不是某次运行记录） |

> **`flow run-detail` 口径**（v1 新增，只读）：
> - 只有 `--run-code <runCode>` 一个入参（工作区由 run 自身决定，**不接受** `--workspace-no`）；固定访问运行详情接口，**不提供**路径/方法/请求体等自由入参，不得当作任意接口访问入口。
> - 经**桌面客户端**以已登录态转发（CLI 不直接持有平台凭证）；若报 `HTTP 404`，说明当前客户端**未启用运行详情转发通道**（共享引擎模式），提示改用桌面客户端，不是编号写错。
> - 概览含：运行编号 / 业务单号 / 运行状态 / 状态来源 / 执行人 / 客户端 / 工作区 / 模板编号 / 本地执行 / 开始时间 / 结束时间 / 总耗时 / 当前节点；节点表列为 节点ID / 节点名称 / 类型 / 状态 / 阶段 / 开始时间 / 结束时间。
> - **缺失字段不产出占位**（业务失败透传平台 `message`，退出码非 0）——看不到某字段就是平台没给，别据此推断"为 0/为空"。

> ⛔ **禁止用客户端模式"恢复"进行中的 local run**：同一业务单已有进行中的 local（本地）模式执行时，
> 不带 `--local` 的 `flow run` 会被拒绝（HTTP 409）——客户端模式会另起执行实例并让原 local run 被平台暂停，
> 之后 local 上报全部失效（平台回 `rejected: 流程已暂停…`）。续跑只用 `flow current-node` 或同业务单 `flow run --local`；
> `--force` 仅在确认原 local run 已废弃时使用。

> **workspaceNo / 工作目录**：`flow run` 的 workspaceNo 必填，dev-cli 默认从当前目录 `.dev-cli/workspace.json` 自动识别，也可 `--workspace-no <WS编号>` 显式指定；`--path <目录>` 可指定工作环境目录（默认当前目录，向上查找已绑定工作区根）。`-f` 取值可为 `flow list` 返回的 `flowNo`，或工作项详情 `boundTemplates[].tplCode`（形如 tpl-xxx，经 `ai-work items --task <任务编号>` 或 MCP `get_story_info` 查看；需求模板绑定以 MCP `story` 领域为准）。

**触发工作流的执行模式确认工作流**：

1. 使用 `AskUserQuestion` 询问用户：
   - 问题："要在当前会话中执行工作流，还是交由 desktop-client 后台执行？"
   - 选项 A："当前会话执行（本地模式）- 逐节点执行，可实时查看进度"
   - 选项 B："客户端执行（服务端模式） - desktop-client 执行，不占用当前会话"
2. 用户选择 A -> 本地模式：
   立即调用 `/flow-executor --flow <工作流编号> --story <需求编号>`（或 `--bug <缺陷编号>` / `--task <任务编号>`），
   由 flow-executor skill 内部调用 `dev-cli flow run --local` 获取**当前节点（currentNode）**，并按 STEP 循环协议逐节点执行、逐节点上报。
   **禁止在调用 /flow-executor 之前单独调用 dev-cli flow run --local**，否则会重复创建平台执行实例。
3. 用户选择 B -> 服务端模式：
   ```bash
   dev-cli flow run -f <工作流编号> --story <需求编号>
   ```
   工作流在 desktop-client 后台执行，可在效能平台或客户端界面查看进度。

**local 模式（本地执行）**：dev-cli 只负责取节点 / 上报，不持有完整节点列表。
执行编排的完整协议（STEP 判定、currentNode 两态、四态分派、恢复）**以** **`/flow-executor`** **为唯一权威**，
本 skill 不再重复；用户选"当前会话执行"时，直接调用
`/flow-executor --flow <工作流编号> --story|--task|--bug <业务单号>`。

> **业务结果上报（可选）**：节点（prompt/skill/activity）执行产生业务结果时，随节点 COMPLETED 上报携带
> `--business-code <业务码>`（键固定）与 `--business-message "<人类可读描述>"`（须与 code 成对）；
> 仅随 `--status COMPLETED` 允许携带（其他状态携带会被 CLI 拒绝），未产生业务结果则不传。
> **无需在网页模板配置节点输出契约**——skill 在自身说明中约定输出业务结果 JSON 即自动提取。
> 详见 `/flow-executor` skill 的 §3.0（显式自定义 / 自动提取式双通道）：
>
> ```
> dev-cli flow report-node-status --run-code <runCode> --node-id <nodeId> --status COMPLETED --business-code 404 --business-message "未找到"
> ```
>
> 所有命令加 `--json` 输出 JSON 格式，便于 AI 工具解析。

### 工作区管理

| 命令                                | 说明                        |
| --------------------------------- | ------------------------- |
| `dev-cli init [workspace]`        | 将当前目录绑定到指定工作区（不传编号则交互式选择） |
| `dev-cli workspace list`          | 查看平台中你有权限的工作区列表           |
| `dev-cli workspace create "<名称>"` | 在平台新建工作区                  |
| `dev-cli workspace sync`          | 同步平台工作区变量、技能和说明到本地        |

> **提示**：`dev-cli init` 会自动在当前目录初始化 `.claude/skills/dev-cli/SKILL.md`，`dev-cli init --sync` 可强制覆盖同步所有 assert 资源。

> **⚠️ 禁止 AI 自主切换工作区**：`dev-cli init <工作区编号>` 会把当前目录重新绑定到指定工作区，**会改变当前目录已有的工作区绑定配置**。
>
> - **AI 严禁在未获得用户明确指示的情况下，自主执行** **`dev-cli init`** **将当前目录切换到其他工作区**（包括"为了查询/操作其他工作区数据"而切换--这不会实现数据查询，反而破坏当前目录绑定）。
> - 需要查询/操作**其他工作区**的数据时，使用 `dev-cli ai-work notice --workspace-no <WS编号>` 等**带** **`--workspace-no`** **参数**的命令按指定工作区查询（工作项 `items` 天然查全部工作区，无该参数；缺陷查询为全局），**不得通过 init 切换当前目录绑定**。查全部工作区通知用 `dev-cli ai-work notice --workspace-no all`。
> - 仅当用户**明确要求**「把当前目录切换到/绑定到 X 工作区」时，才可执行 `dev-cli init <X>`；执行前须先确认当前已绑定工作区（`dev-cli workspace list` 或读取 `.dev-cli/workspace.json`），向用户说明"将把当前目录从 <当前WS> 切换到 <X>"并取得用户确认。
> - 当前工作区已绑定时，优先使用现有绑定，不要反复 init。
> - **何时必须 init**：仅工作流执行（`flow run` 的产物归档依赖本地绑定）和 `workspace sync` 必需；其余查询/操作场景用 `--workspace-no` 传参即可，不需要 init。

### MCP 工具调用

通过 dev-cli 调用效能平台 MCP 接口（覆盖需求/任务/缺陷/项目/测试/指标等领域），无需经过工作流或 Skill 中间层。以下为 **CLI 模式**用法；未安装 dev-cli 时改走「双模式路由」的 MCP 领域工具：先按 references 第 2 节映射表（带中文描述）匹配工具名直接调用，映射表检索不到时才用 `list_tool_catalog → get_tool_schema → call_tool` 兜底探测。

| 命令                                     | 说明                                                                                  |
| -------------------------------------- | ----------------------------------------------------------------------------------- |
| `dev-cli mcp <接口英文名> -h --json`               | **取入参inputSchema的唯一方式**：查看该接口的参数名、必填、说明，输出仅数百字符                                                |
| `dev-cli mcp <接口英文名> --param '<JSON>'` | 调用指定接口，参数以 JSON 传入                                                                  |
| `dev-cli mcp upload_file <文件路径>`       | 上传文件到平台（借用 MCP 接口通道，返回 file\_url 可用于需求富文本）                                          |
| `dev-cli mcp list`                     | ⚠️ **仅兜底**：全量接口目录，实测输出约 79KB（纯文本）/ 130KB（`--json`），含 90+ 接口的完整 schema，**不得作为常规第一步** |

> **是** **`-h`，不是** **`--detail`**：`--detail` 不是有效选项，执行会报 `✗ 未知选项，使用 dev-cli mcp <接口名> -h 查看可用选项`。
> `mcp list` 自身不支持 `-h`（会直接打印全量目录）；`dev-cli mcp -h` 会抛 Node 堆栈。二者都不要用。

**定位接口名的正确顺序**（逐级升级，前一级能确定接口名就不要用后一级）：

1. **查映射表（首选，零成本）**：在 [references/mcp-domains.md](references/mcp-domains.md) 第 2 节「领域 → 工具方法映射」中，按业务领域直接取出接口名（如 产品 → `get_product_list`、需求 → `get_story_info`）。
2. **查入参inputSchema**：`dev-cli mcp <接口名> -h --json`。
3. **仅当映射表无法确定接口名时**，才检索全量目录，且必须过滤，**禁止把整表输出给模型**：
   ```powershell
   dev-cli mcp list | Select-String 'product'        # PowerShell：只把命中行带入上下文
   ```
   ```bash
   dev-cli mcp list | grep -E 'product'              # bash/Unix
   ```

**查询效能数据的推荐工作流**（⚠️ **先查入参，再组装** **`--param`** **JSON**）：

当需要查询效能平台数据（需求/任务/缺陷/项目/测试/指标等）时，按以下步骤：

1. **确定接口名**：按上述「定位接口名的正确顺序」从映射表取接口名，**不要先跑** **`mcp list`**。
2. **查看入参inputSchema**：`dev-cli mcp <接口英文名> -h --json`，取得参数名、类型、必填、完整 schema。**这是组装请求体的前提，不可跳过**——入参 key 必须与之完全一致。
3. **组装入参**：根据 `-h --json` 输出和上下文组装 JSON，参数 key 原样透传，不做中英文映射。
4. **调用接口**：`dev-cli mcp <接口英文名> --param '<JSON>' --json`，解析返回。

`--param` 的写法固定为下面两种，含必填参数时同样照写：

```powershell
# PowerShell（Windows）：JSON 的双引号用反引号转义，整段再用双引号包裹
dev-cli mcp get_product_list --param "{\`"page_no\`":1,\`"page_size\`":60}" --json
```

```bash
# bash / Unix
dev-cli mcp get_product_list --param '{"page_no":1,"page_size":60}' --json
```

> ⚠️ **PowerShell 下以下写法均会失败（实测），不要尝试**：
>
> - `--param '{"page_no":1}'` → PowerShell 吞掉内部双引号，报 `参数 JSON 解析失败: Expected property name or '}' in JSON at position 1`
> - `--param "{\"page_no\":1}"` → 反斜杠不是 PowerShell 的转义符，参数被拆成多个，报 `✗ 参数过多！`
> - `$p = '{"page_no":1}'; dev-cli mcp <接口名> --param $p` → 变量展开同样被破坏，报与第 1 条相同的 JSON 解析失败
>
> 一旦出现 `参数 JSON 解析失败` 或 `参数过多`，**判定为引号写法问题，改用上面的反引号写法重试一次即可**；不要连续更换多种写法反复试探。

**注意**：

- 接口名必须精确匹配（如 `get_story_info`），不支持模糊匹配
- 参数 key 按 `-h --json` 输出的入参 schema 原样传入
- 始终加 `--json` 获取结构化输出

***

## workspaceNo 使用规则

`ai-work notice`、`flow run` 等命令通过工作区编号（workspaceNo）定位数据。`--workspace-no` 取值：

| 取值       | 含义                                                                                                              | 适用命令                  |
| -------- | --------------------------------------------------------------------------------------------------------------- | --------------------- |
| `<WS编号>` | 查询/操作**指定工作区**（无需切换当前目录绑定，可用于其他工作区）                                                                             | `notice`、`flow run` 等 |
| 不传       | **默认查当前工作区**：dev-cli 从当前目录逐级向上查找 `.dev-cli/workspace.json` 取 `workspaceId`（工作区任意子目录执行均可）；找不到则提示先 `dev-cli init` | `notice` 等            |
| `all`    | **查全部工作区**：dev-cli 自动去掉 workspaceNo，平台返回当前用户在全部工作区的数据，**无需 init**                                               | 仅 `ai-work notice` 列表 |

### 查全部工作区的通知：`--workspace-no all`

```bash
dev-cli ai-work notice --workspace-no all     # 全部工作区的通知
```

> **`all`** **仅对列表查询生效**：`ai-work notice` 不带 `--show/--deal/--close/--mark` 时才查全部。通知详情/处理、`flow run` 必须定位到具体工作区，不支持 `all`；误传 `all` 会按"工作区不存在"失败。
>
> **工作项** **`items`** **不涉及 workspaceNo**：`dev-cli ai-work items` 使用统一 BIZ 通道（平台 v2 契约已删除 workspaceNo 字段），全系不传 workspaceNo（列表查全部可见工作区；bizType 不传=查全部任务），无需 init、无 `--workspace-no` 参数。缺陷(DEFECT)暂未支持；需求(story)已下线，改走 MCP `story` 领域。
>
> **`flow run`** **的 workspaceNo 必填**：执行工作流必须携带 workspaceNo（缺失会失败），dev-cli 默认从当前目录识别，也可 `--workspace-no` 显式指定。

***

## 执行原则

1. **统一入口** - 效能相关操作一律从本 skill 路由：已装 dev-cli 走 CLI 子命令；未装则按「双模式路由」走 MCP 领域工具（按 references 映射表按名直调，检索不到时才 `list_tool_catalog → get_tool_schema → call_tool` 兜底探测），不再 fallback 到其他 skill
2. **用户确认前不要执行危险操作** - `flow run`、通知处理
3. **执行工作流时等待返回** - 客户端模式（非 local）`flow run` 会阻塞直到执行完成或超时；local 模式仅返回当前节点（STEP），须交由 `/flow-executor` 逐节点继续（协议以 `/flow-executor` 为唯一权威）
4. **--json 优先** - AI 工具调用 dev-cli 时始终加 `--json` 以获得结构化输出
5. **先登录再操作** - 大部分命令需要 `access_key`，通过 `dev-cli login` 获取
6. **错误处理** - 如果返回连接错误，提示用户启动 desktop-client：`请确认 desktop-client 已启动（dev-cli login -u <域账号> 可自动拉起）`
7. **禁止自主切换工作区** - AI **不得**通过 `dev-cli init` 将当前目录切换到其他工作区（会破坏当前目录已有的工作区绑定）。查询其他工作区数据使用 `dev-cli ai-work notice --workspace-no <WS编号>`（工作项 `items` 天然查全部工作区；缺陷查询为全局）；查全部工作区通知用 `dev-cli ai-work notice --workspace-no all`。仅当用户明确要求切换时方可执行 `dev-cli init`，且切换前须说明"从 <当前WS> 切换到 <X>"并取得用户确认

## 异常情况处理

在执行任何 dev-cli 子命令时，如遇到以下异常，按对应方式处理：

| 异常情况                                 | 判断依据                                                             | 处理方式                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ------------------------------------ | ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **未登录**                              | 命令返回未认证/未登录错误（如缺少 access\_key、401、`not logged in`）               | 提示并引导用户执行 `dev-cli login -u <域账号>` 完成登录后重试                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| **未初始化工作区**                          | 命令返回工作区未识别错误（如"未识别到工作区"、当前目录未绑定工作区）                              | **先确认是否真的未绑定**：`cat .dev-cli/workspace.json`（含逐级向上）能读到 `workspaceId` 就是**已绑定**，直接沿用、不要 init、不要再问用户选工作区。确认读不到时按场景选择，**优先传参而非 init**：① 查全部工作区通知 → 直接加 `--workspace-no all`（如 `dev-cli ai-work notice --workspace-no all`），无需 init；工作项列表直接 `dev-cli ai-work items`（天然查全部，无需 init）；② 查询/操作指定工作区通知 → 加 `--workspace-no <WS编号>`（如 `dev-cli ai-work notice --workspace-no WS-001`）；③ **确认未绑定**且为工作流执行（`flow run`）、`workspace sync`，或用户明确要求把当前目录绑定为工作区时 → 才执行 `dev-cli workspace list` 查看可用工作区后 `dev-cli init <工作区编号>`。**若当前目录已绑定工作区，禁止用 init 切换到其他工作区** |
| **连接失败**                             | 返回连接错误 / desktop-client 未响应                                      | 提示用户启动 desktop-client：`请确认 desktop-client 已启动（dev-cli login -u <账号> 可自动拉起）`                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| **工作流执行未明确执行模式**                     | 触发 `flow run` 但用户未指定 local / 客户端模式                               | **默认使用 local（本地）模式**，调用 `/flow-executor --flow <工作流编号> --story <需求编号>`（或 `--bug <缺陷编号>` / `--task <任务编号>`）在当前会话中按 **STEP 循环协议**逐节点执行与上报。对应底层命令示例（**默认带** **`--local`**）：`dev-cli flow run -f <工作流编号> --story <需求编号> --local --json` / `dev-cli flow run -f <工作流编号> --task <任务编号> --local --json`                                                                                                                                                                                                                                                 |
| **工作流执行未指定工作流编号**                    | 触发 `flow run` 但未传 `-f <工作流编号>`                                   | 先执行 `dev-cli flow list` 查询当前工作区可用工作流列表，根据上下文自动推荐最可能的工作流，然后使用 `AskUserQuestion` 列出候选工作流让用户选择确认；选定后按 local 模式执行：`dev-cli flow run -f <工作流编号> --story <需求编号> --local --json`                                                                                                                                                                                                                                                                                                                                                                        |
| **MCP 接口名不存在**                       | `mcp <接口名>` 返回未找到接口（404）                                         | 先在 [references/mcp-domains.md](references/mcp-domains.md) 第 2 节核对领域映射表中的准确接口名；仍不确定时才用 `dev-cli mcp list \| Select-String '<关键词>'` 过滤检索（**禁止直接输出全量** **`mcp list`**）                                                                                                                                                                                                                                                                                                                                                                              |
| **`--param`** **报 JSON 解析失败 / 参数过多** | 返回 `参数 JSON 解析失败: Expected property name or '}' ...` 或 `✗ 参数过多！` | **这是引号写法问题，不是接口或参数问题**：Windows/PowerShell 改用反引号转义写法（见「MCP 工具调用」章节的 `--param` 写法），bash/Unix 用单引号。**修正后只重试一次**，不要连续更换写法反复试探                                                                                                                                                                                                                                                                                                                                                                                                                        |
| **`mcp --detail`** **报未知选项**         | 返回 `✗ 未知选项，使用 dev-cli mcp <接口名> -h 查看可用选项`                       | `--detail` 已作废（文档历史遗留），改用 `dev-cli mcp <接口名> -h --json`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |

***

## 附录：首次使用与环境准备

> 以下为首次使用或环境异常时的辅助说明，日常 AI 调用一般无需关注。

### 前置条件

- desktop-client 已启动并登录：`dev-cli login -u <账号>`
- 当前目录已绑定工作区：**先** **`cat .dev-cli/workspace.json`** **确认**；真的没有绑定时才 `dev-cli init <工作区编号>`（仅 `ai-work notice --workspace-no all` 查全部通知或 `ai-work items` 查工作项时可免 init）
- 未安装 dev-cli 时无需安装：按「双模式路由」走 MCP 模式即可；确需 CLI 能力（工作流执行/待办/工作区）时按下述方式安装：
  ```
  powershell -ExecutionPolicy ByPass -c "irm https://dev.hundsun.com/devops-ai/cli/latest/install.ps1 | iex"
  ```

### 快速开始

> **💡 关键引导**：不确定某个命令的参数/选项时，**先执行** **`dev-cli <子命令> -h`（或** **`dev-cli ai-work items -h`** **等二级命令）查看帮助**，据 `-h` 输出的参数说明理解并组装命令，不要凭记忆猜测参数名。所有命令可用 `-h` 查看帮助、`--json` 获取结构化输出。

```
# 1. 登录（首次使用）
dev-cli login -u <域账号>

# 2. 先确认当前目录是否已绑定工作区（读到 workspaceId 即已绑定 → 直接沿用，禁止再问用户/禁止 init）
cat .dev-cli/workspace.json

# 2.1 仅当确实读不到绑定时，才查看可用工作区并绑定
dev-cli workspace list
dev-cli init <WS编号>

# 3. 执行工作流（默认 local 模式：在本会话逐节点执行并上报）
dev-cli flow list
dev-cli flow run -f <工作流编号> --story <需求编号> --local --json
# 仅当用户显式要求由 desktop-client 后台执行（客户端模式）时，才去掉 --local：
# dev-cli flow run -f <工作流编号> --story <需求编号>

# 3.1 查询某次运行的执行详情（只读：运行概览 + 节点执行记录）
dev-cli flow run-detail --run-code <runCode>

# 4. 管理通知 / 查询工作项
dev-cli ai-work notice
dev-cli ai-work items

# 5. 需要帮助时查看各命令参数
dev-cli ai-work -h
dev-cli ai-work items -h
dev-cli flow run -h
dev-cli mcp get_story_info -h --json
```

### 认证

| 命令                        | 说明                 |
| ------------------------- | ------------------ |
| `dev-cli login -u <user>` | 登录效能平台，如需输入密码会自动提示 |
| `dev-cli logout`          | 登出当前用户             |

### 升级与全局选项

| 命令/选项            | 说明                      |
| ---------------- | ----------------------- |
| `dev-cli update` | 检测并升级 CLI（如有新版本会自动下载安装） |

