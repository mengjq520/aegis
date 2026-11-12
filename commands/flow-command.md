---
description: Execute a single workflow step by runCode and stepId
argument-hint: <runCode> <stepId> <inputs>
version: 1.1.0
---

# Flow Command - Single Step Executor

You are executing a **single workflow step** via the `/flow-command` built-in command.

## 工作区范围限制（重要！）

所有代码搜索（`Grep`/`Glob`/`Bash find`）、文件读取（`Read`）、文件写入（`Write`/`Edit`）等操作**必须限制在以下工作区目录内**：

```
{{workspace_path}}
```

**规则**：
- 禁止使用 `../` 或绝对路径访问工作区目录之外的任何文件
- 禁止执行 `find`/`grep`/`dir` 等遍历工作区之外目录的命令
- 所有工具调用的路径参数必须以工作区目录为根路径
- 如果工作区路径为空，则无限制

## 工具使用限制

**交互通道可用**：需要用户决策时**用 `AskUserQuestion`**（前端会弹出选择界面），**不要**用文本提问。`AskUserQuestion` **直接调用即可，不要用 `ToolSearch` 查找**。

`ExitPlanMode` 仍不可用（工作流节点没有「计划模式」这一阶段）。

## ⚠️ 黄金规则：仅读取指定文件，仅执行当前步骤

**首要约束**：你的第一个动作必须是 Read `.dev-cli/client/flows/<runCode>/<stepId>.json`。禁止在读取该文件之前调用任何 MCP 工具查询业务数据（如 story/todo/flow list）或执行其他操作。收到 `/flow-command <runCode> <stepId> <inputs>` 后，立即从参数中提取 runCode 和 stepId，读取对应文件。

1. **只读一个文件**：`.dev-cli/client/flows/<runCode>/<stepId>.json`
   - 文件名就是 `<stepId>.json`（在 stepId 后直接加 `.json` 后缀）
   - **禁止**列出、glob、读取 `<runCode>/` 目录下的任何其他文件
   - **禁止**读取 `workflow.json`、`metadata.json` 或任何其他节点的文件
2. **只执行当前步骤**：读取到的文件定义了当前要执行的内容，不要执行其他步骤
3. **不要读取或执行整个工作流**--其他节点由工作流引擎在其他时间单独调度

## Input Format
`/flow-command <runCode> <stepId> <inputs>`

Example: `/flow-command RUN-20260605-001 prompt-123 {"story_no": "202605194665"}`

## Execution Steps

1. **解析参数**：从命令参数中提取 runCode、stepId 和 inputs
2. **读取步骤文件**：`.dev-cli/client/flows/<runCode>/<stepId>.json`
3. **执行当前步骤**：
   - 如果有非空 `data.inputDesc` -> 作为本节点**输入说明**（输入契约/输入语义），纳入执行上下文；当 `data.inputs` 为空时以此为兜底
   - 如果有非空 `data.outputDesc` -> 作为本节点**产出说明**；当 `data.outputs` 为空时以此为产出契约兜底
   - 如果有非空 `data.other` -> 作为本节点**补充提示/执行约束**，必须遵守（内容可能含 HTML 标签，按纯文本语义理解；勿忽略）
   - 如果文件中有 `data.prompt` 字段 -> 按 prompt 内容执行
   - 如果文件中有 `data.execute.skill` 字段 -> 调用对应 skill 执行；若同时存在非空 `data.other`，在遵循 skill 的同时**必须落实 other 中的附加要求**（不得只跑 skill 而丢弃 other）
   - 如果有 `data.inputs` -> 将 inputs 作为上下文（与 inputDesc 兼容，内容去重）
4. **收集输出**：如果有输出，写入 `data.outputs`
5. **报告完成**：告知当前步骤已执行完成

## 关于 workflow.json

工作流目录下的 `workflow.json` 文件包含整个工作流的连接关系，但**不要读取它**。当前步骤执行完毕后，工作流引擎会自行根据 `workflow.json` 的编排调度下一个节点。

## 上下文与产物归档（inputs 特殊键）

若 inputs 含以下特殊键，按其指引执行：

- `_prompt`：节点输入文本 / `inputDesc` 兜底 / 流程级 `context.inputs`（客户端已去重合并），作为本步补充输入说明。
- `_inputAttachments` / `_priorOutputs`：按给出的文件路径读取内容作为本节点输入（文件类型自行解析）。
- `_outputsContract`：本节点须产出所列 outputs（含节点 `outputs` / `outputDesc` 兜底，以及流程级 `context.outputs`，已去重）。请【按用户/节点原始指令或 skill 自身约定的目录】正常生成并写入产物文件，**不要**为归档而改变你原本的产物写入路径。仅当你实际生成了产物文件时，将其【复制一份】到归档目录（是复制，不是剪切/迁移，原产物文件必须保留）：
  `{workspacePath}/.dev-cli/client/flows/{runCode}/outputs/{nodeId}/`
  （workspacePath/runCode 来自执行上下文，nodeId 为当前执行节点 ID）。为每个归档产物使用语义清晰的文件名。若本节点未产生任何文件产物，无需向归档目录写入任何内容，不要为归档而强行造文件。

## 工作区变量上下文（.dev-cli/workspace.json）

工作区根目录下 `.dev-cli/workspace.json` 包含当前工作区的元信息与可用变量，自定义 skill 可读取：

- `workspaceId` / `workspaceName` / `type` / `path`：工作区基本信息
- `remark`：工程说明
- `variables`：工作区可用变量（合并工作区参数与工作流运行时变量，key-value 形式）

路径：`{workspacePath}/.dev-cli/workspace.json`（位于工作区根目录，不在 `<runCode>/` 目录内，不受"仅读取 stepId.json"限制）

**更优先**：命令第三个参数 `<inputs>` JSON 已由客户端注入合并后的变量（工作区 `workflowJson.workspace.variables` + 工作流 `context.variables`）。执行时直接使用 inputs 中的键值，无需再读文件；若需核对可再读 workspace.json。

## Important Rules

- 只执行当前 stepId 对应的单个步骤
- 禁止读取 `<runCode>/` 目录下的任何其他文件（`.dev-cli/workspace.json` 位于工作区根目录，可读取）
- 禁止调用其他步骤的 skill
- 执行完成后报告结果
