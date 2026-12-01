---
name: principle-authority-order
description: "Apply when a Dev Hub fact is needed and sources disagree, or an anchor field is missing."
disable-model-invocation: true
---

# Authority Order

先确定当前任务、目标版本、阶段与完成条件，只读取当前步骤需要的资料。任务身份、状态和版本查当前任务详情；需求范围和验收条件查关联需求；仓库现状查 Git；历史成果先核验关联、版本与有效性。用户明确指令优先，资料冲突时按各来源职责核对更新依据。

- 裁决顺序（按实际约定调整）：用户明确指令，当前任务详情，权威需求，目标版本 Git 现状，svn 文档，历史成果。
- 同级冲突，核对各来源的更新依据，自行裁决并记录。
- svn 文档只作设计依据，不覆盖权威需求，使用前核对修订号和定稿状态。
- 与 **principle-guard-the-context-window** 配合，只读当前步骤需要的资料。