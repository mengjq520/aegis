---
name: wiki-maintain
type: skill
description: >
  把任务运行记录编译为持久经验 Wiki：失败模式、成功策略、演化日志。
  触发：编译经验 wiki、更新失败模式、WikiSkill maintain。
version: 0.1.0
status: draft
responsibility: 将任务执行轨迹编译为可检索的经验 Wiki 并保持其跨迭代累积
targets: [claude]
tier: optional
risk: low
triggers:
  - wiki-maintain
  - 经验 wiki
  - 编译失败模式
  - 更新技能影响账本
dependencies:
  mcp: []
  scripts: []
inputs:
  - name: task_id
    required: false
    description: 运行记录编号；缺省取最近一条非夹具 runs
outputs:
  - name: wiki_index
    format: markdown
    description: 更新后的 wiki/index.md 摘要，以及建议走 add-capability 的 Skill 列表
boundaries:
  - 不修改业务代码、不修改 Skill 正文（Skill 变更走 add-capability）
  - 不把 Wiki 注入执行上下文
  - 不写入调试噪声、密钥、完整对话
  - 不覆盖已有 pattern 页全文；只增量补丁
  - 不回滚 Wiki
failure_codes:
  - code: MISSING_RUN_RECORD
    meaning: 找不到对应运行记录
  - code: EMPTY_TRACE
    meaning: 运行记录没有可编译的成功或失败证据
  - code: NOISE_ONLY
    meaning: 仅有调试噪声，拒绝写入 Wiki
gates:
  - none
tags: [wiki, learning, optional]
updated: 2026-09-01
---

# 经验 Wiki 维护

把任务轨迹编译成可检索的失败模式与成功策略。本 Skill 只写 `.aegis/wiki/`（业务仓 `.claude/.aegis/wiki/`），不改 Skill。

写 `wiki/patterns/` 与 `wiki/index.md` 的唯一入口是本 Skill。`skill-evolve` 只快照已维护 Wiki，禁止从评测 outcome 另编 pattern。`--persist-wiki` 只向 `logs.md` 追加演化实验行，不写 pattern 页，不发布 Skill。编译完成后按 `agents/evolution-steward.md` 给出是否跑闭环的 Verdict；本 Skill 仍不改 Skill。

## 何时执行

- 运行记录任务状态为 `FAILED`：必须执行；「经验提炼」只能 `done`。
- 其他完成态：询问用户（选项必须含本 Skill）；跳过须在运行记录「经验提炼」写 skipped 及原因。
- 用户显式说「编译经验 wiki / wiki-maintain」。
- Hook 会拒绝没有「经验提炼」的 COMPLETED/FAILED。回填或工时不是本 Skill。

执行本 Skill 时任务已离开 ANALYZING/PLANNING/EXECUTING/VALIDATING，因此可以 Read Wiki。

## 执行步骤

1. **读轨迹**  
   读取 `.aegis/runs/<task_id>.md`（或 `.claude/.aegis/runs/`）：任务状态、AC 覆盖、验证失败、审查 P0/P1、用户改计划。  
   若存在 `.aegis/runs/raw/<task_id>/trace.jsonl`，或 evolution rollout 的 `.aegis/runs/raw/evolutions/<evolution-id>/iter-<k>/cases/<case-id>/trace.jsonl` 与 `outcome.json`，按需 Read 做根因分析；禁止把完整轨迹写回 Wiki。  
   没有记录则 `MISSING_RUN_RECORD` 停止。没有可观察的成功/失败证据则 `EMPTY_TRACE` 停止。

2. **读现有 Wiki**  
   读取 `wiki/index.md` 与 `wiki/skill-impact.md`，找是否复发。

3. **编译（成功与失败都处理）**
   - 能对应到已有 `wiki/patterns/<id>.md`：只追加「证据」行和必要的已验证/已拒绝做法。禁止整页重写。
   - 否则按 `references/pattern-template.md`（仓内镜像：`wiki/patterns/_template.md`）新建一页，并在 `index.md` 追加一行。
   - 新页必须填写：来源、适用条件、关联能力、证据标识、状态、失效日期。`expired` / `conflicted` 条目写入后不得再当有效经验使用。
   - 标题与做法必须是跨模型仍成立的一般程序。出现模型名、厂商口癖、一次性调试命令 → 丢掉该条；若全部如此则 `NOISE_ONLY`。

4. **记账**  
   `logs.md` 按时间倒序追加：日期、task_id、新建/更新的 pattern id、跳过原因。禁止删除已有条目。

5. **不改 Skill**  
   若判断某个 Skill 该改，只在输出里写：`建议走 add-capability，target=<skill>，pattern=<id>`。禁止编辑 `skills/*/SKILL.md`。

## 输出

向用户展示：改了哪些 pattern、index 摘要、是否建议改 Skill。不要把 Wiki 正文贴进后续执行计划。
