# 效能平台任务完成适配器契约

本文映射 **dev-hub MCP** 真实工具（目录：https://dev.hundsun.com/chat/catalog ）。逻辑能力不得臆造未列出的工具名。

## 必需能力（MCP 映射）

| 逻辑能力 | dev-hub 工具 | 备注 |
| -------- | ------------ | ---- |
| 查询设计任务和状态 | `get_task_info`、`get_task_list` | |
| 设计审批与回填证据 | `get_review_list` 等 | 按任务/需求编号查询 |
| 创建关联开发任务 | 脚本 `scripts/create_task.py`（内部调 `create_task`） | 开发类型 `task_type=2`；前置任务用 `pre_task_number` |
| **登记实际工时** | 脚本 `scripts/submit_workload.py`（内部调 `submit_task_workload`） | Agent 禁止直调该工具 |
| 非开发非测试类任务完成 | 脚本 `scripts/finish_task.py`（内部调 `finish_task`） | 仅当设计方案已回填且与任务主题一致；`real_workload` 为数字；不传 `suggestion` |
| 开发类任务完成 | `finish_develop_task` | 非本 Skill 默认路径 |
| 回读 | `get_task_info` | 工时明细视平台字段而定 |

## 原子提交判断

若平台正式接口与 UI「确定完成该任务吗？」为单次事务，优先一次提交工时、完成信息及开发任务配置。须联调确认，不能仅凭同一弹窗推断。

若为多接口，顺序为：`finish_task.py` 完成设计任务（`real_workload` 随完成入账）→ 回读确认这笔工时，未入账才 `submit_workload.py --yes` 补记同一笔 → `create_task.py` 创建或复用开发任务 → 全量回读。前一步未成功不做下一步。

## 逻辑数据示例

```json
{
  "parent_task": {
    "task_id": "平台真实任务ID",
    "task_no": "平台真实任务编号",
    "requirement_id": "真实需求编号"
  },
  "worklog": {
    "work_date": "YYYY-MM-DD",
    "actual_hours": 0,
    "completion_progress": 100,
    "description": "实际工作描述"
  },
  "mcp_workload_row": {
    "work_date": "YYYY-MM-DD",
    "task_number": "与 task_no 相同",
    "real_workload": "字符串小时数",
    "finish_percentage": "100",
    "description": "与 work_description 相同"
  },
  "developer_tasks": [
    {
      "task_name": "开发任务名称",
      "assignee": "平台真实人员ID",
      "estimated_hours": 0,
      "modify_version": "有效版本",
      "required_completion_time": "平台要求格式",
      "require_review": false,
      "reviewer": null
    }
  ],
  "design_solution": {
    "preserve_existing_value": true,
    "approved_content_hash": "审核版本哈希"
  }
}
```

`mcp_workload_row` 即 `submit_task_workload` 中单条 `workload_list` 元素。

## 安全和恢复

使用平台授权身份；密钥仅来自环境变量。所有写操作记录操作人、任务、时间、工作流实例和结果。超时先回读再决定是否重试。不得自动删除已创建的开发任务。
