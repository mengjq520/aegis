# Graphify 架构师操作手册

> 适用角色：负责生成和发布团队统一图谱的架构师。普通开发任务无需加载本文。

## 1. 职责边界

- 架构师：配置仓库列表、执行 `/graphify-publish`、验证并提交团队图谱制品。
- 开发人员：更新 `.claude` 后直接使用已有图谱查询代码；不负责合并或发布图谱。
- 发布流程只更新图谱制品，不修改业务仓代码。

## 2. 配置

在 `.claude/graphify.env` 配置：

```bash
GRAPHIFY_REPOS="/abs/repo-a /abs/repo-b"
GRAPHIFY_OUT=.claude/graphify
```

- `GRAPHIFY_REPOS`：至少两个仓库绝对路径，以空格分隔。
- `GRAPHIFY_OUT`：业务仓局部图谱输出目录。
- 不得在该文件保存密钥。

也可以在调用时直接传仓库路径，覆盖 `GRAPHIFY_REPOS`：

```text
/graphify-publish /abs/repo-a /abs/repo-b
```

## 3. 发布

优先调用 `/graphify-publish`。脚本入口：

```bash
bash skills/graphify-publish/scripts/run_all.sh
```

执行前确认每个仓库存在 `.claude/graphify/graph.json`。流程会更新局部图谱、合并、聚类、压缩并原子发布。

发布制品：

- `graphify/graph.json.gz`
- `graphify/GRAPH_REPORT.md`
- `graphify/team-manifest.json`

验证制品后，在 Aegis 仓提交 `graphify/`，业务仓再更新 `.claude` 子模块指针。

## 4. 开发人员使用

1. 更新业务仓及 `.claude`。
2. 启动 Claude Code；Bootstrap Hook 自动解压团队图谱。
3. 直接询问架构、依赖或调用关系；无需执行 `/graphify-publish`。

团队制品缺失或过期时，由架构师重新发布。
