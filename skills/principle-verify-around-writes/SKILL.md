---
name: principle-verify-around-writes
description: "Apply before and after any Dev Hub platform write, completion mark, or stage release. Gate the write on verified evidence, then read it back."
disable-model-invocation: true
---

# Verify Around Writes

平台写入对外可见，写错了要靠人去纠正，所以前后各验证一次。**principle-ground-before-act** 管采信资料之前，**principle-prove-it-works** 管产物做完之后，本条管平台写入的前后。

- 写前只凭 `[已核实]` 证据。`[推断]` 和 `[未知]` 不进入回写、完成标记或放行。
- 写前运行 `scripts/gate/` 下对应的校验器：`check_manifest.py` 管 `recovery_manifest`，`check_fields.py` 管任务字段值，`check_evidence.py` 管证据标签；建单与放行前另跑 `dev-hub-task-handoff` 的 `check_handoff.py`。退出码非 0 不写入。校验器只验证数据一致，不证明输入为真，证据定位必须指向当前真实的工具回执。
- 写后回读实际状态，以回读而不是写入返回值判断成败。结果未知时先查询，不换传输方式重复写入。
- 部分成功时保留已成功的回执，恢复时从实际状态继续，不重复关闭、登记或建单。
