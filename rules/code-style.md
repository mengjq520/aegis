---
name: code-style
type: rule
description: Aegis 平台资产与脚本的通用编码风格（YAML frontmatter、Shell、Markdown）
version: 0.1.0
status: draft
targets: [cursor]
globs: ["**/*.{md,yml,sh,py}"]
alwaysApply: false
priority: 40
---

# 编码风格

- 文本文件统一 UTF-8
- Shell：`set -euo pipefail`，中文注释可保留
- 资产 frontmatter 遵循 `SCHEMA.md`
- 策略条文只写在 `CLAUDE.md#policy`，不在 hooks/workflows 重复
