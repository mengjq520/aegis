---
name: update-task-info
type: skill
description: 开发完成后从对话提取信息，调用 dev-hub MCP 的 update_task_info 回填任务单。触发：提交任务单、更新任务信息、填写任务单、回填任务单、submit task。
disable-model-invocation: true
version: 1.1.0
status: stable
targets: [claude]
tier: core
risk: medium
triggers:
  - 提交任务单
  - 更新任务信息
  - 填写任务单
  - submit task
  - 代码写完了回填任务单
  - 帮我回填任务单
  - update-task-info
dependencies:
  mcp:
    - dev-hub
inputs:
  - name: task_nums
    required: true
    description: 任务编号，多个用英文逗号分隔；缺失时必须询问用户
  - name: append_update
    required: false
    description: 默认 true 追加；用户说覆盖则为 false
outputs:
  - name: update_result
    format: both
    description: 回填成功/失败摘要；JSON 含 task_nums、fields_sent、status
boundaries:
  - 只回填任务单，不执行 git commit / push
  - 调用 MCP 前必须向用户展示字段并获得确认
  - 只传有值字段，禁止空字符串或 null 占位
  - 不得绕过 Workflow 人工确认闸门
failure_codes:
  - code: MISSING_INPUT
    meaning: task_nums 缺失，须询问用户后停止
  - code: USER_REJECTED
    meaning: 用户未确认展示内容，取消回填
  - code: MCP_UNAVAILABLE
    meaning: dev-hub MCP 不可用或鉴权失败
  - code: MCP_REJECTED
    meaning: update_task_info 调用被后端拒绝
gates:
  - user-confirm
tags: [dev-hub, workflow]
updated: 2026-08-01
---

# update-task-info Skill

代码开发或修改完成后，自动整理本次改动信息并通过内部 MCP 提交任务单。

## MCP 配置

- **调用工具**: `dev-hub/update_task_info`

## 字段说明与提取策略

| 字段                  | 类型          | 必填 | 提取来源                                                     |
| --------------------- | ------------- | ---- | ------------------------------------------------------------ |
| `task_nums`           | string        | ✅   | 从用户消息中提取任务编号；若未提及，**必须询问用户**         |
| `edit_description`    | string        |      | 从对话中提取：本次修改了什么、为什么修改                     |
| `design_description`  | string        |      | 从对话中提取：技术方案、实现思路、架构设计                   |
| `compatible_desc`     | string        |      | 提取：接口兼容性、数据格式变更、向下兼容说明                 |
| `publish_desc`        | string        |      | 提取：发布注意事项、部署说明、配置变更                       |
| `modify_summary`      | string        |      | 提取：补充说明、特殊情况、备注信息                           |
| `suggestion`          | string        |      | 提取：测试建议、验证方法、测试用例关注点                     |
| `out_program`         | string        |      | 提取：涉及的输出程序、服务名、模块名                         |
| `modified_file`       | string        |      | 提取：所有涉及修改的文件路径清单                             |
| `integrate_attention` | string        |      | 提取：集成注意事项、依赖变更、接口调用方需注意的内容         |
| `table_modify`        | string        |      | 提取：数据库表结构变更、新增字段、索引变更等                 |
| `switch_menu_config`  | string        |      | 提取：开关/菜单/配置项的变更内容                             |
| `remark`              | string        |      | 提取：其他备注说明                                           |
| `efficiency_type`     | array[string] |      | 固定值：`["aigcDesignOtherTools"]`（除非用户明确指定其他值） |
| `append_update`       | boolean       |      | 默认 `true`（追加模式）；若用户说"覆盖"则设为 `false`        |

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
tool: update_task_info
params: {
  task_nums: "<从对话或用户输入获取>",
  edit_description: "<整理的修改说明>",
  design_description: "<技术方案>",
  modified_file: "<文件清单>",
  suggestion: "<测试建议>",
  efficiency_type: ["aigcDesignOtherTools"],
  append_update: true,
  // ... 其他有值的字段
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

## 注意事项

- **只传有值的字段**，不要传空字符串或 null
- `task_nums` 是唯一必填字段，其他字段均为可选
- `efficiency_type` 默认固定为 `["aigcDesignOtherTools"]`，用户可覆盖
- 当前真实后端要求 `efficiency_type` 为数组；若 MCP 工具 schema 将该字段暴露为 string，则应优先使用直连 MCP 的方式传数组，或联系维护方修正 schema
- MCP URL 中的 `***` 需替换为真实内部域名才能正常工作
- 提交前务必让用户确认内容，避免信息错误
