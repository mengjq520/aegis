# 任务查询与产品线发现（MCP 序）

任务分支查数**必须**按本序；禁止只调 `get_task_info` 就判待启动。

## 1. 固定 MCP 序

```
① get_task_info(task_number)
② 解析 story_nums / design_task_numbers / description / design_description
③ get_task_list(taskNums, tproductId, pageNum=1, pageSize=5..20)
   → 取 modifyStatus、modifyStatusName、type、typeName、productId、versionNO、projectNo
④ 若有 story_nums → get_story_info(story_num)
   → 取 req_back_ground、description（模式 A 事实源）
⑤ 若有 design_task_numbers → 按需 get_task_info / get_task_list 看是否已完成、是否有附件
```

`get_task_info` **通常不含**状态码；状态以 `get_task_list` 为准。

## 2. tproductId 发现（必做）

`get_task_list` **必填** `tproductId`。发现顺序：

1. 调用方已传入 `product_no` / 上下文已知产品线
2. 否则读 `CLAUDE.local.md` 的 `devProducts`
3. **逐个**尝试 `get_task_list(taskNums=T…, tproductId=该项)`，直到 `total≥1`
4. 全部为空 → 报 `PRODUCT_AMBIGUOUS` 或 `TASK_NOT_FOUND`，列出已试产品线，问用户
5. 命中后锁定该 `productId`，后续 MCP 复用

禁止：固定死用列表第一项且失败后不换下一个。

## 3. 规范化字段（对内使用）

查询后至少整理：

| 字段                              | 来源                                 |
| --------------------------------- | ------------------------------------ |
| task_number / name                | info 或 list                         |
| modifyStatus / modifyStatusName   | **list**                             |
| type / typeName                   | list（与标题交叉校验）               |
| productId / versionNO / projectNo | list                                 |
| story_nums                        | info                                 |
| design_task_numbers               | info                                 |
| design_description                | info（空模板判定见 `task-modes.md`） |
| estimate_workload / assignee      | info 或 list                         |

原始 JSON 禁止甩给用户；先按 `gates.md` G0 模板格式化（`modifyStatus=0` 且已表达工作意图时自动 `start_task`，其余选项按 `task-status.md` 的 **modifyStatus**，禁止用 `typeName`/`标题含开发` 代替状态）。
