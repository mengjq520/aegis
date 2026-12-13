---
name: principle-authority-order
description: "Apply when a Dev Hub fact is needed and sources disagree, or an anchor field is missing."
disable-model-invocation: true
---

# Authority Order

先确定当前任务、目标版本、阶段与完成条件，只读取当前步骤需要的资料。任务身份、状态和版本查当前任务详情；需求范围和验收条件查关联需求；仓库现状查 Git；历史成果先核验关联、版本、有效性及来源独立性。用户明确指令优先，资料冲突时按各来源职责核对更新依据。

同级冲突优先核对正式确认、更新依据及适用范围。AI 回填、复制描述与同稿派生的设计按同源计，不能互证。历史结论仅供查疑，重新分析先读原件。源码证明对应版本现状，SVN 须核对修订号和定稿状态。无法裁定的业务事实保留未决。
