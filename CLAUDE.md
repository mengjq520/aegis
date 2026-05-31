# Aegis Platform（维护者上下文）

> 通用规则：`~/.claude/CLAUDE.md`。维护者操作见 [MAINTAIN.md](MAINTAIN.md)。

## 项目身份

本仓库 = 智能体**源仓** + CLI，不是 XBRL/金融业务项目。`xbrl-*`、Gradle 业务链路等视为历史残留。

## 单一策略源

<policy id="aegis-platform-policy">

### 编辑范围

- **可改**：`agents/`、`skills/`、`hooks/`、`rules/`、`workflows/`、`scripts/`、`.claude/settings.json`、`.claude/workflows/*.js`、文档。
- **不可手改**：`.claude/commands/`（`bin/aegis sync` 生成）、`.claude/agents/`、`.claude/skills/`（sync 镜像）。
- **禁止路径**：根 `settings.json`、`commands/` 镜像、`.claude/hooks/`、`.claude/hooks.json`。

### 工具边界

| 场景 | 做法 |
| --- | --- |
| 校验 | `bin/aegis validate` |
| dev-hub | MCP + 对应 skill |
| git commit | 仅用户明确要求；hook 失败新建 commit，不 amend |
| 改 `.xml` | `xml-encoding-safe-edit` skill |

### 审查

- 审查 agent 默认只报告不改代码。
- **例外**：用户要求修 P0；或只改元数据并通过 validate。

### 不适用

Gradle/Maven 业务链、`deploy.xml` 客服规则、`gstack:plan-*` 业务交付流。

</policy>

## 资产表

| 资产 | 源 | 运行时 |
| --- | --- | --- |
| Agent | `agents/` | `.claude/agents/`（sync） |
| Skill | `skills/` | `.claude/skills/`（core sync） |
| Hook | `hooks/` | `.claude/settings.json` |
| Workflow | `workflows/` | `.claude/commands/` + 可选 `.js` |
| Rule | `rules/` | `.cursor/rules/` |

## Must-call Skills

| 场景 | Skill |
| --- | --- |
| 任务单 | `update-task-info` + dev-hub MCP |
| XML | `xml-encoding-safe-edit` |
| git commit | `git-commit-workflow` |

## MCP

`dev-hub`：`.mcp.json`，需 `HUNDSUN_DEVOPS_ACCESS_KEY`。
