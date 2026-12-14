---
name: principle-one-source
description: "Apply when design or write-back is about to consume requirement or design text."
disable-model-invocation: true
---

# One Source

设计与回填写入只能消费唯一的 `recovery_manifest`。

清单至少记录：当前运行，目标 Dev Hub 任务，关联需求，被排除的无效产物，采用的来源任务或运行，`requirements.md` 与 `technical-design.md` 的绝对路径，目标版本，有效性依据，文件 SHA-256。

- 多候选时，选同一交付链中最近且有效、未被后续有效版本取代的产物。
- 不得要求用户在可判定的候选间选择。
- 用 **arena** 得到的多个设计只是草稿，选定并定稿后才可登记进清单。