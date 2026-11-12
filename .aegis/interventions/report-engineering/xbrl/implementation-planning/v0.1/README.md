# Implementation Planning Intervention v0.1

**Intervention ID:** `xbrl-implementation-planning-intervention-v0.1`  
**Version:** 0.1.0  
**Status:** EXPERIMENTAL  
**Source Case:** CASE-XBRL-002 (planning_development_case)  
**Source Stage:** STEP 06-G

## Purpose

Address confirmed CAPABILITY_GAP clusters from Generalization Gap Analysis:

| Cluster | Gap | Rule |
|---------|-----|------|
| GC-01 | possibly_impacted Action Calibration inconsistency | IP-R01 |
| GC-04 | Unknown boundary drift (unknown→verify/add) | IP-R02 |

## Runtime Mechanism

**Selected:** RULE (not Skill)

**Runtime asset:** `.claude/rules/xbrl-implementation-planning-v01.md`

## Treatment Experiment

| Group | Runs | Intervention |
|-------|------|--------------|
| Control | IP-G-001, IP-G-002, IP-G-003 | false |
| Treatment | IP-I-001, IP-I-002, IP-I-003 | true |

## Constraints

- Schema: unchanged
- Eval Spec / Golden / Gate: unchanged
- Control runs: not modified
- Scoring: deferred to STEP 06-I Lift Evaluator

## Artifacts

- `intervention-spec.yaml`
- `gap-to-intervention-traceability.yaml`
- `runtime-mechanism-decision.yaml`
- `regression-risk-analysis.yaml`
- `intervention-manifest.yaml`
- `intervention-freeze-manifest.yaml` (case experiment dir)
