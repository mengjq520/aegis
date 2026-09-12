# dev-hub API 契约（2026-08-11 实测）

本文件仅供维护入口脚本时查阅；正常执行 skill 不加载。

## 通用成功条件

- MCP JSON-RPC 不得包含 `error`，`result.isError` 不得为 `true`。
- 工具正文必须是 JSON，业务层 `code` 必须等于字符串或数字 `200`。
- 任一条件失败都必须非零退出，禁止渲染成“0 项”。

## get_user_by_credential

- 入参：`credential`。
- 从响应中递归提取 `user_id`，不得输出或落盘 credential。

## get_task_list

- 入参：`tproductId`、`modifier`、`modifyStatus=0,1,4,8`、`pageNum`、`pageSize=60`。完整状态码见 `inbox-modify-status.md`。
- 列表：`data.items`；总数：`data.total`。
- 每个产品线并行查询，满页继续翻页，单产品最多 200 项并明确提示截断。

| 输出     | 字段                                      |
| -------- | ----------------------------------------- |
| 任务编号 | `taskNums`                                |
| 标题     | `name`                                    |
| 状态     | `modifyStatusName`                        |
| 截止日期 | `requireFinishTime`，其次 `expectEndTime` |
| 所属项目 | `projectName`                             |
| 关联需求 | `reqNums`                                 |

`modifyDate` 是修改时间，不得当作截止日期。

## get_story_list（只允许精确查询）

- 关联需求入参：`tproduct_id`、`req_num`、`pageNum`、`pageSize=60`。
- `req_num` 使用任务 `reqNums` 去重后的逗号拼接值。
- `story_handlers` 过滤有效；只有用户明确要求独立需求列表时才使用。
- 禁止既不传 `req_num`、也不传 `story_handlers` 的产品线全量查询。

| 输出     | 字段                                   |
| -------- | -------------------------------------- |
| 需求编号 | `req_num`                              |
| 标题     | `req_name`                             |
| 状态     | `status_name`                          |
| 回复截止 | `re_reply_date`，其次 `req_reply_date` |
| 客户     | `client_name`                          |
