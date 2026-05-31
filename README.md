# Aegis Platform

智能体定义与分发平台（Claude Code + Cursor）。

## 维护者（本仓库）

1. 阅读 **[MAINTAIN.md](MAINTAIN.md)**  
2. 首次：`./scripts/maintainer-setup.sh` 或 `make setup`  
3. 日常：`make sync` → 改源文件 → `make validate`  
4. 用 **Claude Code** 打开仓库根目录

## 消费者（业务项目）

见 **[USAGE.md § 线路 B](USAGE.md#线路-b在业务项目里消费-aegis)**：`bin/aegis install` → `~/.claude`

## 架构

```
源（维护者编辑）          本仓运行时（sync）
agents/  skills/    →    .claude/agents  .claude/skills
hooks/  workflows/  →    .claude/settings  .claude/commands
rules/              →    .cursor/rules
bin/aegis build     →    dist/（gitignore）
```

## 文档

| 文档 | 读者 |
| --- | --- |
| [MAINTAIN.md](MAINTAIN.md) | **维护者主入口** |
| [USAGE.md](USAGE.md) | 维护者 + 消费者 |
| [SCHEMA.md](SCHEMA.md) | 资产规范 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | 提交前检查 |

## 快捷命令

```bash
make sync      # bin/aegis sync
make validate  # sync + validate
make build     # dist/
```
