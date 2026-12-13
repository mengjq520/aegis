---
name: principle-verify-around-writes
description: 回写、上传、变更状态或放行前后使用。
disable-model-invocation: true
---

# Verify Around Writes

写前把目标、授权、来源和拟写内容逐项对到本轮 [已核实] 的证据。推断与未知只用于指导补查。估算工时要保留估算标签，核实完成活动和计费依据，不能宣称实测。

写后重新查询同一对象，逐项比对预期值。调用成功只能证明请求已受理。结果未知先回查，无法确认则保留已成功部分并暂停依赖步骤。恢复时复用相符结果，禁止盲目重发。
