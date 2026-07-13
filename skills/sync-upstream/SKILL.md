---
name: sync-upstream
type: skill
description: 将 upstream 远程仓库的新提交合并到当前分支并推送至 origin。触发：同步上游、sync upstream、upstream 同步、合并上游、拉取上游。
disable-model-invocation: false
version: 1.0.0
status: stable
targets: [claude]
triggers:
  - 同步 upstream
  - 同步上游
  - sync upstream
  - 合并 upstream
  - 合并上游
  - 拉取 upstream
  - 拉取上游
  - upstream sync
tags: [git, sync, upstream]
updated: 2026-07-13
---

# 同步 Upstream

将 upstream 远程仓库的变更合并到本地，再推送到 origin。

## 前置

- 已配置 `upstream` remote（`git remote -v` 中可见）
- 本地工作区干净（`git status --porcelain` 为空，无未提交变更）

## AI 执行指令

按以下顺序执行，任一步失败即停止并报告。

### 1. 前置检查

```bash
# 确认 upstream 存在
git remote get-url upstream
# 确认工作区干净
git status --porcelain
```

若 `git status --porcelain` 非空，提示用户先处理本地变更（提交或 stash），不可强行合并。

### 2. 确定当前分支

```bash
git branch --show-current
```

后续所有操作基于此分支名（记为 `<branch>`）。

### 3. Fetch 两个远程

```bash
git fetch origin
git fetch upstream
```

### 4. 比较差异

```bash
# upstream 领先 HEAD 的提交
git log HEAD..upstream/<branch> --oneline
# origin 领先 HEAD 的提交（如有，说明 origin 有本地未拉取的更新）
git log HEAD..origin/<branch> --oneline
```

汇总给用户：

- upstream 领先 N 个提交
- origin 领先 M 个提交（如有）
- 若无差异则直接报告「已是最新，无需同步」并结束

### 5. 合并上游

```bash
git merge upstream/<branch> --no-edit
```

若出现合并冲突，立即停止并提示用户手动解决，不要尝试自动处理。

### 6. 推送到 origin

```bash
git push origin <branch>
```

### 7. 汇总

报告同步结果：合并了哪些提交，推送到哪个分支，有无新增文件。

## 示例

```
用户: 同步 upstream
→ 工作区干净 ✓ → current branch: 20260610
→ upstream 领先 2 commits，origin 无差异
→ merge upstream/20260610 成功
→ push origin 20260610 成功
→ 新增 7 个文件（skills/differential-review/...）
```
