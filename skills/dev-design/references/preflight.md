# 第 2 步：未启动则启动

**目标：** 平台任务处于进行中或开发中；原先待启动则完成一次启动。

**做法：** 只运行 `scripts/preflight_task.py`（内部顺序见脚本注释），不直调 `get_task_info` / `get_task_list` / `start_task`。

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/preflight_task.py" \
  --project-dir "<项目根目录>" \
  --task-no "<T…任务编号>"
```

未展开 `${CLAUDE_SKILL_DIR}` 时，用本次 SKILL 所在目录下的 `scripts/preflight_task.py`。

可选：`--product-no`、`--requirement-id`、`--design-type`（`ARCHITECTURE` / `OVERVIEW` / `DETAILED`）。

`after_raw_status` 为 `1` 或 `4` 后继续指令集第 3 步，不再查状态或启动。

| 字段 | 后续用途 |
| --- | --- |
| `task_no` | `design_output_path.py --task-no` |
| `design_type` | `ARCHITECTURE` / `OVERVIEW` / `DETAILED` |
| `reference` | 指令集第 4 步打开的文件 |
| `type_name` | 平台 `typeName`，同时作为 `--design-type` |
| `task_title` | `--requirement-title` |
| `requirement_id` | 核对需求 |
| `start_action` / `before_raw_status` / `after_raw_status` | 写入最终返回 |

退出码非 `0` 时：读 stderr 与 JSON 的 `error_code`、`error_message`，不写设计、不建目录。

| 码 | 含义 |
| --- | --- |
| 2 | 输入不全（产品线、需求消歧等） |
| 3 | dev-hub 不可用 |
| 4 | 任务不存在、非设计类型或状态不可继续 |
| 5 | 启动后回读仍非 1/4 |

**示例（待启动 → 已启动）**

```json
{
  "task_no": "T202611101419",
  "design_type": "DETAILED",
  "reference": "references/detailed.md",
  "type_name": "详细设计",
  "before_raw_status": "0",
  "start_action": "EXECUTED",
  "after_raw_status": "1",
  "verified": true
}
```

**示例（已在开发中）**

```json
{
  "start_action": "SKIPPED_ALREADY_IN_PROGRESS",
  "before_raw_status": "4",
  "after_raw_status": "4",
  "design_type": "DETAILED",
  "reference": "references/detailed.md",
  "type_name": "详细设计",
  "verified": true
}
```
