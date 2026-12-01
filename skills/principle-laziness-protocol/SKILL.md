---
name: principle-laziness-protocol
description: "在重构、评估 diff 规模，或想要新增抽象、层级或信号透传时应用。优先删除代码，采用能解决问题的最小改动。"
disable-model-invocation: true
---

# 惰性协议

- **收拢决策。** 不要在多处重复同一判断。将其收敛至单一事实来源，并将结果作为简单标志位传递。
- **最小化 diff。** 仅做能解决问题的最小改动。更少的代码行数胜过“优雅”的样板代码。