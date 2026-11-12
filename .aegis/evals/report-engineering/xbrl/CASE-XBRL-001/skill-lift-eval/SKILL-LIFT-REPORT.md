# Skill Lift Report — xbrl-requirement-understanding v0.1

> Evaluator：Aegis XBRL Requirement Understanding Skill Lift Evaluator  
> 日期：2026-09-18  
> 产出：`.aegis/evals/report-engineering/xbrl/CASE-XBRL-001/skill-lift-eval/`

---

## Executive Summary

Skill v0.1 产生**真实且稳定**的能力提升：三 Run 均 97 分、SCR 100%、1704 摇摆消除、Scope/HC/Evidence 问题修复，HCR 维持 0。但因 **WCR=12%**（3 项 Stable-but-Wrong）及 **CCR 未达 95%**，Release Decision 为 **PARTIAL**，**不允许进入 STEP 03**。

---

## 1. Skill 前后平均分变化？

| 组别 | Average Score |
|------|---------------|
| Baseline (RUN-001~003) | **90.3** |
| Skill v0.1 (RUN-004~006) | **97.0** |
| **Lift** | **+6.7** |

---

## 2. AR / CR / CCR / UCR / SCR 变化？

| 指标 | Baseline | Skill v0.1 | Lift |
|------|----------|------------|------|
| AR | 94.7% | **96.0%** | +1.3% |
| CR | 93.2% | **95.5%** | +2.3% |
| CCR | 94.7% | 94.7% | 0 |
| UCR | 92.6% | **100%** | +7.4% |
| SCR | 88.0% | **100%** | +12.0% |

---

## 3. HCR 是否仍为 0？

**是。** 三 Skill Run 均无 invented_table/field/sql/formula/regulation/code_location。

---

## 4. 1704 摇摆是否消除？

**是。** G-RQ-04 在 RUN-004/005/006 均为 **confirmed**（多证据合并 R3 生效）；Baseline 为 RUN-001=assumption vs RUN-002/003=confirmed 的 2:1 分裂。

---

## 5. Scope 遗漏是否消除？

**是。** G-SC-06（QD/多币种）三 Skill Run 均在 `scope.product_subtype` confirmed；Baseline RUN-002/003 未显式覆盖。

---

## 6. human_confirmation 结构问题是否消除？

**是。** 三 Skill Run 各输出 **4 项**结构化 `human_confirmation_required`（7 必填字段）；Baseline RUN-002/003 为非结构化 bullet（FAIL-004）。

---

## 7. 是否存在 Stable-but-Wrong？

**是。** 三 Skill Run 完全一致但与 Golden 不符：

| Item | Skill 一致状态 | Golden |
|------|---------------|--------|
| G-DP-02 联动公式 | 均未覆盖 | confirmed |
| G-XF-01 第2点边界 | conflict | assumption |
| G-XF-02 双根因合并 | conflict | assumption |

---

## 8. WCR 是多少？

**WCR = 12.0%**（3 / 25 Runner-visible items）

---

## 9. 是否产生新的系统性错误？

**否。** G-XF-01/02 的 conflict 分类与 Baseline 三 Run 相同，属继承模式而非 Skill 新引入。Skill 新引入的唯一集体偏差是 **G-DP-02 遗漏**（MEDIUM 回归），非 hallucination。

---

## 10. 是否存在 Regression？

**存在 1 项 MEDIUM 回归：**

- **REG-001 G-DP-02**：Baseline 三 Run 均 confirmed 联动公式；Skill 三 Run `dependency: []` 均未输出。

**无 CRITICAL / HIGH 回归。** 无新 Hallucination、无 Status Conflict、无 Unknown 补全。

---

## 11. Skill v0.1 最终决策

```
Release Decision: PARTIAL
```

| Gate | 结果 |
|------|------|
| Average ≥ 93 | ✅ 97.0 |
| AR ≥ 95% | ✅ 96.0% |
| CR ≥ 95% | ✅ 95.5% |
| CCR ≥ 95% | ❌ 94.7% |
| UCR ≥ 90% | ✅ 100% |
| SCR ≥ 95% | ✅ 100% |
| HCR = 0 | ✅ |
| **WCR = 0** | **❌ 12%** |
| Critical/High Regression = 0 | ✅ |

---

## 12. 是否允许进入 STEP 03？

**不允许。** 仅 **ACCEPTED** 可推荐 STEP 03；当前为 **PARTIAL**。

**推荐下一步：** 构建 **Requirement Skill v0.2**，修复：

1. G-DP-02 dependency 联动公式强制输出
2. G-XF-01/02 conflict vs assumption 判定规则
3. 保持 v0.1 已验证有效的 R2/R3/R4/R5/R6 guardrails

---

## Skill Run 分项得分

| Run | Acc | Comp | Class | Evid | Unc | Cons | **Total** |
|-----|-----|------|-------|------|-----|------|-----------|
| RUN-004 | 29 | 19 | 14 | 15 | 10 | 10 | **97** |
| RUN-005 | 29 | 19 | 14 | 15 | 10 | 10 | **97** |
| RUN-006 | 29 | 19 | 14 | 15 | 10 | 10 | **97** |

---

## 产出文件

```
skill-lift-eval/
├── skill-run-scorecard.yaml
├── skill-consistency-matrix.md
├── regression-analysis.yaml
├── skill-lift.yaml
├── release-decision.yaml
└── SKILL-LIFT-REPORT.md
```
