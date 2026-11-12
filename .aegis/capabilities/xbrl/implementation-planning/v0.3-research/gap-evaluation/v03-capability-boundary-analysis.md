# v0.3 Capability Boundary Analysis

**Document ID:** IP-V03-CAPABILITY-BOUNDARY-v1  
**Date:** 2026-09-21  
**Phase:** Gap Evaluation

---

## Implementation Planning Capability Scope

**In scope:** Transform frozen upstream artifacts (Requirement, Diff, Mapping, Impact) into structured `implementation-plan.yaml` with traceable change units, action decisions, ordering, verification, and self-check.

---

## Belongs to Implementation Planning (Validated Gaps)

| Gap | Problem Domain | Why In Scope |
|-----|----------------|--------------|
| D01/D02 G05 | Action decision on possibly_impacted | Core planning judgment |
| D03 G06 | Verification CU on not_impacted | Planning output action taxonomy |
| D04 G03 | ADD vs MODIFY task morphology | Planning decision path |
| D05 G03 | Validation coverage strategy | Capability maturity for planning |
| D06 G02 | Dependency chain action propagation | Planning decomposition logic |
| D07 G07 | Large change decomposition/ordering | Planning structure output |
| D09 G10 | Eval metric calibration | Planning capability evaluation |

---

## Partially In Scope (Potential — Boundary Unclear)

| Gap | Issue | Boundary Question |
|-----|-------|-------------------|
| D08 G02 | Verification decomposition generalization | v0.2 closed — may be solved; needs cross-case proof |
| D10 G08 | Upstream granularity negotiation | Shared with upstream stage capabilities |
| D11 G09 | Knowledge pattern library | Capability delivery mechanism, not planning logic per se |

---

## NOT Implementation Planning (Excluded)

| Item | Classification | Reason |
|------|----------------|--------|
| CS-V03-001 | CASE_SPECIFIC | Evaluator golden design |
| CS-V03-002 | CASE_SPECIFIC | Evaluator artifact inconsistency |
| CS-V03-003 | CASE_SPECIFIC | Single case golden merge policy |
| Upstream data quality errors | OUT_OF_SCOPE | Requirement/Diff/Mapping/Impact stage responsibility |
| Runtime environment failures | OUT_OF_SCOPE | Infrastructure |
| Manual developer errors post-plan | OUT_OF_SCOPE | Implementation stage |

---

## Cross-System Applicability (Evaluation Only)

| Gap Cluster | XBRL | Valuation | Clearing | Inv. Supervision |
|-------------|------|-----------|----------|------------------|
| Unknown Boundary (G05) | HIGH | MED | LOW | LOW |
| Dependency Reasoning (G02) | HIGH | MED | MED | LOW |
| ADD Morphology (G03) | HIGH | LOW | LOW | MED |
| Evaluation Gap (G10) | HIGH | HIGH | HIGH | HIGH |

**Note:** Current validation remains XBRL-primary; cross-system value is directional only.

---

## Boundary Statement

> Implementation Planning v0.3 research should focus on **action decision accuracy**, **dependency propagation**, **task morphology handling**, and **decomposition stability** — not upstream artifact generation, not code implementation, not evaluator golden design.
