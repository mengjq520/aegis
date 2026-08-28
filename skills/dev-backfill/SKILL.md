---
name: dev-backfill
type: skill
description: 开发完成后从对话提取信息，调用 Dev 平台 update_task_info 回填任务单。触发：回填任务单、提交任务单、更新任务信息、dev-backfill、submit task。
disable-model-invocation: true
version: 1.0.0
status: stable
responsibility: 将已完成开发的结果与说明回填到 Dev 平台任务单
targets: [claude]
tier: core
risk: medium
triggers:
  - 提交任务单
  - 更新任务信息
  - 填写任务单
  - 回填任务单
  - submit task
  - 代码写完了回填任务单
  - 帮我回填任务单
  - dev-backfill
dependencies:
  mcp:
    - dev-hub
inputs:
  - name: task_id
    required: true
    description: 任务单编号
outputs:
  - name: backfill_result
    format: markdown
    description: 已回填字段摘要与 MCP 结果
boundaries:
  - 只回填有值字段，不臆造测试结果
  - 调用 MCP 前须展示字段并确认
failure_codes:
  - code: MISSING_INPUT
    meaning: task_id 缺失
  - code: MCP_UNAVAILABLE
    meaning: dev-hub 不可用
  - code: UPDATE_FAILED
    meaning: update_task_info 被拒绝
gates:
  - user-confirm
tags: [dev-hub, workflow]
updated: 2026-08-13
---

# dev-backfill Skill

代码开发或修改完成后，自动整理本次改动信息并通过内部 MCP 提交任务单。

## MCP 配置

- **调用工具**: `dev-hub/update_task_info`

## 字段说明与提取策略

| 字段                  | 类型          | 必填 | 提取来源                                                                                                                                             |
| --------------------- | ------------- | ---- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `task_nums`           | string        | ✅   | 从用户消息中提取任务编号；若未提及，**必须询问用户**                                                                                                 |
| `edit_description`    | string        |      | 从对话中提取：本次修改了什么、为什么修改                                                                                                             |
| `design_description`  | string        |      | 从对话中提取：技术方案、实现思路、架构设计                                                                                                           |
| `compatible_desc`     | string        |      | 提取：接口兼容性、数据格式变更、向下兼容说明                                                                                                         |
| `publish_desc`        | string        |      | 提取：发布注意事项、部署说明、配置变更                                                                                                               |
| `modify_summary`      | string        |      | 提取：补充说明、特殊情况、备注信息                                                                                                                   |
| `suggestion`          | string        |      | 提取：测试建议、验证方法、测试用例关注点                                                                                                             |
| `self_test_desc`      | string        |      | 自测说明：按「自测说明模板」格式生成（见 template/self-test-template.txt），每个场景含 场景N： + 【操作步骤】/【影响范围】/【预期结果】              |
| `out_program`         | string        |      | 提取：涉及的输出程序、服务名、模块名                                                                                                                 |
| `modified_file`       | string        |      | 提取：所有涉及修改的文件路径清单                                                                                                                     |
| `integrate_attention` | string        |      | 提取：集成注意事项、依赖变更、接口调用方需注意的内容                                                                                                 |
| `table_modify`        | string        |      | 提取：数据库表结构变更、新增字段、索引变更等                                                                                                         |
| `switch_menu_config`  | string        |      | 提取：开关/菜单/配置项的变更内容                                                                                                                     |
| `remark`              | string        |      | 提取：其他备注说明                                                                                                                                   |
| `efficiency_type`     | array[string] |      | 固定值：`["aigcDesignOtherTools"]`（不可更改）                                                                                                       |
| `append_update`       | boolean       |      | 默认 `true`（追加模式）；若用户说"覆盖"则设为 `false`。**坑**：默认追加会让已有内容的文本字段在二次回填时重复，重复回填同一字段应传 `false` 整体覆盖 |

## 执行步骤

### Step 1：确认 task_nums

- 优先从对话中识别任务编号（如 TASK-123、#456、任务单号等格式）
- 若未找到，**立即询问用户**："请提供任务编号（task_nums），多个编号用英文逗号分隔"
- 不得跳过或使用占位符

### Step 2：从对话上下文提取字段

回顾本次对话中所有与代码修改相关的内容，填充以下字段：

- **edit_description**：总结本次修改的核心内容（What & Why）
- **design_description**：总结技术方案和实现思路
- **modified_file**：列出所有提及的修改文件
- **suggestion**：根据改动内容给出测试建议
- **self_test_desc**：按「自测说明模板」（`template/self-test-template.txt`）生成自测说明
- 其余字段按需提取，若对话中无相关内容则留空（不传该字段）

### Step 3：展示给用户确认

在调用 MCP 之前，以结构化方式展示即将提交的字段内容，询问用户：

> "以上是我整理的任务单信息，是否需要调整？确认后我将提交。"

### Step 4：调用 MCP

```javascript
// 示例调用结构
mcp_servers: [
  {
    type: "url",
    url: "https://dev.hundsun.com/openapi/apis/v1/mcp",
    name: "internal-task-mcp"
  }
]

// 调用 update_task_info，仅传入有值的字段
// 【硬规则】edit_description / modified_file / suggestion / self_test_desc 四个字段必须各自单独调用一次，
//           禁止在同一次调用里同时传其中任意两个及以上（同批混推会导致内容挤成一坨、无换行）。
// 【硬规则】这四个字段值内用 <br/> 作为换行/分段符，多行内容逐条用 <br/> 分隔。
tool: update_task_info
params: {
  task_nums: "<从对话或用户输入获取>",
  edit_description: "<修改说明，多行用 <br/> 分隔>",
  efficiency_type: ["aigcDesignOtherTools"],
  append_update: true,
}
// 再单独一次调用：
tool: update_task_info
params: {
  task_nums: "<同上>",
  modified_file: "<文件清单，逐条用 <br/> 分隔>",
}
// 再单独一次调用：
tool: update_task_info
params: {
  task_nums: "<同上>",
  suggestion: "<测试建议，逐条用 <br/> 分隔>",
}
// 再单独一次调用：
tool: update_task_info
params: {
  task_nums: "<同上>",
  self_test_desc: "<自测说明，按 self-test-template.txt 生成，场景间用 <br/> 分隔>",
}
```

若当前 Claude 暴露的 `update_task_info` 工具参数类型与上述不一致，并导致 `efficiency_type` 无法以数组方式传入，则改用直连 MCP：

- URL：`https://dev.hundsun.com/openapi/apis/v1/mcp`
- Headers：
  - `type: streamable-http`
  - `devops_access_key: ${HUNDSUN_DEVOPS_ACCESS_KEY}`
- 请求体中的 `efficiency_type` 必须传数组，例如：`["aigcDesignOtherTools"]`

### Step 5：反馈结果

- 成功：告知用户任务单已更新，显示任务编号
- 失败：展示错误信息，提示用户检查 MCP 连接或字段内容

## 自测说明模板

`self_test_desc`（自测说明）必须按下方模板生成，模板文件：`template/self-test-template.txt`。

每个自测场景的固定结构：

```
场景1：
【操作步骤】
<描述自测执行的操作>

【影响范围】
<描述该操作覆盖的范围>

【预期结果】
<描述预期结果>
```

- 每个场景以「场景N：」开头，后接 `【操作步骤】`、`【影响范围】`、`【预期结果】` 三段，缺一不可。
- 多场景依序「场景1 / 场景2 / …」排列；推送时场景之间用 `<br/>` 分隔，段内换行也用 `<br/>`。
- 只写实际执行过的自测动作，未执行的不写；未覆盖项可单独标注「未覆盖：…」。

示例：

```
场景1：
【操作步骤】执行 bash -n 检查全部 .sh 脚本
【影响范围】pack/unpack/install/启停脚本
【预期结果】无语法错误

场景2：
【操作步骤】走读 install.sh 安装逻辑（token 加载 / apollo jar 拉取 / 残留根适配 / app.host 本机 IP 适配）
【影响范围】B 机安装流程核心逻辑
【预期结果】逻辑正确，token/apollo/残留根/app.host 处理符合预期
```

推送时上述示例转为（`<br/>` 分隔）：

```
场景1：<br/>【操作步骤】执行 bash -n 检查全部 .sh 脚本<br/>【影响范围】pack/unpack/install/启停脚本<br/>【预期结果】无语法错误<br/><br/>场景2：<br/>【操作步骤】走读 install.sh 安装逻辑（token 加载 / apollo jar 拉取 / 残留根适配 / app.host 本机 IP 适配）<br/>【影响范围】B 机安装流程核心逻辑<br/>【预期结果】逻辑正确，token/apollo/残留根/app.host 处理符合预期
```

## 注意事项

- **只传有值的字段**，不要传空字符串或 null
- `task_nums` 是唯一必填字段，其他字段均为可选
- **格式化与分推（硬规则，违反即返工）**：`edit_description`（修改说明）、`modified_file`（修改文件）、`suggestion`（测试建议）、`self_test_desc`（自测说明）四个字段，其值内必须用 `<br/>` 作为换行/分段符，多行内容逐条用 `<br/>` 分隔，禁止挤成一长段纯文本；且这四个字段**禁止在同一次 `update_task_info` 调用里同时传其中任意两个及以上**，必须各自单独推送。其余字段（如 `design_description`、`efficiency_type` 等）可随其中一次附带。
- `efficiency_type` 固定为 `["aigcDesignOtherTools"]`，不允许覆盖
- 当前真实后端要求 `efficiency_type` 为数组；若 MCP 工具 schema 将该字段暴露为 string，则应优先使用直连 MCP 的方式传数组，或联系维护方修正 schema
- MCP URL 中的 `***` 需替换为真实内部域名才能正常工作
- 提交前务必让用户确认内容，避免信息错误

## 能力边界（已探测确认）

- **`update_task_info` 不改任务状态**：其 MCP schema 无 `modifyStatus` 字段；即使绕过 schema 直连底层 API 传 `modifyStatus`，服务端返回「更新成功」但**静默忽略该字段**，状态不变。平台 MCP 暴露的任务工具仅 7 个（get_task_info / update_task_info / get_task_list / audit_task / create_task / start_task / submit_task_workload），无任何「完成/改状态」工具。**状态流转（如进行中→已完成）只能平台界面手动操作**，禁止在回填里尝试改状态。
- **二次回填重复**：`append_update` 默认 `true`，同一文本字段再次回填会拼接导致内容重复。修正方法：传 `append_update=false` 覆盖整体。
