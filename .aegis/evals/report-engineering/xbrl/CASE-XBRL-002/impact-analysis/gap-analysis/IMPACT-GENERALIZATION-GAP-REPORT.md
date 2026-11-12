# IMPACT-GENERALIZATION-GAP-REPORT — STEP 05-G

> Analyzed: 2026-09-18 | Case: CASE-XBRL-002

---

## 1. 为什么 GENERALIZATION_PARTIAL？

Gate 四项未通过：**Average 88<90**、**IAR 72.2%<90%**、**ICR 75%<90%**、**WCR 11.1%≠0**。核心配置表识别与 unknown 校准优秀，但 **4 项 CAPABILITY_GAP**（2 遗漏 + 2 Stable-but-Wrong）阻碍 PASS。

## 2. 哪些 Gate 没有通过？

Average、IAR、ICR、WCR（见 release-decision.yaml generalization_gate_checklist）

## 3. 哪些 Metric 下降？

| 显著下降 | Delta |
|----------|-------|
| IAR | -27.8pp |
| ICR | -25.0pp |
| Average | -11.0 |
| WCR | +11.1pp |
| artifact_identification | -4 |
| impact_coverage | -3 |
| impact_classification | -2 |

## 4. 最大 Gap 是什么？

**GAP-CAP-003** — txbrl_instancebase Stable-but-Wrong（impacted→possibly_impacted），直接贡献 WCR，severity high。

## 5–10. Gap 计数

| 类型 | 数量 |
|------|------|
| CAPABILITY_GAP | **4** |
| COVERAGE_GAP | **2** |
| DATASET_GAP | **2** |
| EVALUATOR_GAP | **1** |
| UPSTREAM_ERROR | **0** |
| EXPERIMENT_GAP | **0** |

## 11–12. Stable-but-Wrong

**是**，2 项：
1. **txbrl_instancebase** — 三 Run possibly_impacted，Golden impacted
2. **导出入口** — 三 Run verification_only，Golden possibly_impacted

## 13–18. 系统性问题

| # | 问题 | 答案 |
|---|------|------|
| 13 | Dependency-as-Impact | **否** |
| 14 | False Impact | **否** |
| 15 | Missed Impact | **是** — TemplateAtomImpl、InstanceServiceImpl |
| 16 | Verification-only 遗漏 | **否**（mount 是 status 错误） |
| 17 | Artifact Hallucination | **否** |
| 18 | Symbol Hallucination | **否** |

## 19–20. IAGG & Negative Transfer

- **IAGG = 11.0 (WARNING)** — ADD Case 服务层探索不足 + Stable-but-Wrong
- **Negative Transfer = false** — 未套用 CASE-001 取数模式

## 21. CASE-002：能力失败还是覆盖不足？

**以能力失败为主**（已覆盖空间内 4 项 CAPABILITY_GAP）；覆盖不足（2 项 COVERAGE_GAP）是次要、非 PARTIAL 主因。

## 22–24. Skill 判断

- **skill_intervention_required: true**
- **不创建 Skill** — 使用 intervention-spec.yaml 四条通用 Contract 规则：
  - INT-001 Atom 层探索
  - INT-002 实例创建链
  - INT-003 表级 impacted 语义
  - INT-004 Mount vs Chain 边界
- 若不做 intervention → 下一步 **PREPARE CASE-XBRL-003** + Dataset enrichment

## 25–26. CASE-002 / CASE-003

- **CASE-002**：当前保留 **independent_validation** 历史；intervention 应用后 → **development_case**
- **CASE-003**：**必须引入** 作新 Cold Validation

## 27–29. 路由

| 项 | 值 |
|----|-----|
| STEP 05 关闭 | **否** |
| STEP 06 Discovery | **允许**（探索模式，非正式 Release） |
| 最终 Decision | **CAPABILITY_FIX_REQUIRED** |

---

## Decision Matrix 选择理由

选 **CAPABILITY_FIX_REQUIRED** 而非 NEW_VALIDATION_CASE_REQUIRED：
- 存在 **系统性 Capability Gap** 且 **阻碍 Generalization**（WCR>0, ICR/IAR<90%）
- Coverage Gap 存在但 **不解释** Stable-but-Wrong 和 Missed Impact

未选其他：
- EVALUATOR_FIX：仅 1  minor gap，非主因
- UPSTREAM：0
- DATASET：2 项次要
- EXPERIMENT：0

---

## 产出清单

```
gap-analysis/
├── gap-analysis-manifest.yaml
├── impact-generalization-gap-ledger.yaml
├── metric-delta-matrix.md
├── root-cause-analysis.md
├── capability-vs-coverage.md
├── gap-decision.yaml
└── IMPACT-GENERALIZATION-GAP-REPORT.md

intervention/
└── intervention-spec.yaml
```
