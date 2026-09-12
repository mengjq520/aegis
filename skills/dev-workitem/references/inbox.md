# 待办模式

`mode=inbox` 只执行下面这一步，不加载其他模式。

运行 `scripts/fetch_todo.py`（本 Skill 目录的绝对路径；Python 3.10+）。可选 `--modifier`、`--products`。

- exit `0`：原样展示 stdout，停止。不自动 start_task / do-task。
- exit `2`：问一次产品线，带 `--products` 重试。
- exit `3/4/5`：展示 stderr 并停止。

脚本内部完成配置、凭证、分页、校验、关联需求与渲染。不要读内部模块，不要自行调 MCP。选中某条后，根据用户下一步意图重新进入 `detail` 或 `workitem`。
