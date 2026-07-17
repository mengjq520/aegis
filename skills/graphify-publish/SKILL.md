---
name: graphify-publish
type: skill
description: 将多个仓库的局部图谱合并为统一知识图谱，产出 graph.json.gz、GRAPH_REPORT.md、team-manifest.json。触发：发布统一图谱、合并多仓图谱、更新团队图谱。
disable-model-invocation: false
version: 2.0.0
status: stable
targets: [claude]
triggers:
  - 发布统一图谱
  - 合并多仓图谱
  - 更新团队图谱
  - 发布图谱
  - graphify-publish
scripts:
  - scripts/resolve_repos.sh
  - scripts/update_repos.sh
  - scripts/merge_and_cluster.sh
  - scripts/generate_manifest.sh
  - scripts/publish.sh
  - scripts/run_all.sh
tags: [graphify, knowledge-graph, publish]
updated: 2026-07-15
---

# graphify 统一图谱发布

将多个独立仓库的局部图谱合并为一张跨仓统一知识图谱。

## 用法

```bash
bash scripts/run_all.sh [<repo1> <repo2> ...]
```

- 传参数：使用指定的仓库绝对路径列表。
- 不传参数：从 `graphify.env` 的 `GRAPHIFY_REPOS` 变量读取默认仓库路径列表。

**AI 执行指令：直接执行上述命令，不要自行拆解成单条 git/graphify 命令逐一手动执行。**

## 前置条件

- `graphify` CLI 已安装（`pip install graphifyy`）
- 每个仓库目录存在且执行过 `graphify update`，已有 `.claude/graphify/graph.json`
- 至少 2 个有效仓库（脚本自动校验，不足则终止）

## 脚本总览

| 脚本                   | 职责                           | 输入                                | 输出                                                                                | 失败处理                                                                            |
| ---------------------- | ------------------------------ | ----------------------------------- | ----------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| `run_all.sh`           | 端到端编排入口                 | 命令行 args：`[repo...]`            | 最终产物写入 `graphify/`                                                            | 任一步失败即停止，清理临时目录                                                      |
| `resolve_repos.sh`     | 解析仓库列表并校验路径         | args 或 `rules/graphify.md`         | stdout：有效仓库路径（每行一个）                                                    | 有效数 < 2 则 exit 1，跳过不存在的仓库到 stderr                                     |
| `update_repos.sh`      | 逐仓执行 `graphify update`     | stdin：仓库路径列表                 | stdout：更新后仍有 graph.json 的仓库路径                                            | 更新失败不中断（仅警告），缺少 graph.json 则剔除，剩余 < 2 则 exit 1                |
| `merge_and_cluster.sh` | 合并图谱 → 重聚类 → 压缩       | 参数：临时目录；stdin：仓库路径列表 | 临时目录下：`graph.json`、`graph.json.gz`、`GRAPH_REPORT.md`                        | 任一步失败即 exit 1，不动最终目录                                                   |
| `generate_manifest.sh` | 生成 team-manifest.json        | 参数：临时目录；stdin：仓库路径列表 | 临时目录下：`team-manifest.json`                                                    | key 重名自动消歧（追加父目录名）；任一仓的 git ref 获取失败不中断（记录为 unknown） |
| `publish.sh`           | 校验完整性后原子搬迁到最终目录 | 参数：临时目录、最终输出目录        | `graphify/graph.json.gz`、`graphify/GRAPH_REPORT.md`、`graphify/team-manifest.json` | 三件产物缺一不可，否则拒绝搬迁并保留旧制品                                          |

## 原则

- **全部工作在临时目录完成**，三件产物齐全后才原子搬迁到 `graphify/`，避免半成品覆盖旧制品。
- `graphify update` 失败不阻断流程（各仓可能已有最新图谱），但缺少 `.claude/graphify/graph.json` 的仓库会被剔除。
- 冲突不影响发布（合并的是图谱 JSON，不是代码），若有异常以 stderr 输出为准。

## 发布后

在 aegis-platform 提交 `graphify/` 三个制品（`graph.json.gz`、`GRAPH_REPORT.md`、`team-manifest.json`），各仓更新 `.claude` 子模块指针即可。
