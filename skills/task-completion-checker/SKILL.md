---
disable-model-invocation: true
name: task-completion-checker
description: 只读检查设计任务是否已完成、工时是否入账、关联开发任务是否唯一。不调用完成、工时、建任务或改字段接口。用于平台节点 check.skill=task-completion-checker。
---

# 任务完成检查

只验证平台最终数据。不执行写入、修复或再次提交。严禁调用工时登记、开发任务创建、任务完成、字段修改、删除或撤销。

查询只用 `task-completion/scripts/query_task.py`。不用网页，不手调 MCP。

## 1. 前置报告

用 `dev-design/scripts/design_output_path.py` 定位设计目录，不加 `--apply`。读取该目录的 `design-check-report.md` 和 `delivery-check-report.md`。

任一份不存在，或其中结论不是 `PASS`：本检查为 `BLOCKED`，不把任务完成判成 `PASS`。

## 2. 检查项

1. 设计类型、设计方案与当前任务一致。只有平台或用户要求审批时才核对审批，不另加审批闸门。
2. 设计方案回填检查报告结论为 `PASS`。
3. 工作日期、实际工时已保存并关联父任务。证据来自平台回读，且能对上同一次入账，不能是重复提交。未另行指定时，核对授权预设 8 小时及当天日期。`same_day_preflight: not_in_task_info` 只说明任务详情没有工时行，不能当成工时已核对。
4. 开发任务预估工时没有被记成设计实际工时。
5. 完成进度与工作描述已回读。`strict_match` 降级时进度必须是平台真实值，不得写成 100。未降级时进度为 100。
6. 写入顺序是 finish_task → submit_task_workload → create_task，且由 `task-completion` 的脚本调用。先建开发任务或改走网页：不过。
7. 关联开发任务已创建，或按产品 + 项目 + 类型 + 名称 + 版本唯一复用。处理人、预估工时、版本、完成时间、审核配置与 `task-completion` 的规则一致，或与用户显式指定一致。
8. 开发任务关联当前父任务和需求。
9. 没有重复创建。
10. 父任务状态与设计方案字段已回读。未命中 `strict_match` 时父任务必须已完成，设计方案字段仍是已回填内容。命中 `strict_match` 时任务可以仍未完成，但必须在结论中写明需在网页人工完成，本项不得给 `PASS`。

## 3. 结论

- `PASS`：必需项都有真实回读，且父任务已完成。
- `FAIL`：错误、遗漏、重复、关联异常，或 `strict_match` 导致父任务未完成。
- `BLOCKED`：缺少平台回读、设计目录或上游检查报告。

## 4. 报告

写入设计目录 `task-completion-check-report.md`。列出父任务状态、工时记录、开发任务编号、证据和差异。同一平台状态再次核验时不重写全文，只追加一行「无漂移」。

## 平台检查返回协议（强制）

最终回复必须是以下 JSON，不得只给自然语言：

```json
{"result": "SUCCESS|FAILED", "status": "PASS|BLOCKED|FAIL", "path": "<task-completion-check-report.md 的真实路径>", "blockers": ["<阻断原因>"], "reason": "<一句话结论>"}
```

- `result` 只允许 `SUCCESS` / `FAILED`。
- `FAILED` 仅用于：检查报告没有生成或无法读取。
- 结论为 `PASS`、`BLOCKED`、`FAIL`、`NEEDS_CONFIRMATION`、`待确认` 时，一律返回 `result` 为 `SUCCESS`，真实结论写入 `status`，阻断原因逐条写入 `blockers`。
- 不得因为检查不通过而返回 `FAILED`。
