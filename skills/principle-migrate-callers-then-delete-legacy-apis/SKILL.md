---
name: principle-migrate-callers-then-delete-legacy-apis
description: "适用于引入新内部 API 时仍存在旧调用方的场景。在同一批次内完成调用方迁移并删除旧 API，而非保留兼容层。"
disable-model-invocation: true
---

# 迁移调用方后删除旧 API

- 更新测试以断言新契约，并删除仅保护重构前实现细节的测试

**适用场景：**
- 无外部用户依赖向后兼容性
- 项目能够承受协调一致的破坏性变更
- 新 API 属于代码简化或重构工作的一部分