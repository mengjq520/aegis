---
name: principle-execution-template
description: "Apply when deriving and creating Dev Hub development tasks from a design. Split by design change point, bind the required execution template, then start and read back."
disable-model-invocation: true
---

# Bind the Execution Template

开发任务的粒度和流程绑定决定后续能否被独立验证与放行。

- 按设计里不同的变更点拆出彼此可独立验证的开发任务。不建含糊的兜底任务。
- 每个新建的开发任务必须绑定 `Aegis ·【开发】常规需求开发`。用产品查询到的 `flowCode`，并确认它支持任务类型 `2`。
- 支持回读时回读绑定。执行列表 API 不可用时，保留绑定响应，并说明无法回读。
- 尝试启动并回读状态。前置任务仍阻止激活时，任务保持待办，并如实报告被拒原因。
