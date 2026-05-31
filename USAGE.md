# Aegis Platform 使用指南

> **维护者**：日常操作请以 [MAINTAIN.md](MAINTAIN.md) 为准；本文档含消费者线路。

本仓库是**智能体配置源仓**，不是业务应用。用法分两条线，可同时使用：

| 线路          | 你是谁                       | 打开哪个目录                | 核心命令                      |
| ------------- | ---------------------------- | --------------------------- | ----------------------------- |
| **A. 维护者** | 改 agent/skill/hook/workflow | `aegis-platform/` 根目录    | `bin/aegis sync` / `validate` |
| **B. 消费者** | 在业务项目里写代码           | 业务项目 + 全局 `~/.claude` | `bin/aegis install`           |

详细架构见 [README.md](README.md)，资产规范见 [SCHEMA.md](SCHEMA.md)，贡献流程见 [CONTRIBUTING.md](CONTRIBUTING.md)。

---

## 线路 A：维护 Aegis 平台（本仓库）

### A1. 一次性准备

```bash
cd /path/to/aegis-platform
bin/aegis sync
bin/aegis validate
```

用 **Claude Code** 打开本仓库根目录（不要只打开子目录）。Claude 会加载：

- `.claude/settings.json` — hooks、Bash 权限
- `.claude/commands/` — Slash 命令（由 `workflows/` 生成）
- `.claude/agents/` — 6 个子代理（sync 自 `agents/`）
- `.claude/skills/` — core 技能 12 个（见 `skills/install-manifest.json`）
- `CLAUDE.md` — 项目策略 `<policy id="aegis-platform-policy">`

**dev-hub MCP（可选）**：拉任务/提单需要。在 shell 配置：

```bash
export HUNDSUN_DEVOPS_ACCESS_KEY="你的 key"
```

配置见根目录 `.mcp.json`。无 key 时 `/fetch-tasks`、`/submit-task` 会失败，其余命令仍可用。

### A2. 日常维护流程

```
改源文件 → bin/aegis sync → bin/aegis validate →（Claude 里验证 Slash）
```

| 要改什么       | 编辑（唯一源）                             | 不要改                                    |
| -------------- | ------------------------------------------ | ----------------------------------------- |
| 策略/红线/例外 | `CLAUDE.md` 的 `<policy>`                  | 在 hooks/commands 里重复写全文            |
| 子代理         | `agents/<name>.md`                         | `.claude/agents/`（sync 生成）            |
| 技能           | `skills/<name>/` + `install-manifest.json` | 随意往 core 里塞 optional                 |
| Hook 脚本      | `hooks/*.sh`                               | `.claude/hooks/` 包装目录                 |
| Hook 注册      | `.claude/settings.json`                    | 根目录 `settings.json`（已废弃）          |
| 流程说明       | `workflows/<name>.yml`                     | `.claude/commands/*.md`（bootstrap 覆盖） |
| 多 Agent 编排  | `.claude/workflows/<name>.js`              | —                                         |
| Cursor 规则    | `rules/<topic>.md`                         | 手改 `.mdc` 而不更新源                    |

### A3. 在本仓用 Slash 命令（Claude Code）

**Aegis 不使用 `/workflow run <name>`。** 每个 `workflows/<name>.yml` 对应一个 **`/<name>`** Slash（由 `bin/aegis sync` 生成到 `.claude/commands/`）。例如 `workflows/add-agent.yml` → `/add-agent`，而非 `/workflow run add-agent`。说明见 [MAINTAIN.md § 2.5](MAINTAIN.md#25-workflow和图上教程的区别)。

| 命令                       | 用途                                              |
| -------------------------- | ------------------------------------------------- |
| `/fetch-tasks`             | 从 dev-hub 拉待办（MCP + dev-morning-task-fetch） |
| `/decompose-task RW-xxxxx` | 分解任务单（devhub-task-decomposer）              |
| `/submit-task`             | 更新任务单（全局 update-task-info + MCP）         |
| `/create-feature`          | 需求→实现→测试→审查（Dynamic Workflow）           |
| `/code-review`             | 并行质量/安全/性能审查（aegis-code-review.js）    |
| `/architecture-review`     | 架构审查                                          |
| `/git-commit`              | 按规范提交（git-commit-workflow）                 |
| `/validate-assets`         | 资产 Schema + `bin/aegis validate`                |
| `/add-agent` `/add-skill`  | 新增资产模板流程                                  |
| `/sync-hooks`              | 校验 hooks 与 settings 一致                       |

**维护者典型一天：**

1. `/fetch-tasks` 看任务
2. 改 `workflows/` 或 `agents/`
3. `bin/aegis sync && bin/aegis validate`
4. `/code-review` 或 `/validate-assets` 自测
5. 你明确要求时再 `git commit`（hook 会提醒 staged）

### A4. 自动约束（hooks）

- 改 `agents/`、`skills/` 等 → 提醒 `bin/aegis validate`
- 写 `.xml` → 禁止直写，需 `xml-encoding-safe-edit`（全局 skill）
- `git commit` → 提醒是否已 `git add`
- Session 开始/compact → 展示状态与 policy 摘要

### A5. 提交前检查（维护者必跑）

```bash
bin/aegis sync
bin/aegis validate
```

等价于 `test-workflows.py`（结构+hooks 冒烟）+ `run-eval.py`（23 条政策回归）。见 [eval/cases.json](eval/cases.json)。

---

## 线路 B：在业务项目里消费 Aegis

目标：在 **XBRL/Java/其他业务仓** 里复用本平台的 agents、skills、审查流程，而不把源仓拷进业务项目。

### B1. 一次性：安装到全局 Claude

在 **aegis-platform 仓库** 执行：

```bash
bin/aegis build --force          # 可选：生成 dist/ 再安装
bin/aegis install --dry-run      # 预览
bin/aegis install                # → ~/.claude/agents + ~/.claude/skills (core)
bin/aegis install --optional     # 额外 optional skills
```

安装内容（core 默认）：

- **Agents**：`code-reviewer`、`security-reviewer`、`performance-reviewer`、`architecture-reviewer`、`code-simplifier`、`research`
- **Skills**：见 `skills/install-manifest.json` 的 `core` 列表（dev 任务、git-commit、docx/pdf 等）

**不会**自动安装：本仓的 hooks、Slash commands、`.mcp.json`（这些跟具体项目绑定）。

### B2. 业务项目里还要做什么

#### Claude Code 打开业务项目时

1. **项目级 MCP**：把 dev-hub 等配置复制到业务项目的 `.mcp.json`（或用户级 MCP 配置），并设置 `HUNDSUN_DEVOPS_ACCESS_KEY`。
2. **项目 CLAUDE.md**：写业务背景；通用规则仍可用 `~/.claude/CLAUDE.md`。
3. **可选：项目级 agents**
   - 仅本项目特殊 agent：放在 `<业务项目>/.claude/agents/`
   - 与全局 `~/.claude/agents/` 并存，Claude 会合并加载。
4. **Hooks（可选）**
   - 若要在业务仓也拦 XML/提醒 validate：从本仓复制 `hooks/` + `.claude/settings.json` 中 hooks 段，或只复制需要的 hook 注册项。
   - 路径需改成业务项目内 `bash hooks/...`（cwd 为项目根）。

#### Cursor 打开业务项目时

```bash
# 在 aegis-platform 仓库
bin/aegis build --force
```

将 `dist/cursor/rules/*.mdc` 复制到业务项目的 `.cursor/rules/`，或在本仓维护 `rules/` 后手动同步 `.cursor/rules/`。

Cursor **没有** Slash commands / hooks，靠 Rules + 你在对话里 @ agent 说明。

### B3. 消费者在业务项目里的典型用法

| 你想做的事      | 推荐做法                                                                                             |
| --------------- | ---------------------------------------------------------------------------------------------------- |
| 代码审查        | Claude Code 对话：「用 code-reviewer 审查当前 diff」；或在本仓用 `/code-review` 后把习惯带到业务项目 |
| 拉 dev 任务     | 确保 MCP + `dev-morning-task-fetch` 已装，在业务项目说「我的待办」                                   |
| 分解 RW 单      | `devhub-task-decomposer` + 任务编号                                                                  |
| 提交任务单      | `update-task-info` skill（core）+ MCP                                                                  |
| 安全改 XML      | `xml-encoding-safe-edit`（core，见 `skills/`）                                                                        |
| 规范 git commit | 全局 `git-commit-workflow` 或本仓 `/git-commit` 的流程说明                                           |

### B4. 更新已安装的全局配置

Aegis 源仓有更新时：

```bash
cd aegis-platform
git pull
bin/aegis build --force    # 可选
bin/aegis install           # 覆盖 ~/.claude 对应目录
```

**注意**：`install` 会覆盖同名 agent/skill 目录，业务项目里不要改 `~/.claude` 里的文件，应回源仓改再 install。

---

## 两条线一起用（推荐工作方式）

你是平台作者，同时也在业务项目写代码：

```mermaid
flowchart LR
  subgraph maintain [线路 A: aegis-platform 仓]
    E[改 agents/skills/workflows]
    S[bin/aegis sync]
    V[bin/aegis validate]
    I[bin/aegis install]
  end
  subgraph consume [线路 B: 业务仓]
    C[Claude Code / Cursor]
    G[~/.claude 全局能力]
  end
  E --> S --> V --> I --> G
  G --> C
```

1. 在 **aegis-platform** 改配置 → `sync` → `validate` → `install` 推到全局。
2. 在 **业务项目** 直接用已装的 agents/skills，必要时给该项目加 `.mcp.json` 和 `.cursor/rules`。
3. 新 Slash / hook / workflow 只在源仓迭代；业务项目通过「对话引用 agent 名」消费，除非你把整个 `.claude` 复制进项目。

---

## CLI 速查

| 命令                           | 作用                                       | 常用场景                  |
| ------------------------------ | ------------------------------------------ | ------------------------- |
| `bin/aegis sync`               | bootstrap + `.claude/agents` + core skills | 改 workflow/agent 后      |
| `bin/aegis validate`           | 结构测试 + eval                            | 提交前、改 hook/policy 后 |
| `bin/aegis build --force`      | `dist/claude`、`dist/cursor/rules`         | 打包分发前                |
| `bin/aegis install`            | → `~/.claude`                              | 给消费者更新全局          |
| `bin/aegis install --project`  | 只刷新本仓 `.claude`                       | 与 sync 类似场景          |
| `bin/aegis install --optional` | 含 optional skills                         | 需要 playwright 等时      |
| `bin/aegis install --dist`     | 从 dist 安装                               | CI 或只发 dist 时         |
| `bin/aegis install --dry-run`  | 只打印将要复制的路径                       | 首次安装前                |

---

## 常见问题

**Q：Slash 命令在业务项目里没有？**  
A：Slash 来自本仓 `.claude/commands`，不会随 `install` 进全局。业务项目要么复制 commands + workflows JS，要么在对话里直接说「按 code-review workflow 执行」。

**Q：改了 `agents/` 但 Claude 在本仓没变化？**  
A：先 `bin/aegis sync`，确认 `.claude/agents/` 已更新。

**Q：`validate` 失败怎么办？**  
A：看终端 FAIL 的 case id（eval）或 test-workflows 段落；多为 policy 被删、Gradle 残留、`.claude` 未 sync。

**Q：eval 是测 AI 聪明吗？**  
A：不是。eval 是 23 条**文件/策略不变量**检查，见 [eval/cases.json](eval/cases.json)。

**Q：Cursor 和 Claude Code 分工？**  
A：Claude Code = Slash + hooks + agents + skills；Cursor = Rules + 你平时的 Agent 对话。平台两边都服务，但编排能力在 Claude Code 更完整。

---

## 相关文件

| 文件                           | 说明                              |
| ------------------------------ | --------------------------------- |
| `CLAUDE.md`                    | 本仓库 AI 策略（policy 唯一源）   |
| `SCHEMA.md`                    | Agent/Skill/Hook frontmatter 规范 |
| `skills/install-manifest.json` | core / optional 安装列表          |
| `workflows/README.md`          | YAML ↔ Slash ↔ JS 映射表          |
| `.claude/settings.json`        | Hooks + permissions               |
