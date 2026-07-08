# graphify 团队模式

## 角色

| 角色 | 做什么 |
| --- | --- |
| 架构师 | 运行 `.claude/scripts/graphify-publish.sh`，推送 `.claude` 子模块 |
| 开发 | `git pull` 后用 Claude Code，直接提问 |

## 架构师发布

```bash
.claude/scripts/graphify-publish.sh
# 然后在 .claude 子模块里 add graphify/graph.json.gz 等并推送
```

## 开发（零配置）

1. `git pull`
2. 开 Claude Code（自动安装 graphifyy + 解压图谱）
3. 直接提问，无需 /graphify

## 提交到 Git 的团队制品

- `graphify/graph.json.gz` (~3MB)
- `graphify/GRAPH_REPORT.md`
- `graphify/team-manifest.json`
