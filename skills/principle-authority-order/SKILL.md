---
name: principle-authority-order
description: "Apply when a fact is needed and sources disagree, an upstream artifact is about to be consumed, or an anchor field is missing. Rule by source role, exclude invalid artifacts, and consume one recovery_manifest."
disable-model-invocation: true
---

# Authority Order

先确定当前任务、目标版本、阶段与完成条件，只读取当前步骤需要的资料。任务身份、状态和版本查当前任务详情；需求范围和验收条件查关联需求；仓库现状查 Git；历史成果先核验关联、版本与有效性。用户明确指令优先，资料冲突时按各来源职责核对更新依据。

- 裁决顺序（按实际约定调整）：用户明确指令，当前任务详情，权威需求，目标版本 Git 现状，svn 文档，历史成果。
- 同级冲突，核对各来源的更新依据，自行裁决并记录。
- svn 文档只作设计依据，不覆盖权威需求，使用前核对修订号和定稿状态。
- 与 **principle-guard-the-context-window** 配合，只读当前步骤需要的资料。

## 排除无效

与权威需求矛盾的产物必须标记为无效并排除。

- 逐一核对编号、范围、验收条件、目标版本。
- 检查文件可读、非空、无占位内容、状态已定稿。
- 无效设计不得作为设计上下文，也不得进入写回正文。
- 其余来源按定稿或有效状态，以及是否被后续有效版本取代排序，自动采用最近的有效版本，不因时间较新而采用无效产物。

## 单一清单

设计与回填写入只能消费唯一的 `recovery_manifest`。

清单至少记录：当前运行，目标 Dev Hub 任务，关联需求，被排除的无效产物，采用的来源任务或运行，`requirements.md` 与 `technical-design.md` 的绝对路径，目标版本，有效性依据，文件 SHA-256。用 `scripts/gate/check_manifest.py` 校验。

- 多候选时，选同一交付链中最近且有效、未被后续有效版本取代的产物。
- 不得要求用户在可判定的候选间选择。
- 用 **arena** 得到的多个设计只是草稿，选定并定稿后才可登记进清单。
