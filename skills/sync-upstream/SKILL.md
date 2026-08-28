---
name: sync-upstream
type: skill
description: 将 upstream 远程仓库的新提交合并到当前分支并推送至 origin。触发：同步上游、sync upstream、upstream 同步、合并上游、拉取上游。
disable-model-invocation: false
version: 2.1.0
status: stable
responsibility: 将 upstream 指定分支同步到当前 fork 对应分支
targets: [claude]
tier: optional
risk: medium
triggers:
  - 同步 upstream
  - 同步上游
  - sync upstream
  - 合并 upstream
  - 合并上游
  - 拉取 upstream
  - 拉取上游
  - upstream sync
dependencies:
  mcp: []
  scripts:
    - scripts/sync_upstream.sh
inputs:
  - name: branch
    required: false
    description: 目标分支；默认当前分支
outputs:
  - name: sync_result
    format: both
    description: 合并与推送结果；JSON 含 branch、upstream_range、status
boundaries:
  - 执行前确认已配置 upstream remote
  - 出现冲突时停止并交由用户解决，禁止强推覆盖
  - 不修改无关业务文件；仅 git fetch/merge/push 流程
  - 推送 origin 前应向用户确认（高影响）
failure_codes:
  - code: UPSTREAM_MISSING
    meaning: 未配置 upstream remote
  - code: MERGE_CONFLICT
    meaning: 合并冲突，须用户手动解决
  - code: PUSH_REJECTED
    meaning: 推送 origin 被拒绝
  - code: USER_GATE_REQUIRED
    meaning: 用户未确认推送
gates:
  - user-confirm
tags: [git, sync, upstream]
updated: 2026-08-01
---

# 同步 Upstream

将 upstream 远程仓库的变更合并到本地，再推送到 origin。

## 前置

- 已配置 `upstream` remote（`git remote -v` 中可见）
- 本地工作区干净（`git status --porcelain` 为空，无未提交变更）
- 脚本自动定位：业务项目根目录执行时自动切入 `.claude/` 子模块

## AI 执行指令

**实际逻辑全部在 `scripts/sync_upstream.sh` 中，请直接执行该脚本，不要自行拆解成单条 git 命令逐一手动执行。**

### 执行方式

```bash
bash scripts/sync_upstream.sh
```

分支名不同的情况（如本地 `feature-x` 对应 upstream `main`）：

```bash
bash scripts/sync_upstream.sh --local-branch feature-x --upstream-branch main
```

> 脚本会自动检测：若当前目录存在 `.claude/.git`（子模块），自动切换到 `.claude/` 下执行，无需手动指定路径。

### 结果解读

脚本在标准输出末尾输出一段 JSON，格式为：

```json
{
  "status": "success|no_change|blocked|conflict|failure",
  "local_branch": "<分支名>",
  "upstream_branch": "<upstream 分支名>",
  "upstream_ahead_count": <upstream 领先 HEAD 的提交数>,
  "upstream_commits": ["<hash> <message>", ...],
  "origin_ahead_count": <origin 领先 HEAD 的提交数>,
  "origin_ahead_commits": ["<hash> <message>", ...],
  "merge_success": true|false,
  "push_success": true|false,
  "files_summary": {
    "added": <新增文件数>,
    "modified": <修改文件数>,
    "deleted": <删除文件数>
  },
  "error": "<失败原因，仅失败时有>"
}
```

取出这段 JSON 后，按以下逻辑汇总给用户：

| status      | 汇总话术                                                                    |
| ----------- | --------------------------------------------------------------------------- |
| `no_change` | 「已是最新，无需同步。」                                                    |
| `blocked`   | 根据 `error` 字段说明原因（工作区不干净 / origin 领先等），提示用户先处理。 |
| `conflict`  | 「合并出现冲突，请手动解决冲突后重新执行。」                                |
| `failure`   | 根据 `error` 字段说明具体失败原因和后续建议。                               |
| `success`   | 汇报：合并了 N 个 upstream 提交、推送成功、新增/修改/删除文件数。           |

### 原则

- **任一步失败即停止**，不自动处理冲突。
- 若 origin 领先于 HEAD（有本地未拉取的提交），脚本会自动停止，不会强行 merge + push。
- 脚本内部已包含所有前置检查，AI 无需额外校验。
