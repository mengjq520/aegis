# 动作回执

在项目的本次运行目录中保存每项动作的 JSON，避免提交到版本库。安装根是业务项目的 .claude。先从当前查询结果填入真实值，写前执行 `python3 "<安装根>/skills/dev-hub-task-handoff/scripts/check_gate.py" before <动作> <回执.json>`。写后保持原始预期值，增加 readback 与 evidence.readback，以 after 重跑。退出 0 仅表示本地数据一致，退出 2 则停止依赖动作。检查器不访问平台，不证明来源真实性，也不拦截宿主直接调用的 MCP。主会话必须核实证据原件。

以下是写前数据形状，示例值不能用作证据。只读分析不需要写授权。task 是当前操作的任务号，intake 建单前使用故事号，create 使用来源任务号。回读中的 task 沿用当前操作的关联号，新增任务的实际业务号另填 number。切换到 bind、start 时 task 与 type 换成目标任务的值。

```json
{
  "action": "start", "task": "T-demo", "type": 103, "story": "S-demo", "version": "v1",
  "status": 0,
  "evidence": {
    "identity": {"label": "[已核实]", "ref": "任务详情位置"},
    "source": {"label": "[已核实]", "ref": "原始依据位置"},
    "authorization": {"label": "[已核实]", "ref": "本次授权位置"}
  }
}
```

每次 after 在 evidence 增加同形的 readback 定位，另在顶层填 `"readback":{"task":"T-demo","status":1}` 等实际回读值。不得将写请求复制成回读值。没有平台回读的本地检查使用文件复核位置。任一条目可附 `sha256`，此时 `ref` 须为原件绝对路径，摘要不符则拦截。脚本输入用 UTF-8 和规范化字段，MCP 实参须按现场 schema 转换。

## 清单

requirement、design、dev-task、writeback、upload、close、create 和非开发工时均附 recovery_manifest。requirement 及 104 只用需求，design 写前只需需求，设计定稿及后续动作还需同形的 technical-design.md。缺少业务结论、未通过对应文档校验或仍有阻塞项时 final 不得标 true。

```json
{
  "run": "本次运行", "task": "T-demo", "story": "S-demo", "version": "v1",
  "excluded": [{"path": "被排除的绝对路径", "reason": "失效依据"}],
  "requirements.md": {
    "path": "定稿绝对路径", "sha256": "文件原始字节摘要", "source_task": "来源任务号",
    "story": "S-demo", "version": "v1", "basis": "本轮有效性依据", "final": true
  }
}
```

## 各动作附加值

| 动作 | 写前顶层值 | 写后 readback 附加值 |
| --- | --- | --- |
| requirement、design | 清单 | 复核清单，设计追加定稿 |
| dev-task | 清单 | 顶层 drafts 数组，每项含 change、name、description、acceptance |
| writeback | sha256、current_sha256（空字段传空串），覆盖不同值需 overwrite_ref | 字段原文按 UTF-8 计算的 sha256 |
| upload | sha256、field_sha256 | 下载 sha256、name、file_id（字符串） |
| intake、create | fields 采用建单参数契约。create 先通过同一草稿的 check_handoff.py，设计来源另附 field_sha256、attachment_sha256 | number 和逐项核对的 fields，开发提效用实际回读代码 |
| bind | template 含 name、flowCode、taskTypes 数字数组、matches 匹配数 | flowCode |
| start | status 为 0 | status 为活动状态 |
| close、workload | workload，设计来源另附 field_sha256、attachment_sha256 | date、registered_hours，关闭还要 status |
| release、finish | fields 含五个开发字段及产品必填项。finish 增加 confirmed_fields、efficiency_type_name 和 workload | fields，finish 还要 status、date、registered_hours |

workload 以任务和日期分组，示例为 `{"date":"2026-01-01","basis":"activity_estimate","activities":[{"description":"核对规则","hours":1.5}],"ledger_ref":"本日台账位置","registered_hours":1,"real_workload":0.5}`。有有效计时用 measured_active_time，否则按已完成活动以半小时估算并标 [推断]。写前 registered_hours 是当天同范围已登记值，写后是重新查询的当日累计。零差额跳过登记。

关闭或启动明确拒绝时 after 不会返回成功。仅 [交接回执](receipt.md) 规定的例外可记录原始拒绝，核实独立工时后走警告分支。其他未通过的门禁不允许降级。
