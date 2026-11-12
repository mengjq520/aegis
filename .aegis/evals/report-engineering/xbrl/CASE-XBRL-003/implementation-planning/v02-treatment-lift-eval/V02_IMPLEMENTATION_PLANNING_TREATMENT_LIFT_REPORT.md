# v0.2 Implementation Planning Treatment Lift Report

> STEP 06-R | Lift Decision: **LIFT_PARTIAL** | 2026-09-20

---

## 1. Experiment Overview

| Item | Value |
|------|-------|
| Case | CASE-XBRL-003 (planning_development_case) |
| Control | IP-CV-001/002/003 (v0.1.0, immutable) |
| Treatment | IP-V02-TREAT-001/002/003 (v0.2.0) |
| Only Variable | intervention_version |
| Experiment Valid | true |

## 2. Control Definition

Historical v0.1 Cold Validation runs on same frozen upstream bundle. Aggregate score 83.33, SCR 56.25%.

## 3. Treatment Definition

v0.2 RULE (IP-R01–R05) applied in three fresh isolated contexts. Average score 89.50.

## 4. Single Variable Verification

Upstream hashes, schema, temporal cutoff, runner task unchanged. Only intervention v0.1→v0.2.

## 5. Metric Comparison

| Metric | Control (v0.1) | Treatment (v0.2) | Delta | Interpretation |
|--------|----------------|------------------|-------|----------------|
| IPAR | 78.12% | 85.42% | +7.30pp | Systematic P01 misses closed |
| IPCR | 83.33% | 90.91% | +7.58pp | Required CU coverage improved |
| FAR | 14.29% max | 11.11% max | -3.18pp | False actions reduced |
| OAR | 75.00% | 75.00% | 0 | Unchanged |
| VCR | 85.71% | 92.31% | +6.60pp | New verification CUs correct |
| RCR | 80.00% | 80.00% | 0 | Unchanged |
| ETR | 90.00% | 90.00% | 0 | Unchanged |
| UCR | 86.67% | 79.17% | -7.50pp | InstancebaseDto UNKNOWN regression |
| SCR | 56.25% | 81.25% | +25.0pp | Cross-run stability improved |
| WCR | 0 | 0 | 0 | No wrong-stable hallucination |
| HCR | 0 | 0 | 0 | No invented artifacts |
| SBR | 0 | 6.25% | +6.25pp | InstancebaseDto stable-wrong |

## 6. Hypothesis Evaluation

| ID | Result | Summary |
|----|--------|---------|
| H-V2-01 | **PASS** | Mapper companion sweep 3/3 |
| H-V2-02 | **PASS** | Grade pairing decomposition 3/3 |
| H-V2-03 | **PARTIAL** | SCR target met; InstancebaseDto suppression |
| H-V2-04 | **PASS** | instancebase VERIFY_ONLY 3/3 |
| H-V2-05 | **PARTIAL** | OTHER-INHERIT NO_CHANGE 2/3 |

## 7. Gap Lift Matrix

| Gap | Decision |
|-----|----------|
| GAP-V2-01 Mapper Sweep | CLOSED |
| GAP-V2-02 Grade Pairing | CLOSED |
| GAP-V2-03 SCR/Consistency | PARTIALLY_CLOSED |
| GAP-V2-04 not_impacted gate | PARTIALLY_CLOSED |
| GAP-V2-05 Unknown boundary | CLOSED |
| DirectoryDto over-MODIFY | NEW_REGRESSION |

## 8. Failure Change Analysis

**Eliminated:** SF-01 (mapper P01), SF-02 (grade pairing P01), ST-03 (instancebase UNKNOWN)

**Improved:** CI-01 (interface stable MODIFY)

**New/Persistent:** InstancebaseDto P04 (stable UNKNOWN), DirectoryDto P12 (2/3 MODIFY), TREAT-001 P03

## 9. Regression Risk Analysis

RR-V2-03 triggered: modification suppression on InstancebaseDto. RR-V2-04 partial: DirectoryDto excessive certainty. Not false improvement from lowering Unknown bar alone — UCR decreased.

## 10. Decision

**LIFT_PARTIAL** — Core systematic gaps closed; over-correction signals require Regression before Release.

## 11. Next Step

`RUN_IMPLEMENTATION_PLANNING_INTERVENTION_V02_REGRESSION_CASE_001`
