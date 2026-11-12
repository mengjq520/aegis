# Implementation Planning v0.3 Research Baseline

**Phase:** STEP 07-A — START_IMPLEMENTATION_PLANNING_INTERVENTION_V03_RESEARCH  
**Date:** 2026-09-21  
**Status:** RESEARCH_STARTED

---

## Purpose

Discover next enhancement directions for `xbrl-implementation-planning` based on v0.2.0 release evidence and real evaluation corpus. **No v0.2 modification.**

---

## Deliverables

| # | Artifact | File |
|---|----------|------|
| 1 | Capability Baseline | `v02-capability-baseline.yaml` |
| 2 | Gap Inventory | `v03-gap-candidate-pool.yaml` (12 gaps) |
| 3 | Research Questions | `v03-research-question.yaml` (10 RQs) |
| 4 | Candidate Intervention List | `v03-intervention-backlog.yaml` (8 candidates) |
| 5 | Validation Strategy | `v03-intervention-backlog.yaml#validation_strategy` |

Supporting:

- `implementation-planning-v03-research-boundary.yaml`
- `v03-failure-mining-report.md`
- `priority-matrix.md`
- `version-boundary.md`

---

## v0.2 Summary (from Release Evidence)

**Supports:** Four-pack upstream → structured implementation-plan.yaml; companion mapper sweep; requirement verification decomposition; bounded bug-fix planning.

**Does not support:** Patch generation; multi-morphology generalization guarantee; complex inherit stable-wrong-free planning; ADD/CONFIGURE SCR stability.

**Assumption:** Upstream frozen and authoritative; conservative unknown preferred; RULE sufficient without Skill.

---

## Top Research Priorities

1. **G05 Unknown Boundary** — InstancebaseDto suppression + DirectoryDto over-certainty
2. **G02 Dependency Reasoning** — multi-layer data_dependency propagation
3. **G03 Generalization** — ADD tasks + multi-cold validation strategy

---

## Integrity

| Check | Result |
|-------|--------|
| v0.2 Runtime Modified | false |
| v0.2 Contract Modified | false |
| v0.2 Skill Modified | false |
| Synthetic Feedback Used | false |

**NEXT:** `RUN_IMPLEMENTATION_PLANNING_INTERVENTION_V03_GAP_DISCOVERY`
