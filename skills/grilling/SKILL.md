---
name: grilling
type: skill
description: >
  对计划、设计或开放决策做决策树式追问，逐分支闭合直至与用户达成共享理解。
  触发：grilling、grill、榨干决策、对齐计划、决策树追问、压力测试方案。
version: 1.0.0
status: stable
responsibility: 将一个主题的开放决策逐项闭合为共享理解
targets: [claude]
tier: optional
risk: low
triggers:
  - grilling
  - grill
  - 榨干决策
  - 对齐计划
  - 决策树追问
  - 压力测试方案
  - 把计划问清楚
dependencies:
  mcp: []
  scripts: []
inputs:
  - name: subject
    required: true
    description: 要对齐的主题（计划摘要、开放决策列表、功能意图等）
  - name: run_record
    required: false
    description: 运行记录路径；有则把闭合结论写回「决策对齐」节
outputs:
  - name: alignment
    format: markdown
    description: 已闭合决策、剩余开放项、是否达到共享理解
boundaries:
  - 只做对齐访谈与结论记录，不写业务代码、不标「用户确认计划 | done」
  - 一次只问一个决策问题；不得一次抛出多题
  - 事实类问题优先查环境（任务单、代码、运行记录），决策类问题必须问用户
  - 每个问题给出推荐答案与理由，再等用户拍板
  - 未确认「已达共享理解」前，不得进入开发或自行推进实现
failure_codes:
  - code: SUBJECT_MISSING
    meaning: 未给出要对齐的主题
  - code: USER_ABORTED
    meaning: 用户中止对齐
  - code: OPEN_BRANCHES_REMAIN
    meaning: 仍有未闭合决策分支，不得宣称对齐完成
gates:
  - user-confirm
tags: [alignment, planning, optional]
updated: 2026-08-01
---

# grilling（决策对齐）

把开放决策压成可执行的共享理解。吸收自工程实践中的 grilling：逼决策树闭合，而不是只列「缺什么信息」。

与 `.aegis/templates/clarification.yml` 分工：

| 模板/Skill    | 职责                                     |
| ------------- | ---------------------------------------- |
| clarification | P0 信息缺失时阻断；列假设与风险          |
| grilling      | 信息够起步时，把「怎么做」的分支逐个拍板 |

## 何时触发

- `/do-task` / `/create-feature` 在需求清晰度通过后、用户确认计划前，存在 2 个及以上未决设计/范围分支
- 用户显式说「grill / 榨干决策 / 对齐计划」
- 高风险或跨模块方案，计划看似完整但关键取舍未闭合

可跳过：纯机械小改且无开放决策（在运行记录写 `决策对齐 | skipped：无开放分支`）。

## 执行步骤

1. **收集开放分支**  
   从任务单、澄清结论、计划草稿中列出决策点（范围取舍、接口形态、兼容策略、验证方式等）。事实可查的自行查，不提问。

2. **逐题追问（一次一题）**  
   对每个分支：
   - 陈述决策点与选项
   - 给出**推荐答案 + 理由**（默认推荐更小改动、更可验证的一侧）
   - 等用户回复后再问下一题  
     依赖关系：先决决策未定，不跳到下游分支。

3. **闭合检查**  
   全部负载决策闭合后，输出摘要并请用户确认「已达共享理解」。  
   未确认 → `OPEN_BRANCHES_REMAIN`，停止，不得开发。  
   若仍有 2+ 实现方案且用户明确要求对比落地：询问是否隔离探索（另开 git worktree + 独立运行记录）。默认推荐不隔离、选定一个方案。原业务工作树不得并行第二个执行 Workflow。

4. **写回运行记录（若有）**  
   在运行记录增加或更新：

   ```markdown
   ## 决策对齐（grilling）

   - 状态：done / skipped / blocked
   - 已闭合：
     - …
   - 推荐被采纳 / 被否决：
     - …
   - 共享理解确认：pending / done
   ```

   **禁止**在本 Skill 内将「用户确认计划」标为 done；计划确认仍走 Workflow 原闸门。

## 边界

- 允许：追问、推荐、更新运行记录「决策对齐」节
- 禁止：改业务代码、绕过计划/Pattern/高风险 Hook、代替用户做最终确认
