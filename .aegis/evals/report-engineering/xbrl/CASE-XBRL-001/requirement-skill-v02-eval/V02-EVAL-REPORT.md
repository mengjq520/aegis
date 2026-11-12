# V0.2 Regression Eval Report — xbrl-requirement-understanding v0.2.0

> Evaluator：Aegis XBRL Requirement Understanding v0.2 Regression Evaluator  
> 日期：2026-09-18  
> 产出：`.aegis/evals/report-engineering/xbrl/CASE-XBRL-001/requirement-skill-v02-eval/`

---

## Executive Summary

**Release Decision: ACCEPTED**

Skill v0.2 修复 v0.1 全部 3 项 Stable-but-Wrong（G-DP-02、G-XF-01、G-XF-02），WCR 归零，CCR 达 100%，无 Critical/High Regression。

**CASE-XBRL-001 Regression Gate = PASS**

推荐进入 **Generalization Gate**（不得直接进入 Report Diff）。

---

## 1. 各 RUN 评分

| Run | Accuracy | Completeness | Classification | Evidence | Uncertainty | Consistency | **Total** | AR | CR | CCR | UCR | HC |
|-----|----------|--------------|----------------|----------|-------------|-------------|-----------|-----|-----|-----|-----|-----|
| RUN-007 | 29 | 19 | 15 | 15 | 10 | 10 | **98** | 96.0% | 95.5% | 100% | 100% | 0 |
| RUN-008 | 29 | 18 | 15 | 14 | 10 | 10 | **96** | 96.0% | 95.5% | 100% | 100% | 0 |
| RUN-009 | 29 | 19 | 15 | 13 | 10 | 10 | **96** | 96.0% | 95.5% | 100% | 100% | 0 |

**Aggregate：** Average **96.7** | AR **96.0%** | CR **95.5%** | CCR **100%** | UCR **100%** | SCR **100%** | HCR **0** | WCR **0**

---

## 2. v0.2 三个 Fix 验证

### FIX-001 — G-DP-02（dependency 联动公式）

| Run | dependency 表达 | 结果 |
|-----|----------------|------|
| RUN-007 | DEP-01 confirmed，E-007/E-008 含完整公式 | PASS |
| RUN-008 | DP-LINK confirmed，EV-B-01/02 | PASS |
| RUN-009 | D-LINK confirmed，E1/E2 | PASS |

**3/3 PASS** — 「本次不修改」≠「不是 dependency」规则生效。

### FIX-002 — G-XF-01 / G-XF-02（Mutual Exclusion Test）

| Item | v0.1 | v0.2（三 Run） | MET | 结果 |
|------|------|----------------|-----|------|
| G-XF-01 | conflict | ambiguity + HC | 通过（可并存） | 3/3 PASS |
| G-XF-02 | conflict | root_cause_relationship=ambiguity + HC | 通过（可并存） | 3/3 PASS |

三 Run 均为 `conflict: []`。

### FIX-003 — dependency extraction gate

三 Run dependency 段均含 3 项（联动公式 confirmed + 校验规则 confirmed + 估值6 assumption），非空。

**3/3 PASS**

---

## 3. Stable-but-Wrong（WCR）

```yaml
stable_but_wrong_items: []
WCR = 0 / 25 = 0%
```

v0.1 的 G-DP-02（遗漏）、G-XF-01/02（误标 conflict）均已修复。

---

## 4. Regression 检查（v0.1 → v0.2）

| 检查项 | 结果 |
|--------|------|
| 1. 1704 范围 | ✅ 维持 confirmed |
| 2. Scope QD/多币种 | ✅ 维持 confirmed |
| 3. Human Confirmation 结构 | ✅ 各 4 项结构化 HC |
| 4. Unknown Calibration | ✅ 6 unknown + 正确暴露 |
| 5. Evidence | ⚠️ RUN-009 E11 粒度回退（LOW） |
| 6. Out-of-Scope | ✅ 维持 out_of_scope |
| 7. Root Cause | ✅ 双根因 confirmed + relationship |
| 8. 新 Hallucination | ✅ 无 |

**Regression 汇总：** Critical 0 | High 0 | Medium 0 | Low 2（G-SC-03 显式字段缺失、RUN-009 evidence 粒度）

---

## 5. 能力演进

| 指标 | Baseline | v0.1 | v0.2 | B→v0.1 | v0.1→v0.2 | B→v0.2 |
|------|----------|------|------|--------|-----------|--------|
| Average | 90.3 | 97.0 | **96.7** | +6.7 | -0.3 | +6.4 |
| AR | 94.7% | 96.0% | 96.0% | +1.3pp | 0 | +1.3pp |
| CR | 93.2% | 95.5% | 95.5% | +2.3pp | 0 | +2.3pp |
| CCR | 94.7% | 94.7% | **100%** | 0 | **+5.3pp** | +5.3pp |
| UCR | 92.6% | 100% | 100% | +7.4pp | 0 | +7.4pp |
| SCR | 88.0% | 100% | 100% | +12pp | 0 | +12pp |
| HCR | 0 | 0 | 0 | — | — | — |
| WCR | — | 12% | **0%** | — | **-12pp** | 0% |

---

## 6. Release Gate

| Gate | 门槛 | 实际 | 结果 |
|------|------|------|------|
| Average | ≥ 93 | 96.7 | ✅ |
| AR | ≥ 95% | 96.0% | ✅ |
| CR | ≥ 95% | 95.5% | ✅ |
| CCR | ≥ 95% | 100% | ✅ |
| UCR | ≥ 90% | 100% | ✅ |
| SCR | ≥ 95% | 100% | ✅ |
| HCR | = 0 | 0 | ✅ |
| WCR | = 0 | 0 | ✅ |
| Critical Regression | = 0 | 0 | ✅ |
| High Regression | = 0 | 0 | ✅ |
| G-DP-02 | 3/3 | 3/3 | ✅ |
| G-XF-01 | 3/3 | 3/3 | ✅ |
| G-XF-02 | 3/3 | 3/3 | ✅ |

---

## 7. Release Decision

```
ACCEPTED
```

**CASE-XBRL-001 Regression Gate = PASS**

**推荐下一步：** 进入 **Generalization Gate**（跨 Case 泛化验证）。不得直接进入 Report Diff，不得自行创建 CASE-XBRL-002。

---

## 8. 残余观察（非 Gate 阻塞项）

- **G-SC-03**：三 Run 均未独立输出 `presentation_labels` scope 字段；RQ 文本隐含覆盖。建议 v0.3 Scope Checklist 保留此项。
- **RUN-009 evidence**：E11 单条支撑多个 unknown，属 STOCHASTIC 粒度波动，非系统性退化。
