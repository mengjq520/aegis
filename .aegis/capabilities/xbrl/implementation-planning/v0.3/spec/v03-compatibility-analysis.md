# v0.3 Compatibility Analysis

**Analysis ID:** IP-V03-COMPATIBILITY-v1  
**Date:** 2026-09-21

---

## v0.2 Existing Cases — Continued Support

| Case | Role | v0.2 Result | v0.3 Requirement |
|------|------|-------------|------------------|
| CASE-XBRL-001 | Baseline / Regression | score 99 REGRESSION_PASS | **Must remain ≥99, delta 0** |
| CASE-XBRL-002 | Generalization | score 95 SCR 66.7% | No regression; secondary SCR target ≥90% |
| CASE-XBRL-003 | Development / Treatment | LIFT_PARTIAL 89.5 | Primary improvement target |
| CASE-XBRL-009 | Independent Cold (v0.2) | score 99 | v0.2 evidence preserved; v0.3 needs new cold |

---

## Backward Compatibility Guarantees

1. **Input Contract** — 四件套 required inputs unchanged; optional `task_profile_metadata` additive only
2. **Output Schema** — `implementation-plan.schema.yaml` v1.0 unchanged; optional `self_check.possibly_impacted_boundary_review` only
3. **v0.2 Rule Behaviors Preserved:**
   - IP-R03 Mapper companion sweep
   - IP-R04 Requirement verification decomposition
   - IP-R05 not_impacted NO_CHANGE gate
   - IP-R01/R02 (refined, not removed — boundary resolution supersedes ambiguous branches)
4. **Action Taxonomy** — unchanged: MODIFY / ADD / UNKNOWN / VERIFY_ONLY / NO_CHANGE

---

## Breaking Changes

**None by design.** v0.3 is additive enhancement on new version path.

| Area | Change Type |
|------|-------------|
| possibly_impacted decision | Behavior refinement |
| self_check | Optional extension |
| contract constraints | Additive (EVIDENCE_WEIGHTED_BOUNDARY, NO_STABLE_WRONG) |

---

## Version Coexistence

| Version | Status | Use When |
|---------|--------|----------|
| v0.2.0 | RELEASED frozen | Regression control; production until v0.3 release |
| v0.1.0 | development preserved | Historical control |
| v0.3.0 | SPEC → BUILD | TF-03 inherit with possibly_impacted boundary issues |

---

## Incompatibility Risks

| Risk | Mitigation |
|------|------------|
| v0.3 over-corrects v0.2 correct behavior on CASE-001 | Mandatory regression gate |
| Optional self_check field breaks downstream parser | Field optional; schema v1.0 core unchanged |
| Rule refinement breaks Mapper sweep | Explicit preservation in capability delta |
