# Agents（源目录）

维护者只改本目录；`bin/aegis sync` 会同步到 `.claude/agents/`。

| 文件 | 用途 |
| --- | --- |
| `code-reviewer.md` | 代码质量审查（Clean Code、最佳实践） |
| `security-reviewer.md` | OWASP / 注入 / 权限 |
| `performance-reviewer.md` | 性能与复杂度 |
| `architecture-reviewer.md` | 模块依赖、扩展性 |
| `code-simplifier.md` | 精简建议（只读） |
| `research.md` | 技术调研输出 |

并行审查入口：`/code-review` → `aegis-code-review.js` 同时调用 quality / security / perf 三个维度。

规范见 [SCHEMA.md](../SCHEMA.md) 的 `type: agent`。
