---
name: principle-exclude-invalid
description: "Apply when a Dev Hub candidate artifact contradicts the authoritative requirement, is empty, a placeholder, or not finalized."
disable-model-invocation: true
---

# Exclude Invalid

与权威需求矛盾的产物必须标记为无效并排除。

- 逐一核对编号、范围、验收条件、目标版本。
- 检查文件可读、非空、无占位内容、状态已定稿。
- 无效设计不得作为设计上下文，也不得进入写回正文。
- 其余来源按定稿或有效状态，以及是否被后续有效版本取代排序，自动采用最近的有效版本，不因时间较新而采用无效产物。