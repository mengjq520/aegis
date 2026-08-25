@AEGIS.md

# Claude Code 入口

> 本文件是 Claude Code 自动加载适配器，不是 Aegis 政策源。
> 源仓根目录即此文件；安装到业务仓后位于 `.claude/CLAUDE.md`。
> 政策只写在 `AEGIS.md`。业务事实写在业务仓根目录 `AGENTS.md`。

## Claude Code 专属

- 开发者入口：`/do-today`、`/dev-hub <编号>`、`/design-task`、`/do-task <task_id>`、`/create-feature`、`/hotfix`
- 个人配置：`CLAUDE.local.md`（gitignore，与本文件同级）
- 维护框架资产时加载 `rules/aegis-framework.md`
- 会话压缩后若规则缺失：运行 `/memory` 或重读 `AEGIS.md` `<policy id="aegis-policy">`
