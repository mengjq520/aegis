---
name: version-switch
type: skill
description: >
  把当前工作区下所有子 git 仓库统一切换到 branch 版本上登记的分支。
  自动探测仓库、预检脏工作区并按策略 stash/skip/abort，安全切换后逐仓核对 HEAD。
  分支名必须来自 branch 版本。版本上的分支只有 develop 和 release。
  tag 版本不能当切换目标。
  触发词：「切换版本」「统一切版本」「所有仓库切到 <版本>」「switch version」。
version: 1.0.0
status: stable
tier: extension
responsibility: 多仓库工作区统一切换到同一版本分支
risk: medium
triggers:
  - 切换版本
  - 统一版本
  - 所有仓库切到
  - switch version
inputs:
  - name: version
    required: true
    description: 版本号，如 XBRL6.5V202503.03.009；不默认，必须用户指定
  - name: branch
    required: true
    description: branch 版本上登记的分支名；原样使用，不拼接后缀。tag 版本不能用
  - name: dirty
    required: false
    description: 脏工作区策略 stash / skip / abort，默认 stash
  - name: repos
    required: false
    description: 只处理指定仓库名，逗号分隔；默认扫描根目录所有直接子 git 仓库
outputs:
  - name: switch_report
    format: text
    description: 逐仓库结果表（SWITCHED / ALREADY / SKIPPED_DIRTY / BRANCH_NOT_FOUND / FAILED）与 HEAD
boundaries:
  - 不执行 reset --hard、clean、force push、merge、rebase
  - 不自动 pop stash；stash 由用户确认后再恢复
  - 不递归进入嵌套仓库，不处理点号目录（如 .claude）
  - 目标分支不存在时跳过该仓库，不自动创建分支
  - 不改远程地址，不推送
failure_codes:
  - code: BRANCH_NOT_FOUND
    meaning: 远程不存在候选版本分支（如公共依赖仓无该版本线）
  - code: DIRTY_ABORTED
    meaning: 工作区有未提交改动且 dirty=abort
  - code: STASH_FAILED
    meaning: git stash 失败
  - code: SWITCH_FAILED
    meaning: git switch 失败（常见于未预期的本地改动或分支占用）
  - code: HEAD_MISMATCH
    meaning: 切换后 HEAD 与远程目标提交不一致
gates:
  - user-confirm
tags: [git, version, multi-repo, switch]
updated: 2026-11-12
---

# version-switch — 多仓库统一切换版本

## 适用场景

当前工作区是「一个根目录下多个独立 git 仓库」的结构（如 XBRL6.0 工作区的
`XBRL-BUSAREA` / `XBRL-FUNCAREA` / `XBRL-MIDAREA` / `XBRL-WEB` / `xbrl6-dependencies`）。
需要把这些仓库统一切到同一个版本分支。

不适用：跨分支代码同步、DEV-00 开发前版本准入（用 `dev-version-prepare`）。

## 前置事实（必须先确认）

1. **分支来自 branch 版本**：先确认目标 Version 的类型是 branch。分支名只取该版本上登记的分支，原样作为 `--branch`。登记的分支只有 develop 和 release。类型是 tag，或登记的分支名为空，停止，不切换。
2. **远程分支存在**：用 `git ls-remote --heads origin <分支名>` 确认。远程没有这条分支就跳过该仓库，不新建。
3. **脏工作区**：目标分支改了本地正在改的文件时，`git switch` 会被拒绝。默认 `stash`，
   切换前把改动存入带说明的 stash，切换后由用户决定是否 `git stash pop`。
4. **无该分支的仓库**：如 `xbrl6-dependencies` 未登记这条 branch 版本的分支。默认跳过，不强行切。

## 执行

脚本路径：`scripts/switch_version.py`（相对本 Skill 目录）。

```bash
# 1. 先 dry-run 预检。--branch 必须是 branch 版本上登记的分支名
python3 scripts/switch_version.py --version XBRL6.5V202503.03.009 --branch <branch版本的分支名> --dry-run

# 2. 确认后执行（默认 dirty=stash）
python3 scripts/switch_version.py --version XBRL6.5V202503.03.009 --branch <branch版本的分支名>

# 3. 只切部分仓库
python3 scripts/switch_version.py --version XBRL6.5V202503.03.009 --branch <branch版本的分支名> \
  --repos XBRL-BUSAREA,XBRL-WEB
```

参数：

| 参数 | 说明 | 默认 |
| --- | --- | --- |
| `--version` | 版本号，必填 | — |
| `--branch` | branch 版本上登记的分支名，必填 | — |
| `--dirty` | `stash` / `skip` / `abort` | `stash` |
| `--repos` | 逗号分隔仓库名 | 全部直接子仓库 |
| `--no-fetch` | 跳过 `git fetch` | 否 |
| `--dry-run` | 只预检 | 否 |

## 脚本内建的安全处理

- `.claude` 是符号链接时，切换期间临时改名为 `.claude.symlink.bak.<pid>`，结束后恢复；
  避免 `error: expected submodule path '.claude' not to be a symbolic link`。
- 仓库已存在同名本地分支时，直接 `switch` 并补齐 upstream，不 reset、不重建。
- 切换后核对 HEAD 等于 `origin/<目标分支>`，不一致记 `HEAD_MISMATCH`。
- 跳过点号目录（`.claude`、`.git` 等），不递归嵌套仓库。

## 结果处置

| 状态 | 含义 | 后续 |
| --- | --- | --- |
| `SWITCHED` | 已切换并核对 HEAD | 无 |
| `ALREADY` | 已在目标分支同一提交 | 无 |
| `SKIPPED_DIRTY` | 脏工作区按 skip 跳过 | 用户处理后再跑 |
| `BRANCH_NOT_FOUND` | 该仓库无此版本分支 | 确认是否本就不在版本范围内 |
| `DIRTY_ABORTED` / `STASH_FAILED` / `SWITCH_FAILED` / `HEAD_MISMATCH` | 失败 | 读脚本输出，修复后重跑 |

stash 恢复：

```bash
git -C <repo> stash list
git -C <repo> stash pop     # 可能因目标分支内容不同而冲突，冲突时人工处理
```

## 报告

完成后输出逐仓库结果表，包含：仓库名、状态、当前分支、HEAD、stash 说明（如有）、
跳过的仓库及原因。禁止把部分成功报告为全部成功。
