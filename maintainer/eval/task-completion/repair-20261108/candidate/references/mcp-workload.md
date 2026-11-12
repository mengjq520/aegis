# 效能平台 MCP：人工工时填报

工具目录：[效能 MCP 目录](https://dev.hundsun.com/chat/catalog)（`user-dev-hub` / task 域）。

## 一线入口（脚本）

本脚本仅用于已明确需要的工时补记，不是任务完成的默认第一步。先按主 Skill 核验完成状态与本笔工时；未知时不得补记。只运行 `../scripts/submit_workload.py`，不直调 MCP。

```bash
# 预览
python3 skills/task-completion/scripts/submit_workload.py \
  --task-no T202611080001 --work-date 2026-11-08 --hours 4 \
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
| `completion_progress` | `finish_percentage` | 字符串；本脚本只接受 `100` |
| `work_description` | `description` | 必填；最长 60000 |

请求体形状：

```json
{
  "workload_list": [
    {
      "work_date": "2026-11-08",
      "task_number": "T202611080001",
      "real_workload": "4",
      "finish_percentage": "100",
      "description": "设计审核通过并完成方案回填检查。"
    }
  ]
}
```

单次最多 60 条。返回 `code`：`200` 成功，`-1` 失败；以 `message` 辅助排障。

## 与 finish_task 的分工

| 场景 | 用法 |
| ---- | ---- |
| 第 1 步，完成设计任务 | `finish_task.py`：`real_workload` 为数字，必填 `tproduct_id`、`task_nums`。这一笔随完成写入工时表 |
| 第 2 步，工时已随完成入账 | 只回读，不跑 `submit_workload.py` |
| 第 2 步，完成成功且有明确证据证明这笔工时未入账 | `submit_workload.py --dry-run`，确认后 `--yes`，补记同一笔，禁止另记 |
| 完成接口返回 `reason: strict_match` | 保留平台回应与 pending 回执，报告 `PLATFORM_ACTION_REQUIRED`；先核验副作用及正式完成路径。不得盲目重试或补记。条件改变后可按主 Skill 的有证据恢复流程继续，无永久会话禁令 |

## 凭证

`dev-hub` MCP 使用环境变量 `HUNDSUN_DEVOPS_ACCESS_KEY`。禁止在 Skill、对话或仓库中明文写出密钥。
