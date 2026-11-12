# Implementation Planning v0.3 — Gap Discovery

**Phase:** STEP 07-B — RUN_IMPLEMENTATION_PLANNING_INTERVENTION_V03_GAP_DISCOVERY  
**Date:** 2026-09-21  
**Status:** DIRECTION_SELECTED

---

## Context

| Field | Value |
|-------|-------|
| Current Release | v0.2.0 (RELEASED) |
| Research Version | v0.3 |
| Prior Phase | STEP 07-A RESEARCH_STARTED |

---

## v0.2 Validated Capability (Baseline)

- **Mechanism:** RULE — `.claude/rules/xbrl-implementation-planning-v02.md`
- **Validation:** Cold PASS (CASE-009) + Regression PASS (CASE-001) + Lift PARTIAL (CASE-003)
- **Strong zone:** TF-01 bounded bug-fix / logic fix
- **Weak zone:** TF-03 inherit + possibly_impacted boundary

---

## Deliverables

| File | Purpose |
|------|---------|
| `v03-gap-discovery-candidate-pool.yaml` | Gap inventory with authenticity checks |
| `v03-failure-mining-report.md` | Failure patterns from v0.2 validation |
| `v03-success-boundary-analysis.md` | When v0.2 is stable |
| `v03-failure-boundary-analysis.md` | When v0.2 fails |
| `v03-capability-coverage-matrix.md` | Scenario × support × gap |
| `v03-gap-priority-matrix.yaml` | Business-driven priority scores |
| `v03-research-question.yaml` | 10 research questions (no solutions) |
| `v03-gap-lifecycle.yaml` | All gaps DISCOVERED |
| `v03-research-backlog.yaml` | Research items for 07-C |

---

## Gap Discovery Summary

| Metric | Count |
|--------|-------|
| Gap Candidates | 11 |
| Validated Capability Gaps | 10 |
| Case-Specific Excluded | 3 |
| Research Questions | 10 |
| Research Backlog Items | 11 |

### Top 3 Priority Gaps

1. **GAP-V03-D01** (G05) — Modification suppression on possibly_impacted
2. **GAP-V03-D02** (G05) — Excessive certainty on ambiguous DTO
3. **GAP-V03-D06** (G02) — Multi-layer dependency propagation

### Task Families Sampled

- **TF-01:** Element Logic Fix / Production Bug Fix
- **TF-02:** Report Template Element Addition
- **TF-03:** Multi-layer Inherit Workflow Feature

---

## Integrity

| Check | Result |
|-------|--------|
| v0.2 Runtime Modified | false |
| v0.2 Contract Modified | false |
| v0.2 Skill Modified | false |
| Synthetic Gap Used | false |
| Research Boundary | VALID |

### Gap Evaluation (STEP 07-C)

| Metric | Count |
|--------|-------|
| VALIDATED_GAP | 8 |
| POTENTIAL_GAP | 3 |
| Research Candidates | 8 |

See `gap-evaluation/` for full evaluation artifacts.

### Direction Selection (STEP 07-D)

| Role | Direction | Score |
|------|-----------|-------|
| **Primary** | RD-V03-001 Possibly Impacted Action Boundary Stabilization | 97 |
| Secondary | RD-V03-002 Multi-Layer Dependency Propagation | 84 |
| Secondary | RD-V03-003 ADD Task Morphology Generalization | 83 |

See `direction-selection/` for full artifacts.

**NEXT:** `SPEC_IMPLEMENTATION_PLANNING_INTERVENTION_V03`
