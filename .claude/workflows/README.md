# `.claude/workflows/` — Dynamic Workflow（JavaScript）

本目录 **不是** 图上教程里那种「放 YAML + `/workflow run`」的位置。

## 这里有什么

- 仅 **`.js`** 文件：Claude Code **Dynamic Workflow**（`agent()`、`parallel()`、`phase()` 等）。
- 当前 4 个：`create-feature.js`、`validate-assets.js`、`sync-hooks.js`、`aegis-code-review.js`。
- **没有** `add-agent.yml` 等 YAML；那些在仓库根目录 [`workflows/`](../../workflows/)。

## 其余流程怎么跑

| 类型 | 位置 | 触发 |
| --- | --- | --- |
| 大多数流程 | `workflows/*.yml`（源） | `bin/aegis sync` → [`.claude/commands/`](../commands/) → **`/<name>`** |
| 并行审查等 | 本目录 `*.js` | `/code-review` 等（见 [workflows/README.md](../../workflows/README.md)） |

若终端里有 **`/workflows`（复数）**，是官方运行面板，管理的是 JS 编排，与根目录 YAML 源无关。

## 维护

- 改 JS：直接编辑本目录对应文件。
- 改流程步骤说明：改根目录 `workflows/<name>.yml`，再 `bin/aegis sync` 更新 Slash 命令。
