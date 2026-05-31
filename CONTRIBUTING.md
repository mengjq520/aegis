# Contributing（维护者）

主文档：[MAINTAIN.md](MAINTAIN.md)。

## 提交前

```bash
make validate
# 或
bin/aegis sync && bin/aegis validate
```

## 唯一源

| 资产 | 源 | 同步 |
| --- | --- | --- |
| Workflow | `workflows/*.yml` | `bin/aegis sync` |
| Agent | `agents/` | sync → `.claude/agents/` |
| Skill core | `skills/` + manifest | sync → `.claude/skills/` |
| Hook | `hooks/` + `.claude/settings.json` | 手改注册 |
| 策略 | `CLAUDE.md` policy | 不复制到 hooks/commands |

## 勿提交

- `dist/`（本地 build）
- `references/gstack/`
- `.env`、`.claude/settings.local.json`
- 根 `commands/`、`settings.json`、`.claude/hooks/`
