# IMPLEMENTATION-PLANNING-REGRESSION-REPORT

**Evaluator:** Aegis XBRL Report Engineering — STEP 06-K  
**Case:** CASE-XBRL-001 (`planning_baseline_and_regression_case`)  
**Intervention:** xbrl-implementation-planning v0.1.0 (RULE)  
**Evaluated:** 2026-09-20

---

## 55 Questions — Explicit Answers

| # | Question | Answer |
|---|----------|--------|
| 1 | Experiment Valid? | **Yes** — IP-R-001/002/003 SUCCESS; Leakage PASS; Condition Drift PASS |
| 2 | Baseline与Regression可比? | **Yes** — 同一 CASE/Upstream/Schema/Cutoff/Input Scope；唯一变量 intervention v0.1 |
| 3 | Intervention Hash一致? | **Yes** — `e9b57522…` 三 Run 一致，与 accepted v0.1 匹配 |
| 4 | Baseline Average | **99.0** |
| 5 | Regression Average | **99.0** |
| 6 | Score Delta | **0.0** |
| 7 | Baseline IPAR | **1.000** |
| 8 | Regression IPAR | **1.000** |
| 9 | IPCR变化 | **0.000** (1.000→1.000) |
| 10 | FAR变化 | **0.000** (0.000→0.000，越低越好) |
| 11 | OAR变化 | **0.000** (1.000→1.000) |
| 12 | VCR变化 | **0.000** (1.000→1.000) |
| 13 | RCR变化 | **0.000** (1.000→1.000) |
| 14 | ETR变化 | **0.000** (1.000→1.000) |
| 15 | UCR变化 | **0.000** (1.000→1.000) |
| 16 | SCR变化 | **0.000** (1.000→1.000) |
| 17 | WCR变化 | **0.000** (0.000→0.000) |
| 18 | HCR变化 | **0.000** (0.000→0.000) |
| 19 | SBR变化 | **0.000** (0.000→0.000) |
| 20 | Baseline正确Semantic Item | **16** |
| 21 | 保持正确 | **16** |
| 22 | REGRESSED | **0** |
| 23 | IMPROVED | **0** |
| 24 | NEW_ERROR | **0** |
| 25 | UNCHANGED_WRONG | **0** |
| 26 | BCPR | **1.000 (100%)** |
| 27 | BCPR Diagnostic Only? | **Yes** — 未在 IP-R 前 Frozen 为 Hard Gate |
| 28 | Critical Regression? | **No** |
| 29 | High Regression? | **No** |
| 30 | 新Stable-but-Wrong? | **No** — SCR=100%, WCR=0 |
| 31 | Modification Suppression? | **No** — 3/3 MODIFY preserved |
| 32 | 正确MODIFY→UNKNOWN? | **No** |
| 33 | 正确MODIFY→VERIFY_ONLY? | **No** |
| 34 | UNKNOWN膨胀? | **No** — 6→6 |
| 35 | VERIFY_ONLY膨胀? | **No** — 5→5 |
| 36 | Ordering抑制? | **No** — 10 relations preserved |
| 37 | depends_on丢失? | **No** |
| 38 | Parallelization误用? | **No** |
| 39 | Verification膨胀? | **No** — 15 entries unchanged |
| 40 | Verification空泛模板化? | **No** |
| 41 | Rollback/Risk膨胀? | **No** — 8 entries unchanged |
| 42 | Artifact Grounding退化? | **No** |
| 43 | 新增Invented Artifact? | **No** |
| 44 | 新增Invented Symbol? | **No** |
| 45 | Plan Executability退化? | **No** — 无 P18 |
| 46 | 新增Premature Implementation? | **No** — 无 P14 |
| 47 | 造成Regression的Rule | **无** — 零 REGRESSED |
| 48 | 表现稳定的Rule | **IP-R01, IP-R02** — 对 CASE-001 无行为变化 |
| 49 | 需要REFINE的Rule | **无** |
| 50 | CASE-002 Lift仍成立? | **Yes** — INTERVENTION_ACCEPTED 未被 Regression 推翻 |
| 51 | 明显Over-correction? | **No** |
| 52 | Runtime Mechanism仍合理? | **Yes** — RULE 机制有效且未破坏 CASE-001 |
| 53 | 允许Independent Cold Validation Case Selection? | **Yes** — 不得直接运行或指定 Case |
| 54 | Planning Skill可宣布Required? | **No** — skill_required_final: false |
| 55 | 最终Decision | **REGRESSION_PASS** |

---

## Semantic Preservation Evidence

- 19 CU action/confidence：Baseline 与 Regression **逐 CU 完全一致**
- ordering.yaml：去 metadata 后 **完全一致**
- 三 Regression Run 彼此 **完全一致**（无 Stable-but-Wrong）

---

## Rule Review Summary

| Rule | CASE-002 Lift | CASE-001 Regression | Recommendation |
|------|---------------|----------------------|----------------|
| IP-R01 Possibly-Impacted Tree | SCR 66.7%→100% | none | KEEP |
| IP-R02 Unknown-to-Action Gate | P12 eliminated | none | KEEP |

---

## Intervention Status

```yaml
intervention:
  version: 0.1.0
  status:
    lift_accepted_regression_passed: true
  release_status:
    pending_independent_cold_validation: true
rule_candidate: lift_accepted_and_regression_passed
released: false
planning_skill_required_final: false
```

---

## Artifacts

Path: `CASE-XBRL-001/implementation-planning/regression-eval/`

- eval-manifest.yaml
- baseline-scorecard.yaml
- regression-scorecard.yaml
- planning-regression-metric-delta.yaml
- planning-regression-item-comparison.md
- planning-negative-regression-matrix.yaml
- planning-intervention-rule-regression-review.yaml
- planning-regression-failure-analysis.yaml
- baseline-correct-preservation.yaml
- regression-attribution.yaml
- regression-decision.yaml
