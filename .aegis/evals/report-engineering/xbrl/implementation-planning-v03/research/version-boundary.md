# Version Boundary — v0.2 vs v0.3

**Document ID:** IP-V03-VERSION-BOUNDARY-v1  
**Date:** 2026-09-21

---

## v0.2.0 — Validated Capability (RELEASED)

| Attribute | Value |
|-----------|-------|
| Status | `released` |
| Validation | Independent Cold Validation PASS (CASE-XBRL-009) |
| Mechanism | RULE — `.claude/rules/xbrl-implementation-planning-v02.md` |
| Release Package | `.aegis/capabilities/xbrl/implementation-planning/v0.2.0/` |
| Modification Policy | **Immutable** — any change requires NEW VERSION |

### v0.2 Scope of Validity

- Complete upstream four-pack frozen
- Bounded MODIFY/bug-fix tasks (proven on CASE-009)
- Regression-safe on CASE-001 baseline
- Partial improvement on CASE-003 inherit (LIFT_PARTIAL)

### v0.2 Known Gaps (Research Input, Not Hotfix Targets)

- Unknown boundary dual failure (suppression + excessive certainty)
- ADD/CONFIGURE generalization (CASE-002 SCR)
- Single cold case generalization limit
- Stable-wrong risk post over-correction fix

---

## v0.3 — Research Candidate (NOT RELEASED)

| Attribute | Value |
|-----------|-------|
| Status | `research` |
| Phase | STEP 07-A Research Started |
| Output | Research Baseline only |
| Runtime | **Does not exist yet** |
| Modification of v0.2 | **Forbidden** |

### v0.3 Research Scope

- Discover enhancement directions from real eval evidence
- Formulate research questions without designing rules
- Prioritize by business value (inherit delivery, ADD tasks, stable-wrong elimination)
- Define validation strategy for future v0.3 spec/build cycle

### v0.3 Exit Criteria (Future)

1. Gap Discovery complete with prioritized clusters
2. Intervention v0.3 Spec drafted (separate version)
3. Treatment + Regression + Generalization + Multi-Cold pass
4. Release as v0.3.0 (new package, new hashes)

---

## Boundary Rules

```
v0.2 (frozen) ──research reads──▶ v0.3 Research
                                      │
                                      ▼
                               Gap Discovery (07-B+)
                                      │
                                      ▼
                               v0.3 Spec/Build (future)
                                      │
                                      ▼
                               v0.3.0 Release (future)
```

- **Never** patch v0.2 Rule/Contract/Skill for v0.3 research findings
- **Never** use cold case golden to train v0.3 capability during research
- v0.1.0 remains preserved as development control baseline
