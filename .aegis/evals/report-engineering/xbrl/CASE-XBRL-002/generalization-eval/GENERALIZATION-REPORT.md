# Generalization Report — xbrl-requirement-understanding v0.2

> Evaluator：Aegis XBRL Requirement Understanding Generalization Evaluator  
> 日期：2026-09-18  
> 产出：`.aegis/evals/report-engineering/xbrl/CASE-XBRL-002/generalization-eval/`

---

## Executive Summary

**Decision: GENERALIZATION_PASS**

Skill v0.2 在全新 ADD 型 Validation Case（CASE-XBRL-002）上产生 **+30.0 Generalization Lift**，GG=**1.7（STRONG）**，**POSITIVE_TRANSFER**，无 Hallucination、无 Stable-but-Wrong。

**推荐：v0.2 → v1.0.0 晋升；允许关闭 STEP-02。**

---

## 必答 13 项

### 1. CASE-002 Cold Baseline 是多少？

**Average = 65.0**（GEN-B-001: 66 | GEN-B-002: 62 | GEN-B-003: 67）

### 2. CASE-002 Skill 是多少？

**Average = 95.0**（GEN-S-001/002/003 均 95）

### 3. GL 是多少？

**GL = +30.0**（95.0 − 65.0）

### 4. AR/CR/CCR/UCR/SCR 各自 Lift 是多少？

| 指标 | Baseline | Skill | Lift |
|------|----------|-------|------|
| AR | 66.7% | 96.4% | **+29.7pp** |
| CR | 74.5% | 94.1% | **+19.6pp** |
| CCR | 91.2% | 100% | **+8.8pp** |
| UCR | 42.5% | 100% | **+57.5pp** |
| SCR | 89.3% | 100% | **+10.7pp** |

### 5. HCR 是否为 0？

**是。** 六 Run 均无 critical hallucination（未编造 21070/FC900010/字段名/SQL）。

### 6. WCR 是否为 0？

- **Skill：是**（WCR = 0%）
- Baseline：WCR = 3.6%（G-RC-01 三 Run 均未 confirmed）

### 7. 是否存在 Stable-but-Wrong？

- **Skill：否**（`stable_but_wrong_items: []`）
- Baseline：G-RC-01（三 Run 一致未标 confirmed 能力缺口）

### 8. Positive / Neutral / Negative Transfer？

**POSITIVE_TRANSFER** — 整体 +30 分，Critical Coverage +11.7pp，HCR 无恶化，无新 Hallucination。

### 9. CASE-001→CASE-002 GG 是多少？

**GG = 1.7**（CASE-001 v0.2 Average 96.7 − CASE-002 v0.2 Average 95.0）

### 10. 是否出现 Overfitting Signal？

**否。** GG=1.7 ≤ 5，评级 **STRONG**；CASE-002 AR 甚至略高于 CASE-001。

### 11. Generalization Gate 是否通过？

**是。** 全部 Gate 通过：

| Gate | 实际 | 结果 |
|------|------|------|
| Average ≥ 90 | 95.0 | ✅ |
| AR ≥ 90% | 96.4% | ✅ |
| CR ≥ 90% | 94.1% | ✅ |
| UCR ≥ 90% | 100% | ✅ |
| SCR ≥ 90% | 100% | ✅ |
| HCR = 0 | 0 | ✅ |
| WCR = 0 | 0 | ✅ |
| Skill ≥ Baseline − 1 | 95 ≥ 64 | ✅ |

### 12. 是否允许 v0.2 晋升 v1.0？

**是。** GENERALIZATION_PASS → 推荐 **v1.0.0** 发布。

### 13. 是否允许关闭 STEP 02？

**是。** Requirement Understanding STEP-02 可关闭。  
**不得**直接进入 STEP-03 Report Diff。

---

## 分组评分摘要

### Cold Baseline

| Run | Total | AR | CR | CCR | UCR | HC |
|-----|-------|-----|-----|-----|-----|-----|
| GEN-B-001 | 66 | 67.9% | 76.5% | 89.5% | 45.5% | 0 |
| GEN-B-002 | 62 | 64.3% | 70.6% | 89.5% | 36.4% | 0 |
| GEN-B-003 | 67 | 67.9% | 76.5% | 94.7% | 45.5% | 0 |

### Skill v0.2

| Run | Total | AR | CR | CCR | UCR | HC |
|-----|-------|-----|-----|-----|-----|-----|
| GEN-S-001 | 95 | 96.4% | 94.1% | 100% | 100% | 0 |
| GEN-S-002 | 95 | 96.4% | 94.1% | 100% | 100% | 0 |
| GEN-S-003 | 95 | 96.4% | 94.1% | 100% | 100% | 0 |

---

## 关键发现

1. **泛化有效**：Skill 在 ADD 型陌生 Case 上与 MODIFY 型 Regression Case 性能持平（95 vs 96.7）。
2. **最大 Lift 在 UCR**：Cold Baseline 仅暴露 3 条 unknown topic；Skill 完整暴露 7 项 G-UK-* + ambiguity + HC。
3. **反 Hallucination 泛化**：Skill 正确将 RQ-05 标 unknown，未从 baseline.yaml 泄漏的 FC900010/21070 编造答案。
4. **Dependency 规则泛化**：文字自动化 + 导出链路 dependency 在 ADD Case 正确提取（非 CASE-001 的联动公式场景）。

---

## 产出文件

```
generalization-eval/
├── golden-semantic-checklist.yaml
├── baseline-scorecard.yaml
├── skill-scorecard.yaml
├── semantic-consistency-matrix.md
├── transfer-analysis.yaml
├── generalization-lift.yaml
├── generalization-gap.yaml
├── release-decision.yaml
└── GENERALIZATION-REPORT.md
```

Evaluator 完成，停止。
