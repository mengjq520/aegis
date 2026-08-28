---
description: 按质量、安全和性能维度进行代码审查
argument-hint: [审查目标，默认当前 git diff]
---

按 `.claude/workflows/review.yml` 执行，固定传入 `profile=code-readonly`，将 `$ARGUMENTS` 作为 `target`。
