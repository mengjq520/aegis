---
name: version-baseline
description: >
   按需核验需求的基线 Version 及 Git 提交。先用 get_version_list 从需求挂接 Version 解析唯一基线。
   需求成文前必须解析基线；只读需求取证直接使用该基线提交，不切换工作区；正式设计或开发需要工作区对齐时，
   按既有策略检查并切换。仅业务语义分析且不依赖代码时，只解析基线 Version，不取证、不切换。
---

# version-baseline — 按需准备需求版本工作区

**你负责基线 Version 的真实性与可用性。** 只读调查绑定该基线提交，不改工作区；确需正式设计或开发对齐时才切换。目标版本只取解析出的唯一基线 Version，不对齐增量、补丁、紧急增量或其他挂接 Version。

## 只读取证

无需切换分支，也不受未提交修改影响。先按「解析基线 Version」得到唯一基线，再按下文输入检查第 1–4 项确认适用仓库和精确目标 ref，
将 ref 解析为完整 commit SHA，再用该 SHA 检索及读取源码，不以当前 HEAD 或工作区文件替代。

```bash
git -C "<repo>" rev-parse --verify "<完整目标ref>^{commit}"
git -C "<repo>" grep -n -e "<symbol>" "<SHA>" -- "<path>"
git -C "<repo>" show "<SHA>:<path>"
```

记录仓库、目标 ref、完整 SHA、实际核对文件范围及本地 ref 的时效限制。只读路径不运行切换脚本，
不执行 checkout/switch/stash/reset，也不因脏工作区阻塞；目标 ref 不存在或不能消歧时，只保留已证实的业务事实，
其他版本代码仅作参考。只有所需仓库的目标提交已核实，才回报 `READ_ONLY_READY`，不等同于工作区对齐 `READY`。


## 解析基线 Version

目标版本只取当前需求对应的唯一基线 Version。不得把增量、补丁、紧急增量、测试版本、脚本，或产品下其他基线，当作本次对齐目标。

1. 用 `get_story_info` 读取需求挂接的修改 Version 列表，字段以实际回执为准，常见为 `story_version_list`／`story_versions`。有当前任务时再用 `get_task_info` 读取任务绑定 Version。`requirements.md` 的「目标版本」只作交叉核对。
2. 对每个候选 Version 调用 `get_version_list`：`product_nos` 取需求技术产品编号，`version_no` 取该 Version，`check_query_type=0` 精确匹配。核对回执中的 `version`、`release_version`、`parent_version`、`product_no`。`release_version` 比较前去掉首尾空白。
3. `release_version` 为 `基线` 的，收入基线候选。不是 `基线` 的，沿 `parent_version` 继续精确查询，直到得到 `基线`、`parent_version` 为空、出现环，或超过 8 跳。
4. 去重后恰好 1 条基线 Version，该 Version 就是目标版本。0 条或多条、MCP 无 `get_version_list`、精确查询无唯一命中、或 `requirements.md`／任务 Version 解析出的基线与需求基线不一致时，报告 `BLOCKED`，列出已查 Version、`release_version` 与 `parent_version`，不询问用户选线，不改用其他 Version。
5. 不得用当前分支版本、产品最新基线或本地已有实现反推或覆盖目标版本。

## 输入检查

1. 按上一节得到唯一基线 Version，作为本次目标版本。
2. 依调用方提供的仓库清单确认每个仓库路径、是否必需及目标版本适用性；不得只凭根目录
   自动发现结果决定哪些仓库属于交付范围。
3. 自动确定分支策略：先使用权威任务／需求指定的分支；未指定时，依据任务类型与项目既有
   版本分支映射选择。详细设计和开发任务默认使用 `<目标版本>-develop`；发布／上线任务使用
   项目映射的 release 分支。用户提供或项目映射已有明确约定时遵从该约定。目标版本必须是已解析的基线 Version。
4. 对每个必需仓库检查当前分支、HEAD、工作区状态及远端候选分支，只将目标版本和上述策略
   匹配的分支作为基线候选。当前分支的版本、分叉提交数量、其他版本线上存在的实现只作为
   现状或参考证据，不得据此切换目标版本或询问用户选线。若匹配分支有多个，按项目远端
   配置、仓库映射及版本命名规则消歧；只有权威资料仍不能确定同一目标版本分支时才报告
   `INPUT_INCOMPLETE`，并列明已检查的来源与候选。
5. 仅在需要工作区对齐时生成预检报告，列出将切换、已对齐、脏工作区、缺失分支及非必需仓库。所有必需仓库
   均干净且候选分支唯一时，直接切换并核验。工作区有未提交变更时保留现有 `abort` 规则，
   不 stash、不覆盖；报告具体仓库和变更状态，暂停依赖目标基线的后续工作。分支选择本身不询问用户。

## 建立基线（工作区对齐）

1. 对脏工作区采用 `abort`：保留现场并停止切换，不询问是否 stash，也不丢弃、覆盖或自动恢复变更。
2. 仅对已确认纳入范围的仓库切换。目标版本分支缺失时标记阻塞，不自动改用其他版本、
   创建分支或把仓库静默排除。其他版本分支即使包含相关代码，也仅作为设计参考，不构成
   替代目标基线或自动移植代码的依据。
3. 每仓库切换后重新读取当前分支、完整 HEAD 与工作区状态，并与目标远端提交比较。
   只有全部必需仓库通过，才可报告基线完成。
4. 如目标文档另有 Git 版本要求且需要读取特定 ref 的文件，使用
   `git show <ref>:<文档路径>` 只读该版本内容；记录 ref 与 commit，不因此切换工作区。

## 完成回报

结束时向调用方明确回报需求挂接 Version、解析出的基线 Version、`get_version_list` 证据、各适用仓库的目标 ref、完整提交及核验范围、阻塞项。
工作区对齐还须回报实际分支、HEAD 与状态；总结区分 `READ_ONLY_READY`、`READY` 或 `BLOCKED`。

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
  --version <已解析的基线 Version> \
  --mode develop \
  --dirty abort \
  --repos <仓库A,仓库B> \
  --dry-run
```

## 状态语义

| 状态 | 含义 | 后续 |
| --- | --- | --- |
| `READ_ONLY_READY` | 只读取证所需仓库的目标 ref 和提交已核验 | 按 SHA 读取并记录实际证据 |
| `READY` | 所有必需仓库分支与 HEAD 通过核验 | 调用方继续原任务 |
| `BLOCKED` | 目标无法核验；或工作区对齐路径存在脏工作区、切换失败等问题 | 仅暂停依赖缺失基线的工作 |
