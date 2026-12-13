---
name: version-baseline
type: skill
description: >
   供 aegis-mode 在需求理解时按需调用：当目标产品版本及必需仓库已确认，后续工作需要
   基于该版本代码，且当前仓库未对齐时，检查并切换 Git 版本后逐仓核验。版本已对齐或无需代码证据时不调用；只读调查优先解析目标 ref，不切换工作区；实际切换遇到未提交修改时阻塞，不猜测、不默认 stash。
version: 1.2.0
status: stable
responsibility: 按需将必需 Git 仓库对齐到需求目标版本
risk: medium
triggers:
   - Dev Hub 正式任务已核实目标产品版本和必需仓库，后续工作必须基于目标版本代码，且仓库版本不一致
inputs:
   - name: target_version
     required: true
     description: 权威 Dev Hub 任务／需求中的目标产品版本；requirements.md 用于交叉核对
   - name: repositories
     required: true
     description: 需纳入基线的仓库名及其本地路径映射
   - name: branch_policy
     required: false
     description: develop / release / exact；缺省时按已确认目标版本自动解析匹配的 develop 分支
   - name: access_mode
     required: false
     description: read-only / align；纯分析使用 read-only，正式交付需要工作区对齐时使用 align（默认）
   - name: worktree_policy
     required: false
     description: 固定为 abort；发现未提交变更即保留现场并阻塞，不 stash
outputs:
   - name: execution_result
     format: inline report
     description: 简短回报目标版本、各必需仓库状态及 READY / BLOCKED
boundaries:
   - 不修改 requirements.md；保留其完整内容并引用目标版本
   - 不自行改选目标版本；任务／需求已明确目标版本时，以该版本作为基线权威
   - 不因当前检出其他版本、分支历史分叉或其他版本已有相关实现而要求用户选择基线
   - 不执行 reset --hard、clean、merge、rebase、push 或 stash drop
   - 不自动 pop stash；stash 恢复由用户决定
   - 不把跳过仓库或失败仓库报告为基线完成
   - 切换前必须先 dry-run；工作区脏时保留变更并阻塞，不 stash、不询问是否切换；目标版本分支无法按权威映射解析时回报阻塞
failure_codes:
   - code: INPUT_INCOMPLETE
     meaning: 目标版本或仓库映射缺失，或目标版本的分支策略无法从任务类型及项目既有映射确定
   - code: BRANCH_NOT_FOUND
     meaning: 指定仓库找不到匹配远端分支
   - code: DIRTY_WORKTREE
     meaning: 工作区有未提交变更且没有获准的保留策略
   - code: SWITCH_FAILED
     meaning: Git 切换失败
   - code: BASELINE_MISMATCH
     meaning: 切换后分支、HEAD 或工作区不符合目标基线
gates:
   - confirm-on-risk
tags: [git, version, baseline, multi-repo]
updated: 2026-11-30
---

# version-baseline — 按需准备需求版本工作区

## 调用方式

由 `aegis-mode` 在需求理解时按需调用，和按意图选择 Playbook、按适用条件读取
Principle 的路由方式一致。本 Skill 不是独立流程节点，也不是每个需求的固定前置动作。
需求理解与 Playbook 选择仍由 `aegis-mode` 负责；本 Skill 只执行必要的 Git 版本对齐。

Dev Hub 正式交付任务进入需求理解时，核实目标产品版本与必需仓库后，若后续设计或开发必须依据
目标版本代码且至少一个必需仓库未对齐，立即执行本 Skill 完成基线准备，不把“是否现在切换”
交给用户决定。版本已匹配或任务不涉及代码仓库时无需切换；只读目标代码证据按下节取得，不必对齐工作区。目标版本、分支依据或仓库范围未确认时，
先由 `aegis-mode` 根据权威任务／需求记录与项目既有仓库映射补齐，不把可由这些资料确定的
信息交给用户选择。

## 只读目标版本证据

需求分析依赖源码时，先解析权威目标版本及仓库映射；只读调查不要求工作区干净，不执行 checkout/switch/stash。用 `git rev-parse --verify <ref>^{commit}` 核验本地或已确认远端跟踪 ref；本地缺失时按既有远端映射用 `git ls-remote --heads` 核对精确分支，若允许获取 Git 对象可对该分支定向 fetch（仅更新 Git 元数据，不改工作树），否则记录未取得。以完整提交 SHA 通过 `git show <sha>:<path>`、`git grep <pattern> <sha>` 查证，不混用当前工作区源码。只读证据状态单独报告 `READ_ONLY_READY` 或 `BLOCKED`，不冒充工作区对齐 `READY`。目标 ref 无法取得时继续不依赖代码的业务分析，其他版本仅作参考，明确未验证的目标版本现状与改造点。需要实际切换时仍使用下述 abort 策略。

## 输入检查

1. 从权威 Dev Hub 任务／需求及 `requirements.md` 提取目标产品版本；来源冲突时以权威任务／需求为准，
   并记录差异。不得用当前分支版本反推或覆盖目标版本。详细设计等正式 Dev Hub 任务已明确版本时，
   该版本就是目标基线，即使所有本地仓库当前位于另一版本线。
2. 依调用方提供的仓库清单确认每个仓库路径、是否必需及目标版本适用性；不得只凭根目录
   自动发现结果决定哪些仓库属于交付范围。
3. 自动确定分支策略：先使用权威任务／需求指定的分支；未指定时，依据任务类型与项目既有
   版本分支映射选择。详细设计和开发任务默认使用 `<目标版本>-develop`；发布／上线任务使用
   项目映射的 release 分支。用户提供或项目映射已有明确约定时遵从该约定。
4. 对每个必需仓库检查当前分支、HEAD、工作区状态及远端候选分支，只将目标版本和上述策略
   匹配的分支作为基线候选。当前分支的版本、分叉提交数量、其他版本线上存在的实现只作为
   现状或参考证据，不得据此切换目标版本或询问用户选线。若匹配分支有多个，按项目远端
   配置、仓库映射及版本命名规则消歧；只有权威资料仍不能确定同一目标版本分支时才报告
   `INPUT_INCOMPLETE`，并列明已检查的来源与候选。
5. 生成预检报告，列出将切换、已对齐、脏工作区、缺失分支及非必需仓库。所有必需仓库
   均干净且候选分支唯一时，直接切换并核验。工作区有未提交变更时保留现有 `abort` 规则，
   不 stash、不覆盖；报告具体仓库和变更状态，暂停依赖目标基线的后续工作。分支选择本身不询问用户。

## 建立基线

1. 对脏工作区采用 `abort`：保留现场并停止切换，不询问是否 stash，也不丢弃、覆盖或自动恢复变更。
2. 仅对已确认纳入范围的仓库切换。目标版本分支缺失时标记阻塞，不自动改用其他版本、
   创建分支或把仓库静默排除。其他版本分支即使包含相关代码，也仅作为设计参考，不构成
   替代目标基线或自动移植代码的依据。
3. 每仓库切换后重新读取当前分支、完整 HEAD 与工作区状态，并与目标远端提交比较。
   只有全部必需仓库通过，才可报告基线完成。
4. 如目标文档另有 Git 版本要求且需要读取特定 ref 的文件，使用
   `git show <ref>:<文档路径>` 只读该版本内容；记录 ref 与 commit，不因此切换工作区。

## 完成回报

结束时向调用方明确回报目标版本、各必需仓库的分支与完整 HEAD、stash（如有）、
阻塞项，以及总结状态 `READY` 或 `BLOCKED`。

只有全部必需仓库已处于目标分支且 HEAD 核验通过，状态才可为 `READY`。否则回报
`BLOCKED`，由调用方暂停依赖该代码基线的分析或修改，处理阻塞后再继续。

## 当前脚本

`scripts/switch_version.py` 是现有多仓库切换执行器。使用前须提供准确的 `--root`、
`--repos`、目标版本和明确模式；先 dry-run，仅在所有必需仓库工作区干净时执行。
脚本默认 stash 的行为不得覆盖本 Skill 的 `abort` 策略，必须显式传入 `--dirty abort`。
脚本单独成功退出不等于流程基线 `READY`。

```bash
python3 scripts/switch_version.py \
  --root <工作区根目录> \
  --version <requirements.md中的目标版本> \
  --mode develop \
  --dirty abort \
  --repos <仓库A,仓库B> \
  --dry-run
```

## 状态语义

| 状态 | 含义 | 后续 |
| --- | --- | --- |
| `READY` | 所有必需仓库分支与 HEAD 通过核验 | 调用方继续原任务 |
| `BLOCKED` | 有缺输入、脏工作区、缺分支、切换失败或核验不符 | 调用方暂停依赖目标版本的工作并处理阻塞 |
