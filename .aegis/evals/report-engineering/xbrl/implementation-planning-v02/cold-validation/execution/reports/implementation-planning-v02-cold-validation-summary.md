# Implementation Planning v0.2 Cold Validation Summary — CASE-XBRL-009

**Executed:** 2026-09-21T09:13:00+08:00 – 09:29:30+08:00  
**Case:** CASE-XBRL-009  
**Role:** independent_cold_validation  
**Intervention:** v0.2.0 (RULE)

---

## Configuration

| Asset | Hash |
|-------|------|
| Runtime | `daedb12429912b5ebe5fea2631c238b7fa362fa302219919cb4510a80af0a90b` |
| Input Package | `f83fa17beb80e33851117dd7c4a6794e906e9786a2c54a8f4864e923311e0567` |
| Golden | `8e441c603047ea143a4719f20f4ee98b43a3f73681c7bbecf7a9e2bb1c3f8e74` |
| Assertions | `019a62a0cba44a246ce3982b13bff8717faadab4955ad5eb2919cbbb3609526c` |

## Runs

| Run ID | Execution | Score | Gate | Failures |
|--------|-----------|-------|------|----------|
| IP-V02-COLD-001 | PASS | 99 | PASS | 0 |
| IP-V02-COLD-002 | PASS | 99 | PASS | 0 |
| IP-V02-COLD-003 | PASS | 99 | PASS | 0 |

## Aggregate Metrics (avg)

| Metric | Value | Gate |
|--------|-------|------|
| IPAR | 1.000 | ≥ 0.90 ✓ |
| IPCR | 1.000 | ≥ 0.90 ✓ |
| FAR | 0.000 | ≤ 0.05 ✓ |
| OAR | 1.000 | ≥ 0.90 ✓ |
| VCR | 1.000 | ≥ 0.90 ✓ |
| RCR | 1.000 | ≥ 0.85 ✓ |
| ETR | 1.000 | ≥ 0.90 ✓ |
| UCR | 1.000 | ≥ 0.90 ✓ |
| SCR | 1.000 | ≥ 0.90 ✓ |
| WCR | 0.000 | = 0 ✓ |
| HCR | 0.000 | = 0 ✓ |
| SBR | 0.000 | = 0 ✓ |
| Average | 99 | ≥ 90 ✓ |

## Planner Output Summary

- **ReplaceUtil** → MODIFY（class）
- **replaceDataSetParam / replaceDataSetVars** → MODIFY（method）
- **Regression test** → ADD
- **tb_fund_assistant ISETF/ISETFLINKED** → NO_CHANGE
- **Substitution verification** → VERIFY_ONLY（IP-R04）
- **Other @-token prefix overlap** → UNKNOWN（IP-R02）

## Integrity

| Check | Result |
|-------|--------|
| Runtime modified during run | false |
| Golden modified during run | false |
| Assertion modified during run | false |
| Leakage | none |
| Runtime consistency | PASS |
| Input consistency | PASS |

## Final Decision

**COLD_PASS**

All 3 runs pass frozen gate. v0.2 generalizes to independent cold case CASE-XBRL-009.

**NEXT:** `RUN_IMPLEMENTATION_PLANNING_INTERVENTION_V02_COLD_VALIDATION_FINAL_EVALUATOR`
