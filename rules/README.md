# Rules

`rules/` 是 Claude Code 项目规则层，用来让 Claude 在日常编辑中持续遵守项目边界。路径型规则通过 frontmatter 的 `paths` 按文件匹配加载，常驻规则不设置 `paths`。

## 当前 Rule

| 文件                | 作用                                             |
| ------------------- | ------------------------------------------------ |
| `code-style.md`     | 文档、YAML、Shell、Python 等资产的编码和风格约束 |
| `api.md`            | dev-hub MCP 与任务系统集成边界                   |
| `git-convention.md` | Git 提交信息、分支和提交闸门约束                 |

## 设计边界

Rule 写稳定、跨任务的约束；临时任务步骤写在 Workflow；可调用能力写在 Skill；专家判断写在 Agent。
