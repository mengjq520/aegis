---
name: security-review
type: skill
description: >
  对代码差异做证据化安全审查（PR/commit/diff）。触发：安全差异审查、security-review、differential security review。
  普通 diff 评审、变更影响和爆炸半径走 graph-navigate；质量与性能审查走 workflows/policies/review.yml（profile=code-readonly）。
version: 2.1.0
status: stable
responsibility: 对指定代码差异生成证据化安全审查报告
targets: [claude]
tier: extension
risk: medium
triggers:
  - security-review
  - 安全差异审查
  - differential security review
dependencies:
  mcp: []
inputs:
  - name: diff_range
    required: false
    description: PR / commit range / working tree diff；缺省时由 git 状态推导
  - name: focus
    required: false
    description: 可选关注面（auth、crypto、外部调用等）
outputs:
  - name: security_report
    format: markdown
    description: 含证据、爆炸半径与严重级别的差异安全审查报告文件
boundaries:
  - 默认产出报告，不直接修改业务代码（除非用户明确要求修复）
  - 发现必须有证据（路径、行号、攻击场景）；禁止无依据臆测
  - 不替代正式安全审计或合规签字流程
  - 非安全的调用链/影响面分析交给 graph-navigate
failure_codes:
  - code: EMPTY_DIFF
    meaning: 无可审查的变更
  - code: HISTORY_UNAVAILABLE
    meaning: git 历史不足以支撑回归比对
  - code: SCOPE_TOO_LARGE
    meaning: 变更范围过大，需拆分或明确 focus
gates:
  - none
allowed-tools: Read Write Grep Glob Bash
tags: [security, review, differential, git, java]
updated: 2026-09-11
---

# 差异安全审查

对 PR、commit 或 diff 做证据化安全审查。每条发现要有路径、行号和攻击场景。默认只写报告，不改业务代码。

空 diff 停止。只改文档、只做格式化、或用户只要摘要时，不做这份审查。全新代码没有基线可比，改走常规 code review。

按顺序做，只读当前这一步的文件：

1. 取 diff，用 `references/methodology.md` 的 Phase 0 做分诊，再完成其中 Phase 1–4。
2. 出现下列任一情况时再读 `references/adversarial.md`：删过 security、CVE、fix 相关代码；去掉权限注解或把方法改成 public；删了校验又没有替代；新增外部调用且没有校验；HIGH 且调用方很多。
3. 要核对某一类漏洞时，只读 `references/patterns.md` 里对应的一节。
4. 写报告时读 `references/reporting.md`。报告必须落成文件。

有人用「PR 很小」「我熟悉」「只是重构」要求跳过时，读 `references/triage.md`。

交付前核对：变更文件都看过，删掉的安全代码有 git blame，HIGH 有爆炸半径，发现带行号和 commit。
