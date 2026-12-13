# 动作回执

在项目的本次运行目录中保存每项动作的 JSON，避免提交到版本库。安装根是业务项目的 .claude。先从当前查询结果填入真实值，写前执行 `python3 "<安装根>/skills/dev-hub-task-handoff/scripts/check_gate.py" before <动作> <回执.json>`。写后保持原始预期值，增加 readback 并更新 evidence 的快照和摘要，以 after 重跑。退出 0 仅表示本地数据一致，退出 2 则停止依赖动作。检查器不访问平台，不证明来源真实性，也不拦截宿主直接调用的 MCP。主会话必须核实证据原件。

以下是写前数据形状，示例值不能用作证据。只读分析不需要写授权。task 是当前操作的任务号，intake 建单前使用故事号，create 使用来源任务号。回读中的 task 沿用当前操作的关联号，新增任务的实际业务号另填 number。切换到 bind、start 时 task 与 type 换成目标任务的值。

```json
{
  "action": "start", "task": "T-demo", "type": 103, "story": "S-demo", "version": "v1",
  "status": 0,
  "evidence": {"label":"[已核实]","ref":"/run/T-demo-start-proof.json","sha256":"原始文件摘要"}
}
```

每个动作保存一份 UTF-8 JSON 证据快照。写前至少保存下例前两行字段。含清单的动作在快照内增加 document_sha256，取本步所核定稿的摘要（设计前为需求，设计后为设计稿），写后另存完整快照，保留原件。source 和 authorization 记录可定位的原始工具结果、授权指令，敏感凭证不落盘。只读的 requirement、design、dev-task 无需 authorization 或 written_at。dev-task 完成时快照和动作顶层都保存相同 drafts。

```json
{
  "action":"start","task":"T-demo","type":103,"story":"S-demo","version":"v1",
  "source":"任务详情原件位置","authorization":"本次授权原文位置",
  "written_at":"2026-01-01T09:00:00+08:00","observed_at":"2026-01-01T09:01:00+08:00",
  "readback":{"task":"T-demo","status":1}
}
```

after 的动作顶层 readback 必须与快照一致。时间带时区，回读不得早于写入。没有平台操作时记录实际文件复核时间。不得将请求复制成回读。MCP 实参按现场 schema 转换。

已完成的 create、bind、start、close、workload、writeback、upload 只读复核时，动作和快照均加 reused=true，只运行 after，省略授权及写入时间，保留实际复核时间。start 的原状态和回读须同为 1 或 4。复用的工时按已核平台账设置 registered_hours 等于活动合计、real_workload 为 0，禁止实际登记零工时。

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

设计文件的一级标题、设计类型、设计任务、需求编号、目标版本均须和当前任务匹配，source_task 填当前设计任务号。

## 各动作附加值

| 动作 | 写前顶层值 | 写后 readback 附加值 |
| --- | --- | --- |
| requirement、design | 清单 | 复核清单，设计追加定稿 |
| dev-task | 清单 | 顶层 drafts 数组，每项含 change、name、description、acceptance |
| writeback | sha256、current_sha256（空字段传空串），覆盖不同值需 overwrite_ref | 字段原文按 UTF-8 计算的 sha256 |
| upload | sha256、field_sha256 | 下载 sha256、name、file_id（字符串） |
| intake、create | fields 采用建单参数契约。create 先通过同一草稿的 check_handoff.py，设计来源另附 field_sha256、attachment_sha256 | number 和逐项核对的 fields，开发提效用实际回读代码 |
| bind | template 含 name、flowCode、taskTypes 数字数组、matches 匹配数 | flowCode、product_no |
| start | status 为 0 | status 为活动状态 |
| close、workload | workload，设计来源另附 field_sha256、attachment_sha256 | date、registered_hours，关闭还要 status 和 product_no |
| release、finish | fields 含五个开发字段及产品必填项。finish 增加 confirmed_fields、efficiency_type_name 和 workload | fields，finish 还要 status、date、registered_hours |

workload 以任务和日期分组，示例为 `{"date":"2026-01-01","basis":"activity_estimate","activities":[{"description":"核对规则","hours":1.5}],"ledger_ref":"本日台账位置","registered_hours":1,"real_workload":0.5}`。有有效计时用 measured_active_time，否则按已完成活动以半小时估算并标 [推断]。写前 registered_hours 是当天同范围已登记值，写后是重新查询的当日累计。零差额跳过登记。

关闭或启动明确拒绝时 after 不会返回成功。仅 [交接回执](../../dev-hub-task-handoff/references/receipt.md) 规定的例外可记录原始拒绝，核实独立工时后走警告分支。其他未通过的门禁不允许降级。
