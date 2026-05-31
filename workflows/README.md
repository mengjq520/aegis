# Workflows（YAML 唯一源）

策略条文不写在 YAML 里，只引用 `CLAUDE.md` 的 `<policy id="aegis-platform-policy">`。

## 如何执行（维护者必读）

本目录的 `.yml` **不会**被 Claude Code 的 `/workflow run` 直接加载。

1. 在本目录编辑 `workflows/<name>.yml`（及必要时改 `scripts/bootstrap-workflows.py` 的 `COMMANDS`）。
2. 运行 **`bin/aegis sync`**。
3. 在 Claude Code 使用映射表中的 **Slash 列**（如 `/add-agent`），**不是** `/workflow run add-agent`。
4. **不要**在 `.claude/workflows/` 下找同名 `.yml`；该目录只有部分 **`.js`** Dynamic Workflow。

与图上教程的区别见 [MAINTAIN.md § 2.5](../MAINTAIN.md#25-workflow和图上教程的区别)。

## 字段

| 字段 | 含义 |
| --- | --- |
| `name` | 显示名 |
| `description` | 用途 |
| `input` | 参数 |
| `steps` | 步骤（`run` 为 Agent 指令） |

## 映射表

| 文件 | Slash | JS |
| --- | --- | --- |
| create-feature.yml | `/create-feature` | create-feature.js |
| validate-assets.yml | `/validate-assets` | validate-assets.js |
| sync-hooks.yml | `/sync-hooks` | sync-hooks.js |
| code-review.yml | `/code-review` | aegis-code-review.js |
| architecture-review.yml | `/architecture-review` | — |
| fetch-tasks.yml | `/fetch-tasks` | — |
| decompose-task.yml | `/decompose-task` | — |
| submit-task.yml | `/submit-task` | — |
| add-agent.yml | `/add-agent` | — |
| add-skill.yml | `/add-skill` | — |
| git-commit.yml | `/git-commit` | — |

## 维护者命令

```bash
bin/aegis sync
bin/aegis validate
```

`aegis-code-review.js` 等由维护者手改；bootstrap 仅覆盖 create-feature / validate-assets / sync-hooks 三个 JS 模板。
