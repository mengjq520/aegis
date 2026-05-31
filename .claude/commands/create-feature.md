---
description: 建立新功能的标准流程（需求 → 实现 → 测试 → 审查）
argument-hint: [功能名称或任务简述]
---

按 `workflows/create-feature.yml` 执行；策略见 CLAUDE.md policy block (aegis-platform-policy)。

1. 分析需求：围绕 $ARGUMENTS 阅读 SCHEMA.md、README.md、CLAUDE.md
2. 实现功能：最小改动；跑 `python3 scripts/test-workflows.py`
3. 测试：必须跑 test-workflows + 可选 `python3 scripts/run-eval.py`
4. 审查：按 `agents/code-reviewer.md` 输出 P0/P1/P2

Dynamic Workflow: `create-feature.js`
