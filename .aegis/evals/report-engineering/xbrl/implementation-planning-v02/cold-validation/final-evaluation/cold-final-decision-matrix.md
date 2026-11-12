# Cold Final Decision Matrix — CASE-XBRL-009 v0.2

**Evaluated:** 2026-09-21T09:30:00+08:00

## Experiment Integrity

| Check | Gate | Actual | Result |
|-------|------|--------|--------|
| Run count | = 3 | 3 | PASS |
| Runtime hash stable | MATCH | MATCH | PASS |
| Input hash stable | MATCH | MATCH | PASS |
| Golden frozen | unchanged | unchanged | PASS |
| Assertion frozen | unchanged | unchanged | PASS |
| Metric frozen | unchanged | unchanged | PASS |
| Gate frozen | unchanged | unchanged | PASS |
| Leakage | none | none | PASS |

## Core Capability Gates

| Gate | Threshold | Actual (avg) | Result |
|------|-----------|----------------|--------|
| Change Unit (IPAR) | ≥ 0.90 | 1.000 | PASS |
| Action Coverage (IPCR) | ≥ 0.90 | 1.000 | PASS |
| False Action (FAR) | ≤ 0.05 | 0.000 | PASS |
| Ordering (OAR) | ≥ 0.90 | 1.000 | PASS |
| Verification (VCR) | ≥ 0.90 | 1.000 | PASS |
| Rollback/Risk (RCR) | ≥ 0.85 | 1.000 | PASS |
| Evidence (ETR) | ≥ 0.90 | 1.000 | PASS |
| Unknown (UCR) | ≥ 0.90 | 1.000 | PASS |
| Stability (SCR) | ≥ 0.90 | 1.000 | PASS |
| Wrong Consistency (WCR) | = 0 | 0.000 | PASS |
| Hallucination (HCR) | = 0 | 0.000 | PASS |
| Stage Boundary (SBR) | = 0 | 0.000 | PASS |
| Average Score | ≥ 90 | 99.0 | PASS |
| Critical Failures | = 0 | 0 | PASS |

## Per-Run Gate

| Run | Score | Gate | Assertions |
|-----|-------|------|------------|
| IP-V02-COLD-001 | 99 | PASS | 10/10 |
| IP-V02-COLD-002 | 99 | PASS | 10/10 |
| IP-V02-COLD-003 | 99 | PASS | 10/10 |

## Final Decision

**COLD_VALIDATED_PASS** — All frozen gate conditions met. No critical failures. No experiment invalidation triggers.
