---
name: principle-efficiency-method
description: "Apply when creating a Dev Hub development task or closing any Dev Hub task that needs an efficiency method. Set the method the flow requires and read it back."
disable-model-invocation: true
---

# Set the Efficiency Method

提效方式是任务的必填事实，建单时就设对，事后回读确认。

- 每个新建的开发任务，提效方式必须是 `AIGC-开发辅助【其他工具】`。任务列表暴露 `aigcAssistOtherTools` 字段时，回读核对。
- 其他类型的任务，按其适用的流程选择方式，不套用开发任务的值。
