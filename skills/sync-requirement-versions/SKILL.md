---
name: sync-requirement-versions
type: skill
description: |
  输入一个需求编号（如 202605283398），将该需求在某一个已提交版本上的任务内容、工时、启动状态和实际代码同步到其余挂载版本。触发：同步需求到其他版本、需求跨版本同步、同步任务内容、需求挂了哪几个版本、多版本同步。
version: 1.0.1
status: stable
responsibility: 将一个需求在已提交版本上的任务物料、工时、启动状态与代码同步到其余挂载版本
targets: [claude]
tier: optional
risk: high
triggers:
  - 同步需求
  - 需求挂了哪几个版本
  - 同步任务内容
  - 多版本同步
  - 跨版本同步
  - sync-requirement-versions
  - 同步到其他版本
dependencies:
  mcp:
    - hundsun
inputs:
  - name: story_num
    required: true
    description: 需求编号（12 位数字）
  - name: source_version
    required: false
    description: 源版本；未指定时按需求已挂版本与任务提交状态推断
outputs:
  - name: sync_result
    format: markdown
    description: 各目标版本的任务字段、启动状态、工时与代码同步结果及遗漏清单
boundaries:
  - 只同步需求已挂载的版本，禁止新增版本或跨产品线同步
  - 不同步测试任务、缺陷与评审记录
  - 目标版本已提交或已锁定的任务不得覆盖
  - 代码同步必须基于源版本实际提交，禁止凭空重写
  - 同步结果必须逐版本列明，不得只报「已同步」
failure_codes:
  - code: STORY_NOT_FOUND
    meaning: 需求编号不存在或当前用户无权限
  - code: VERSION_NOT_MOUNTED
    meaning: 目标版本未挂载该需求
  - code: SOURCE_NOT_SUBMITTED
    meaning: 源版本无已提交内容，无法作为同步基准
  - code: TARGET_LOCKED
    meaning: 目标版本任务已锁定或已提交，禁止覆盖
gates:
  - user-confirm
  - source-version-confirmed
tags: [dev-hub, version, sync]
updated: 2026-11-17
---

# 需求跨版本同步

给定一个**需求编号**，将该需求在当前已提交版本（源版本）上的开发成果完整同步到其余挂载版本。同步内容分四块：**任务内容（全量回填字段）、任务启动、工时填报、实际代码**。

## 前置信息

- 产品编号：ISM6.5 对应 `CP-S001373-6.5`（见 `.claude/CLAUDE.local.md` 的 devProducts，可适配其他产品线）
- 代码仓：`isms6-system`，版本分支形如 `ISMS6.5V202601.00.008-develop`
- 任务类型：需求下通常有「需求分析」(`-` 无后缀) 与「开发/增值模块」(`-1`/`-2`/`-3`) 两类任务

## 输入

- **必需**：需求编号 `story_num`（如 `202605283398`），从用户消息提取；未提供必须先询问。

## 执行步骤

### Step 1：识别版本与任务结构

调用 `get_task_list`：
- 参数：`tproductId=<产品编号>`、`pageNum=1`、`pageSize=60`、`reqNum=<需求编号>`
- 从返回中梳理：该需求挂了哪几个版本（`versionNO`）、每个版本下的任务（`taskNums`、类型 `typeName`、状态 `modifyStatusName`、处理人 `modifierNo`）

**版本列表先行呈现给用户**，确认哪个是已提交的源版本、哪些是待同步的目标版本。

### Step 2：确认源任务

源任务 = 已提交（`modifyStatusName` 含「待集成/待测试/开发中」且有 `commitDate`）的开发任务。用 `get_task_info` 拉取其**全部回填字段值**作为同步模板。

### Step 3：确定目标任务（同步规则）

对源任务的某个后缀（`-1`/`-2`/`-3` 等，不限于 `-1`），其他版本默认选**后缀相同、待启动、处理人相同**的任务：
- 命中 → 直接同步
- 未命中 → 列出同处理人的任务让用户确认具体任务单

> 增值模块（`-3`）等其它类型任务如需同步，需用户明确确认。

### Step 4：同步任务内容（全量回填字段）

用 `update_task_info` 将源任务的全量字段**覆盖**（`append_update=false`）写入目标任务，字段取源任务对应值：

`edit_description`(修改说明)、`design_description`(设计方案)、`modified_file`(修改文件)、`suggestion`(测试建议)、`self_test_desc`(自测说明)、`compatible_desc`(兼容性)、`publish_desc`(发放说明)、`table_modify`(表结构)、`switch_menu_config`(开关/菜单)、`integrate_attention`(集成注意)、`modify_summary`(补充说明)、`out_program`(输出程序)、`remark`(备注)、`efficiency_type`(提效方式)。

- **回填换行规范**：多要点用 `<br/>` 分隔，`modified_file` 每个文件一行，**不要用 `\n`**
- `efficiency_type` 默认 `["aigcDesignOtherTools"]`
- 只传源任务有值的字段；源任务为空则不传
- 若需求分析任务的 `designDescription` 也需对齐，将源设计任务（无后缀）的完整方案同步到目标需求分析任务

**完成后回查 `get_task_info`/`get_task_list` 验证字段一致**（注意 `design_description` 在 `get_task_info` 中可能不展示，需用 `get_task_list` 的 `designDescription` 验证）。

### Step 5：任务启动

`start_task`，`task_nums` 传目标任务。

### Step 6：工时填报

`submit_task_workload`：
- `work_date` 默认今天
- `real_workload` 默认 `0.5`（同步任务），可人工指定
- `finish_percentage` **默认 `100`**，除非人工指定
- 若同日期已有工时且仅需改完成度，用 `real_workload="0"` 重报避免累加翻倍

### Step 7：同步实际代码

0. **分支识别（强制）**：先按 `rules/common/git-convention.md` 的「版本分支识别」核对目标版本是否存在 `origin/<版本号>-develop` 分支，且 `git show origin/<分支>:pom.xml` 的版本与目标版本一致。不存在 → 判定分支未拉出，**停止并告知用户**，禁止私自创建/拉取版本分支，也不得把源提交推到错误分支。
   - 源版本同样按 pom 判断：当前工作分支 pom 版本即其所属版本（如 develop 的 pom 为 `202601.10.000-SNAPSHOT` 即源版本为 10.000）。

1. **定位源提交**：`git log --oneline -- <源文件>`，找到源任务对应的 commit（提交信息含「任务编号: <源任务号>」）
2. **确认同步文件**：列出源提交涉及文件，与用户确认需同步/跳过哪些（如批量工具可能不需要同步）
3. **worktree 隔离**：为避免干扰当前分支未提交改动，为每个目标版本分支创建 worktree：
   `git worktree add -b <临时分支> ../<目录> origin/<目标版本分支>`
4. **cherry-pick**：在 worktree 内 `git cherry-pick -n <源commit>`，按需恢复/删除不同步的文件（`git restore --staged --worktree <文件>` 或 `git rm`）
   - ⚠️ **高版本 → 低版本不得盲目 cherry-pick**。同步前必须逐文件核对低版本分支是否具备前置条件：
     - 新增的**依赖/库**（如 jsoup）低版本是否已有，缺则需连同 pom 一起带，且确认低版本可用版本
     - 同步代码引用的**新类/新方法/新 API** 在低版本是否存在（低版本可能还没这个接口）
     - 被改的**文件在低版本是否存在、结构是否一致**（可能在低版本中已被删除或改写过）
     - 冲突不能一律"取新"，要结合低版本既有逻辑判断是否需适配
   - 若低版本前置缺失，须评估是**只带最小改动**还是**需额外适配**，必要时与用户确认同步范围，而非整体照搬
5. **构建验证**：`mvn -pl <受影响模块> compile -DskipTests`，确认 BUILD SUCCESS
6. **提交**：提交信息**强制使用 `git-commit-workflow` 模板**（每字段一行，禁用 `git commit -m` 单行），即：
   ```
   [修改单编号]: <该分支版本自己的任务号>
   [缺陷编号]:
   [任务编号]: <该分支版本自己的任务号>
   [需求编号]: <需求编号>
   [修改补充说明]: <本次同步内容>
   ```
   **「修改单编号」「任务编号」必须用该分支版本自己的任务号**（如源任务 `T...-1` 同步到 00.008 分支时用 `T...520-1`），不是源任务号。
   - `git-commit-workflow` 为 `disable-model-invocation`，**需提示用户运行 `/git-commit-workflow`** 完成规范提交
7. **【人工操作】平台改状态**：提交后 push 前，**必须提示用户人工到效能平台把该目标分支版本对应的任务状态改为「完成」**，否则 push 会被远程 hook 拦截。明确告知用户"请在平台将任务 X 状态改为完成后告诉我，我再执行 push"。等待用户确认已完成后再继续
8. **推送**：`git push origin <临时分支>:<目标版本分支>`
   - 若被拒（远程有更新），先 `git fetch` + `git rebase origin/<目标版本分支>` 再推
   - 远程 hook 校验「修改单编号」必须属于该分支版本、且任务状态为完成，否则会被拒
9. **清理**：删除临时 worktree 与分支

## 输出

向用户汇总：
- 需求挂载的版本清单
- 同步的任务（内容/启动/工时）与代码（分支/commit）结果
- 各版本是否已对齐

## 注意事项

- 共享版本分支的代码同步属于高风险操作，**执行 git 变更前须向用户确认目标分支与是否推送**
- 目标任务状态若已是「待集成/待测试」，同步需谨慎，避免覆盖他人已完成内容
- 提交信息「修改单编号」必须匹配分支版本，否则 push 被 hook 拒绝
- 用 worktree 隔离目标分支，绝不直接在当前工作分支切换
