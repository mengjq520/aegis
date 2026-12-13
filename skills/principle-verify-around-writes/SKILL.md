---
name: principle-verify-around-writes
description: 平台写入或节点放行前后核实结果。
disable-model-invocation: true
---

# Verify Around Writes

写前用本轮已核实的证据核对目标、授权、来源和拟写值。按已完成活动估算的工时标为 [推断]。

写后回查同一对象，逐项比对预期。结果未知先查再决定，已匹配的动作直接复用。仍无法确认时保留成功回执，暂停依赖步骤。
