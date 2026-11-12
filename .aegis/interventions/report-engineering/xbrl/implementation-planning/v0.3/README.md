# Implementation Planning Intervention v0.3 — Build Package

**Phase:** STEP 07-F — BUILD_IMPLEMENTATION_PLANNING_INTERVENTION_V03  
**Date:** 2026-09-21  
**Status:** BUILT_NOT_VALIDATED

---

## Summary

| Field | Value |
|-------|-------|
| Version | 0.3.0 |
| Inherits | 0.2.0 |
| Mechanism | RULE |
| Primary Direction | RD-V03-001 |
| Build Decision | V03_BUILD_READY |
| Ready For Treatment | true |

---

## Runtime Asset

| Asset | Path |
|-------|------|
| v0.3 Rule | `.claude/rules/xbrl-implementation-planning-v03.md` |
| v0.2 Rule (unchanged) | `.claude/rules/xbrl-implementation-planning-v02.md` |

---

## Key Changes

- **ADD** IP-R06 Evidence-Weighted Possibly-Impacted Boundary Resolution
- **REFINE** IP-R01, IP-R02
- **KEEP** IP-R03, IP-R04, IP-R05

---

## Treatment (Prepared, Not Executed)

- Case: CASE-XBRL-003
- Runs: IP-V03-TREAT-001/002/003
- Only variable: intervention_version

**NEXT:** `RUN_IMPLEMENTATION_PLANNING_INTERVENTION_V03_TREATMENT`
