---
name: graphify-publish
type: skill
description: 将多个仓库的局部图谱合并为统一知识图谱，产出 graph.json.gz、GRAPH_REPORT.md、team-manifest.json。触发：发布统一图谱、合并多仓图谱、更新团队图谱。
disable-model-invocation: false
version: 2.1.0
status: stable
responsibility: 解决多仓局部图谱合并为团队统一图谱并发布的问题
targets: [claude]
tier: extension
risk: low
triggers:
  - 发布统一图谱
  - 合并多仓图谱
  - 更新团队图谱
  - 发布图谱
  - graphify-publish
dependencies:
  mcp: []
  scripts:
    - scripts/resolve_repos.sh
    - scripts/update_repos.sh
    - scripts/merge_and_cluster.sh
    - scripts/generate_manifest.sh
    - scripts/publish.sh
    - scripts/run_all.sh
inputs:
  - name: repos
    required: false
    description: 仓库绝对路径列表；缺省读 graphify.env 的 GRAPHIFY_REPOS
outputs:
  - name: publish_artifacts
    format: both
    description: 统一图谱产物路径（graph.json.gz、GRAPH_REPORT.md、team-manifest.json）
boundaries:
  - 优先执行 scripts/run_all.sh，不手工拆成零散 git/graphify 命令
  - 不修改各业务仓业务代码，只更新图谱产物
  - 仓库列表未配置且未传参时停止并提示
  - 单仓建图/增量更新走 graphify，不要用本 Skill 代替
failure_codes:
  - code: REPOS_UNCONFIGURED
    meaning: 未传 repos 且 GRAPHIFY_REPOS 未配置
  - code: MERGE_FAILED
    meaning: 多仓合并或聚类失败
  - code: PUBLISH_FAILED
    meaning: 产物生成或发布步骤失败
gates:
  - none
tags: [graphify, knowledge-graph, publish]
updated: 2026-08-01
---

# graphify 统一图谱发布

将多个独立仓库的局部图谱合并为一张跨仓统一知识图谱，供全团队使用。

架构师操作参考：[Graphify 架构师操作手册](references/architect-operation-manual.md)。

## 参数

调用时传入仓库列表（绝对路径），每个仓库需已有 `.claude/graphify/graph.json`：

```
/graphify-publish <repo1> <repo2> ...
```

若未传参数，从项目 `graphify.env` 的 `GRAPHIFY_REPOS` 读取默认配置。

## 前置条件

- `graphify` CLI 已安装（`pip install graphifyy`）
- 每个仓库目录存在且已有 `.claude/graphify/graph.json`
- 至少 2 个仓库

## 执行步骤

### Step 1：确认仓库列表

从参数或 `graphify.env` 获取仓库路径，跳过不存在的仓库。不足 2 个则终止。

### Step 2：更新各仓局部图谱

对每个仓库执行增量更新：

```bash
cd <repo> && graphify update . 2>/dev/null || true
```

确认每个仓库的 `.claude/graphify/graph.json` 存在。

### Step 3：合并图谱

```bash
OUT="<aegis_root>/graphify"
mkdir -p "$OUT"

graphify merge-graphs \
  <repo1>/.claude/graphify/graph.json \
  <repo2>/.claude/graphify/graph.json \
  ... \
  --out "$OUT/graph.json"
```

### Step 4：重聚类 + 生成报告

```bash
graphify cluster-only "$OUT" --graph "$OUT/graph.json" --no-viz 2>/dev/null || true
```

### Step 5：压缩

```bash
gzip -kf "$OUT/graph.json"
```

### Step 6：生成 team-manifest.json

用 Python 生成 manifest，记录各仓 git ref、节点/边数量、更新时间。sources 的 key 取各仓目录名的最后一段。

### Step 7：输出确认

```bash
ls -lh "$OUT/graph.json.gz" "$OUT/GRAPH_REPORT.md" "$OUT/team-manifest.json"
```

## 发布后

在 aegis-platform 提交 `graphify/` 制品（`graph.json.gz`、`GRAPH_REPORT.md`、`team-manifest.json`），各仓更新 `.claude` 子模块指针即可。
