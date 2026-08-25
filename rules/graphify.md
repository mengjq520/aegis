# graphify 团队模式

## 仓库列表

`/graphify-publish` 的默认输入，架构师可直接调用，无需每次传参：

- `XBRL-BUSAREA`
- `XBRL-FUNCAREA`
- `XBRL-MIDAREA`

三仓位于同一父目录下，各仓 `.claude/graphify/graph.json` 由 `graphify update` 维护。

## 角色

| 角色   | 做什么                                                              |
| ------ | ------------------------------------------------------------------- |
| 架构师 | 执行 `/graphify-publish` skill，合并多仓图谱后推送 `.claude` 子模块 |
| 开发   | `git pull` 后用 Claude Code，直接提问                               |

## 架构师发布

调用 `/graphify-publish` skill（默认使用上述仓库列表），产出制品后在 `.claude` 子模块里 add `graphify/` 并推送。

## 开发（零配置）

1. `git pull`
2. 开 Claude Code（自动安装 graphifyy + 解压图谱）
3. 直接提问，无需 /graphify

## 提交到 Git 的团队制品

- `graphify/graph.json.gz` (~3MB)
- `graphify/team-manifest.json`
