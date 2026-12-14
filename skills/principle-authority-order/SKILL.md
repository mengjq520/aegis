---
name: principle-authority-order
description: "在需要事实而多源冲突、即将消费上游产物或缺少锚点字段时应用。按来源职责裁决，排除无效产物。"
disable-model-invocation: true
---

# Authority Order

先定当前任务、目标版本、阶段与完成条件，配合 **principle-guard-the-context-window** 只读本步所需资料。用户明确指令优先。资料冲突时按来源职责核对更新依据，任务身份、状态与版本查任务详情，范围与验收查关联需求，代码现状查 Git，历史成果先验关联、版本与有效性。

- 与权威需求矛盾的产物标为无效并排除，不作设计上下文，不入写回正文。
- 设计与写回只消费唯一的 `recovery_manifest`。

裁决顺序、无效排除与候选选择见 `../aegis-mode/references/dev-hub-recovery.md`。
