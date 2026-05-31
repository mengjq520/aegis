# Aegis Schema v1

> 所有 Agent / Skill / Rule / Hook / Command 资产的统一 frontmatter 元数据规范。
> 由 `bin/aegis validate` 强制校验（严格模式）。

## 设计原则

1. **YAGNI** — 最小可用集
2. **Base + 扩展** — 共用基础元数据 + 各类资产独有字段
3. **自描述 + 可校验** — description 同时给 AI 和人看；每个字段类型严格

---

## Base Schema（所有资产必填）

```yaml
---
name: code-reviewer          # ^[a-z][a-z0-9-]{1,29}$，全仓库唯一
type: agent                  # 枚举: agent | skill | rule | hook | command
description: |               # ≥ 20 字，含「触发场景 + 做什么」
  ...
version: 0.1.0               # semver
status: draft                # 枚举: draft | stable | deprecated
targets: [claude]            # 元素: claude | cursor

# === 可选 ===
authors: [mengjq]
tags: [review, quality]
created: 2026-05-24
updated: 2026-05-24
---
```

---

## 类型扩展字段

### `type: agent`

```yaml
tools: [Read, Glob, Grep, Bash]    # 必填，可用工具
maxTurns: 20                       # 可选，默认 30
model: claude-opus-4-7             # 可选，继承会话默认
permissions:
  allowWrite: false                # 可选，默认 true
```

### `type: skill`

```yaml
triggers:                          # 必填，自然语言触发短语
  - 我的待办
  - 拉任务
dependencies:                      # 可选
  mcp: [dev-hub]
  skills: []
entry: SKILL.md                    # 可选，默认 SKILL.md
scripts:                           # 可选
  - scripts/main.sh
```

### `type: rule`

```yaml
globs: ["**/*.java"]               # 必填，文件匹配模式
alwaysApply: false                 # 默认 false
priority: 50                       # 默认 50，越大优先级越高
```

### `type: hook`

```yaml
event: PreToolUse                  # 必填，Claude hook 事件
matcher: "Bash"                    # 可选
script: scripts/check-dangerous.sh # 必填，相对源路径
blocking: true                     # 可选，默认 false
```

### `type: command`

```yaml
slashName: "/review"               # 必填
prompt: |                          # 必填
  做 X Y Z
allowedTools: [Read, Grep]         # 可选
```

---

## 命名与目录约定

```
agents/<name>.md                    # 单文件
skills/<name>/SKILL.md              # 目录
skills/<name>/scripts/
skills/<name>/template/
rules/<name>.md
hooks/<name>.md                     # 元数据
hooks/scripts/<name>.sh             # 实际脚本
.claude/commands/<name>.md
```

| 项 | 规则 |
| --- | --- |
| 文件名 | 必须 == `name` 字段（kebab-case + `.md`）|
| `name` | `^[a-z][a-z0-9-]{1,29}$` |
| 禁止数字前缀 | ❌ `1.doc-generator.md` 不允许；排序用 `priority` 字段 |

---

## 校验规则（严格模式）

| 级别 | 触发条件 | 后果 |
| --- | --- | --- |
| ❌ Error | 必填字段缺失 / 格式不合规 / 重名 / 文件名 ≠ `name` | `aegis install` 拒绝；`aegis validate` 非零退出 |
| ⚠️ Warning | `description` < 20 字 / `status: draft` 被显式安装 / `version: 0.x` 标记 stable | 提示，不阻断 |
| ℹ️ Info | 缺 `authors` / `tags` / `created` | 仅信息 |

---

## 跨工具编译：Agent → Cursor Rule 退化

Cursor 没有 Claude Code subagent 机制。若 `type: agent` 且 `targets` 含 `cursor`，编译为 Cursor Rule：

```
源：agents/code-reviewer.md       (type: agent, targets: [claude, cursor])
↓
编译产物 1：dist/claude/agents/code-reviewer.md
编译产物 2：dist/cursor/rules/code-reviewer.mdc  (退化为 rule)
```

退化映射：

| Agent 字段 | Cursor `.mdc` 处理 |
| --- | --- |
| `description` | 注入到 `.mdc` body 开头作为 agent 说明 |
| `tools` | 忽略（Cursor rule 无对应概念） |
| System prompt body | `.mdc` body 主体 |
| (新增) `globs: ["**/*"]` | 默认匹配所有 |
| (新增) `alwaysApply: false` | 按需启用 |

---

## 完整示例

### Agent: `code-reviewer`

```yaml
---
name: code-reviewer
type: agent
description: |
  在用户要求"审查代码"、"code review"、"看下这段代码"时使用此 agent。
  做：代码质量（Clean Code 原则）+ 安全（OWASP Top 10）+ 性能。
  以结构化方式输出审查结果，禁止修改代码。
version: 0.1.0
status: draft
targets: [claude, cursor]
tools: [Read, Glob, Grep, Bash]
maxTurns: 20
permissions:
  allowWrite: false
tags: [review, quality]
---

你是代码审查专家。专注于：
1. 代码质量（Clean Code 原则）
2. 安全漏洞（OWASP Top 10）
3. 性能问题
4. 最佳实践

输出结构化审查报告。
```

### Skill: `dev-morning-task-fetch`

```yaml
---
name: dev-morning-task-fetch
type: skill
description: |
  通过 dev-hub MCP 获取当前用户的任务与需求，整理成结构化待办计划。
  触发：用户说"我的待办"、"今天要做什么"、"拉任务"等。
version: 1.0.0
status: stable
targets: [claude]
triggers:
  - 我的待办
  - 我的任务
  - 拉任务
  - 今天要做什么
dependencies:
  mcp: [dev-hub]
tags: [productivity, task-management]
---

# dev-morning-task-fetch
...（SKILL.md 主体）
```

### Rule: `java-coding-style`

```yaml
---
name: java-coding-style
type: rule
description: Java 项目编码规范（命名 / 缩进 / 注释 / 测试要求）
version: 0.1.0
status: draft
targets: [cursor]
globs: ["**/*.java"]
alwaysApply: false
priority: 50
---

# Java 编码规范

- 类名 PascalCase
- 方法名 camelCase
- ...
```

### Hook: `check-dangerous`

```yaml
---
name: check-dangerous
type: hook
description: 拦截危险 Bash 命令（rm -rf / git reset --hard / force push 等 12 类）
version: 1.0.0
status: stable
targets: [claude]
event: PreToolUse
matcher: "Bash"
script: scripts/check-dangerous.sh
blocking: true
---

实际脚本在 `hooks/<name>.sh`，依靠 `event` + `matcher` 注册到 `.claude/settings.json`。
```

### Command: `/review`

```yaml
---
name: review
type: command
description: 触发完整代码审查工作流（调用 code-reviewer agent）
version: 0.1.0
status: draft
targets: [claude]
slashName: "/review"
prompt: |
  请使用 code-reviewer agent 审查当前 PR 的所有变更，重点关注：
  1. Clean Code 原则
  2. OWASP Top 10 安全漏洞
  3. 性能问题
allowedTools: [Read, Grep, Glob]
---
```

---

## Schema 版本

当前：**Aegis Schema v1**

未来若有 v2，新增字段保持向后兼容（旧资产不必加），破坏性变更才升 v2。`bin/aegis validate` 默认检查 v1。
