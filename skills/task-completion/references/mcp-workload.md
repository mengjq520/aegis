# 效能平台 MCP：人工工时填报

工具目录：[效能 MCP 目录](https://dev.hundsun.com/chat/catalog)（`user-dev-hub` / task 域）。

## 一线入口（脚本）

默认只走 `../scripts/submit_workload.py`，不写徒手 MCP。

```bash
# 预览
python3 skills/task-completion/scripts/submit_workload.py \
  --task-no T202611080001 --work-date 2026-11-08 --hours 8 \
  --description "设计审核与回填检查通过。" --dry-run

# 确认后提交
python3 .../submit_workload.py ... --yes
```

exit：`0` 成功 / `2` 参数、缺描述、进度不是 100、未加 `--yes`，或同日工时需 `--allow-same-day-sum` / `3` 凭证 / `4` MCP 或 `get_task_info` 失败 / `5` 业务拒绝。

`--yes` 前脚本会调 `get_task_info`。详情里能看到同日工时则拒绝，除非加 `--allow-same-day-sum`。详情不含工时行时 stdout 为 `same_day_preflight: not_in_task_info`，这不表示当日没有工时。

## submit_task_workload（脚本内部调用）

Agent 与一线都不直接调这个工具，只运行上面的脚本。脚本内部提交的字段如下。

| 逻辑字段 | MCP 字段 | 约束 |
| -------- | -------- | ---- |
| `work_date` | `work_date` | `yyyy-MM-dd` |
| `task_no` | `task_number` | 平台任务编号（如 `T…`） |
| `actual_hours` | `real_workload` | 字符串；单日 0–24；**同日已有记录时平台取两者之和** |
| `completion_progress` | `finish_percentage` | 字符串；0–100；任务未完成时禁止填 `100` |
| `work_description` | `description` | 必填；最长 60000 |

请求体形状：

```json
{
  "workload_list": [
    {
      "work_date": "2026-11-08",
      "task_number": "T202611080001",
      "real_workload": "8",
      "finish_percentage": "100",
      "description": "设计审核通过并完成方案回填检查。"
    }
  ]
}
```

单次最多 60 条。返回 `code`：`200` 成功，`-1` 失败；以 `message` 辅助排障。

## 固定第二步

必须在 `create_task.py` 之前调用；正常路径中位于 `finish_task.py` 成功之后，`strict_match` 降级路径中位于完成被拒之后。本步骤不再仅作补记，也不因第一步带工时而省略。

`--hours` 默认8；传 `--hours-already-recorded` 时它表示期望的当天总额，脚本提交 `目标总额 - 已核实入账总额`。例如第一步已入账8小时，第二步使用 `--hours 8 --hours-already-recorded 8 --progress 100`，MCP 收到 `real_workload: "0"`，不会累加成16小时。仍需真实平台接受和回读验证；拒绝时停止，不追加另一笔8小时。

不能把 `get_task_info` 没有明细当作0入账。工作日期默认为用户时区当天，描述依实际完成内容填写。

第一步被平台以 `strict_match` 拒绝时任务仍是进行中，本步骤照常执行，`--progress` 取回读的真实进度（通常 0）。已实测该场景平台返回 `200 更新成功`，`real_workload` 入账而进度不变。完成动作不由此绕过，仍须网页端人工执行。

## 凭证

`dev-hub` MCP 使用环境变量 `HUNDSUN_DEVOPS_ACCESS_KEY`。禁止在 Skill、对话或仓库中明文写出密钥。`.mcp.json` 应写 `${HUNDSUN_DEVOPS_ACCESS_KEY}`；脚本检测到明文 `devops_access_key` 时直接 exit 3。
