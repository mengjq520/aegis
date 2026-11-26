---
disable-model-invocation: true
name: nfr-architecture
description: ARC-08 非功能需求架构。基于前置 requirements.md 与 architecture-diff.md，输出 nfr.md（性能、安全、可用、可观测、容量），不编造指标。
---

# nfr-architecture

先读 [架构节点共同契约](../../workflows/policies/architecture-node-contract.md) 的执行条款。本节点只产出 `nfr.md`。

## 输入

- `requirements.md`
- `architecture-diff.md`
- 当前任务已给出的可核实配置或容量数据

缺任何一份就停，并标待确认。不凭标题补指标。

## 步骤

1. 从需求里摘出已经写明的性能、安全、可用、可观测、容量条目。每条记下出处。
2. 用 `architecture-diff.md` 核对这些条目是否落在本次变更范围。范围外的条目标未涉及。
3. 配置或数据里能核对的数字写入 `nfr.md`，并写来源路径。对不上的标待确认，不改成新数字。
4. 回读 `nfr.md`。没有写出的文件不能报完成。

## 交付

`nfr.md` 至少包含：任务编号、五类条目、每条的来源或待确认、本次变更是否触及。
