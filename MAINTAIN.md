# 维护者手册（Aegis Platform）

> 本仓库按**维护者模式**组织：你在源目录编辑，用 `bin/aegis` 同步到 `.claude/` 并校验。  
> 在业务项目里安装配置见 [USAGE.md § 线路 B](USAGE.md#线路-b在业务项目里消费-aegis)。

## 1. 首次克隆

```bash
cd aegis-platform
chmod +x bin/aegis hooks/*.sh scripts/*.sh 2>/dev/null || true
./scripts/maintainer-setup.sh
```

等价于：`bin/aegis sync` → `bin/aegis validate` → `bin/aegis build --force`（生成 `dist/`，满足 eval 一项检查）。

用 **Claude Code** 打开**仓库根目录**（必须含 `.claude/settings.json`）。

## 2. 目录职责（只改「源」）

| 目录 | 角色 | 维护者是否直接改 |
| --- | --- | --- |
| `agents/` | 子代理定义 | ✅ |
| `skills/` | 技能包；core 列表见 `install-manifest.json` | ✅ |
| `hooks/` | Hook 脚本 | ✅ |
| `workflows/` | Workflow YAML **唯一源** | ✅ |
| `rules/` | Cursor 规则源 | ✅ |
| `scripts/` | bootstrap、test-workflows、run-eval | ✅ |
| `eval/cases.json` | 政策回归用例 | ✅ 谨慎增删 |
| `.claude/settings.json` | hooks 注册 + permissions | ✅ |
| `.claude/workflows/*.js` | Dynamic Workflow（含并行审查） | ✅ |
| `.claude/commands/` | Slash 命令 | ❌ 由 `bin/aegis sync` 生成 |
| `.claude/agents/` | 本仓 dogfood | ❌ sync 自 `agents/` |
| `.claude/skills/` | 本仓 dogfood（仅 core） | ❌ sync 自 `skills/` |
| `dist/` | 构建产物 | ❌ 仅 `bin/aegis build` |
| `references/gstack/` | 第三方参考 | ❌ 本地副本，不入 git |

**禁止出现**（`bin/aegis validate` 会拦）：根目录 `settings.json`、`commands/` 镜像、`.claude/hooks/`、`.claude/hooks.json`。


## 2.5 Workflow：和图上教程的区别

很多教程写的是 **`.claude/workflows/*.yml` + `/workflow run <name>`**；**Aegis 不是这样设计的**，所以你会觉得「按图做了却对不上」。

| 维度 | 图上常见说法 | Claude Code 官方（Dynamic Workflow） | **Aegis（本仓库）** |
| --- | --- | --- | --- |
| 定义位置 | `.claude/workflows/*.yml` | `.claude/workflows/*.js` | **`workflows/*.yml`（仓库根，源）** |
| 触发方式 | `/workflow run <name>` | `/workflows` 面板 + JS 内 `agent()` / `parallel()` | **`/<name>`**，如 `/add-agent` |
| YAML 是否被 Claude 直接执行 | 暗示会 | 否 | **否**；YAML 是蓝图，供 Agent 按步骤执行 |
| `bin/aegis sync` | 未提及 | — | 生成 `.claude/commands/`，**不会**把 yml 拷到 `.claude/workflows/` |

### 命令对照（易错）

| 图上/直觉 | Aegis 正确做法 |
| --- | --- |
| `/workflow list` | 在 Claude Code 看 **Slash 列表**（`/create-feature` 等），或 `ls .claude/commands` |
| `/workflow run add-agent` | **`/add-agent`**（先 `bin/aegis sync`） |
| 在 `.claude/workflows/` 找 `add-agent.yml` | **没有**；源文件在 `workflows/add-agent.yml`，执行靠 `.claude/commands/add-agent.md` |

### 目录分工

- **`workflows/`（根）**：维护者编辑的 YAML **唯一源**。
- **`.claude/commands/`**：`bin/aegis sync` 根据 bootstrap 生成的 Slash 命令（**实际入口**）。
- **`.claude/workflows/*.js`**：仅少数 **Dynamic Workflow**（如 `aegis-code-review.js` 并行审查），不是每个 YAML 都有对应 js。

若本机 Claude Code 有 **`/workflows`（复数）**，那是官方 JS 编排运行面板，与 Aegis 根目录 YAML 源仍是两套东西。详见 [workflows/README.md](workflows/README.md)。


## 3. 日常循环

```bash
# 1) 改 agents / workflows / hooks / skills 等
# 2) 同步 + 校验（提交前必跑）
bin/aegis sync
bin/aegis validate
```

| 改动类型 | 额外注意 |
| --- | --- |
| 新增/改 workflow | 改 `workflows/<name>.yml`，更新 `workflows/README.md` 表，必要时改 `scripts/bootstrap-workflows.py` 的 `COMMANDS` |
| 新增 Slash 对应 JS | 改 `.claude/workflows/<name>.js`，README 表填 JS 列 |
| 改 hook | 改 `hooks/*.sh` + 确认 `.claude/settings.json` 已注册 |
| 改策略条文 | **只**改 `CLAUDE.md` 的 `<policy id="aegis-platform-policy">` |
| 改 Cursor 规则 | 改 `rules/*.md`，同步 `.cursor/rules/*.mdc` 或 `bin/aegis build` |

## 4. 本仓 Claude Code 自测

| Slash | 用途 |
| --- | --- |
| `/validate-assets` | Schema + `bin/aegis validate` |
| `/sync-hooks` | hooks 与 settings 一致性 |
| `/code-review` | 并行审查（`aegis-code-review.js`） |
| `/create-feature` | 功能闭环 workflow |
| `/fetch-tasks` | dev-hub（需 MCP key） |

dev-hub：`.mcp.json` + 环境变量 `HUNDSUN_DEVOPS_ACCESS_KEY`。

## 5. CLI 速查（维护者）

| 命令 | 作用 |
| --- | --- |
| `bin/aegis sync` | bootstrap → `.claude/commands`；agents；core skills |
| `bin/aegis validate` | test-workflows + eval |
| `bin/aegis build --force` | `dist/claude`、`dist/cursor/rules` |
| `bin/aegis install --dry-run` | 预览装到 `~/.claude`（给消费者） |

## 6. 子代理一览

见 [agents/README.md](agents/README.md)。当前 6 个：`code-reviewer`、`security-reviewer`、`performance-reviewer`、`architecture-reviewer`、`code-simplifier`、`research`。

## 7. 技能与安装边界

- **core**（默认 sync 到 `.claude/skills` 且 `install` 安装）：见 `skills/install-manifest.json`
- **optional**（仅 `bin/aegis install --optional`）：dataset-method-analyzer、playwright-cli 等
- 已删除 `document-skills/`，勿恢复

详见 [skills/README.md](skills/README.md)。

## 8. 校验两层

| 层 | 脚本 | 测什么 |
| --- | --- | --- |
| 结构 | `scripts/test-workflows.py` | YAML/commands/JS 映射、hooks 冒烟、`.claude` dogfood、无冗余路径 |
| 政策 | `scripts/run-eval.py` | `eval/cases.json` 23 条不变量 |

## 9. 发布给消费者

```bash
bin/aegis sync
bin/aegis validate
bin/aegis build --force
bin/aegis install --dry-run
bin/aegis install              # 用户本机 ~/.claude
```

Cursor 规则：分发 `dist/cursor/rules/` 到业务项目的 `.cursor/rules/`。

## 10. 相关文档

| 文件 | 内容 |
| --- | --- |
| [SCHEMA.md](SCHEMA.md) | frontmatter 规范 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | 提交清单 |
| [USAGE.md](USAGE.md) | 维护者 + 消费者完整说明 |
