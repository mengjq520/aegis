---
name: principle-verify-around-writes
description: "在任何 Dev Hub 平台写入、完成标记或阶段放行前后应用。写前凭已核实证据过门禁，写后回读。"
disable-model-invocation: true
---

# Verify Around Writes

平台写入对外可见，写错需人工纠正，前后各验一次。**principle-ground-before-act** 管采信前，**principle-prove-it-works** 管产出后，本条管写入前后。

- 写前只凭 `[已核实]` 证据；逐项核对实际来源与当前任务的关联。证据清单与待写正文分离，格式通过不证明事实真实；`[推断]` 与 `[未知]` 不作为写入、完成标记或放行依据。
- 写后以回读判断成败，不凭写入返回值。结果未知先查询，不换通道重复写。
- 部分成功保留已成功回执，恢复时从实际状态继续，不重复关闭、登记或建单。

写前校验器见 `../aegis-mode/references/dev-hub-closeout.md` 的「门禁校验器」。
