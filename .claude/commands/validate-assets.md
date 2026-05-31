---
description: 校验 agents/skills/rules/hooks 是否符合 Aegis Schema v1
argument-hint: [agent|skill|rule|hook|all]
---

按 `workflows/validate-assets.yml` 执行；策略见 CLAUDE.md policy block (aegis-platform-policy)。

1. **先跑** `bin/aegis validate` 或 `python3 scripts/test-workflows.py`（硬性门禁）
2. 再按 SCHEMA 分析 $ARGUMENTS（默认 all）资产 frontmatter
3. 输出通过/失败/警告报告

Dynamic Workflow: `validate-assets.js`
