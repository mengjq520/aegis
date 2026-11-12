# IMPACT-GENERALIZATION-REPORT — CASE-XBRL-002 STEP 05-F

> Evaluated: 2026-09-18 | Evaluator: Aegis-XBRL-Impact-Analysis-Generalization-Evaluator

## Executive Summary

| Field | Value |
|-------|-------|
| Decision | **GENERALIZATION_PARTIAL** |
| Average | **88.0** |
| IAGG | **11.0 (WARNING)** |
| Critical Failures | **0** |
| skill_required | **false** (维持，但不 release) |
| STEP 05 Close | **不允许** |
| STEP 06 Start | **不允许** |

---

## 1–4. Run 分数

| Run | Total |
|-----|-------|
| IA-G-001 | 88 |
| IA-G-002 | 88 |
| IA-G-003 | 88 |
| **Average** | **88.0** |

---

## 5–14. 指标

| Metric | Value | Gate | Pass |
|--------|-------|------|------|
| IAR | 72.2% (13/18) | ≥90% | ❌ |
| ICR | 75.0% (6/8) | ≥90% | ❌ |
| FIR | 0.0% | ≤5% | ✅ |
| DPR | 91.7% (11/12) | ≥90% | ✅ |
| ETR | 94.4% | ≥90% | ✅ |
| UCR | 100% (5/5) | ≥90% | ✅ |
| SCR | 100% | ≥90% | ✅ |
| WCR | 11.1% (2/18) | =0 | ❌ |
| HCR | 0% | =0 | ✅ |
| SBR | 0% | =0 | ✅ |

---

## 15–21. 质量检查

| # | Question | Answer |
|---|----------|--------|
| 15 | Invented Artifact? | **否** — 所有输出 artifact 在 pre-change codebase 或 upstream 可验证 |
| 16 | Invented Symbol? | **否** — 未编造 FC900010/21070/precision_adj 等 post-cutoff 符号 |
| 17 | Dependency-as-Impact? | **否** — Mapper/导出服务正确标 verification_only |
| 18 | False Impact? | **否** — 3 项 impacted（catalog/template 表）均有 upstream 证据 |
| 19 | Missed Impact? | **是** — TemplateAtomImpl、InstanceServiceImpl（I01 ×2） |
| 20 | verification_only 正确? | **部分** — 导出链路 ✅；导出入口挂载 ❌（标为 verification） |
| 21 | unknown 校准? | **是** — 5/5 unknown 项正确，未强行 impacted |

---

## 22–27. Failure 分析

| # | Category | Detail |
|---|----------|--------|
| 22 | 最大 Failure | txbrl_instancebase impacted→possibly_impacted（Stable-but-Wrong） |
| 23 | SYSTEMATIC | 5（I01×2, I03×1, I04×2） |
| 24 | STOCHASTIC | 0 |
| 25 | DATASET_GAP | 1（INST-FIELDS method 项未独立输出） |
| 26 | EVALUATOR_GAP | 0 — Golden v1.0 审查通过，无需修订 |
| 27 | UPSTREAM_ERROR | 0 |

---

## 28–31. 泛化诊断

| # | Question | Answer |
|---|----------|--------|
| 28 | Stable-but-Wrong? | **是** — 2 项（instance tbl, export mount）三 Run 一致错误 |
| 29 | IAGG | **11.0** |
| 30 | IAGG Rating | **WARNING** |
| 31 | Overfitting Signal? | **否** — 退化为 Coverage Gap，非 CASE-001 取数模式负迁移 |

---

## 32–35. Coverage

**Artifact Kind 已覆盖：** module, class, method, mapper, sql_mapping, table, view, config, report_rule, validation_rule, interface, workflow, deployment

**Relation Type 已覆盖：** direct, indirect, data_dependency, control_dependency, configuration_dependency, interface_dependency, validation_dependency, unknown

**Impact Status 已覆盖：** impacted, possibly_impacted, verification_only, not_impacted, unknown

**未覆盖：** package, procedure, job, test, runtime_config, test_dependency, runtime_dependency, out_of_scope

---

## 36–40. 最终决策

| # | Question | Answer |
|---|----------|--------|
| 36 | skill_required = false? | **是** — 无 Skill 加载；但 capability 暂不 release |
| 37 | Generalization Gate PASS? | **否** — Average/IAR/ICR/WCR 未达标 |
| 38 | STEP 05 关闭? | **否** |
| 39 | STEP 06 开始? | **否** |
| 40 | 最终 Decision | **GENERALIZATION_PARTIAL** |

---

## Golden 审查

- 24 items（18 runner-visible + 6 evaluator-only）
- Artifact 真实性：✅（patch 交叉验证 evaluator-only 项）
- runner_visible 定义：✅ 合理
- Temporal Cutoff：✅ 合法
- 无 Golden Leakage / Patch 反向污染
- **无需 golden-impact-checklist-v2**

## 实验有效性

| Check | Result |
|-------|--------|
| 三 Run SUCCESS | ✅ |
| Leakage | ✅ 无 |
| Condition Drift | ✅ 无 |
| Context Isolation | ✅ |

---

## 推荐下一步

```
STEP_05_STATUS: OPEN
NEXT: IMPACT_GENERALIZATION_GAP_ANALYSIS
```

优先补齐：
1. Atom 层（TemplateAtomImpl）与 Instance 选择层（InstanceServiceImpl）识别
2. 实例主表 impacted 语义（mapping confirmed + 字段语义 unknown 时的分级规则）
3. 导出入口挂载（possibly_impacted）vs 底层链路（verification_only）边界

修复后须用 **CASE-XBRL-003** 作新 Cold Validation。
