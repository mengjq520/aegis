# Changelog — xbrl-implementation-planning

## [0.2.0] — 2026-09-21

### Added

- Independent Cold Validation on CASE-XBRL-009 (3 runs, score 99)
- RULE-based intervention v0.2 (`.claude/rules/xbrl-implementation-planning-v02.md`)
- Explicit UNKNOWN / VERIFY_ONLY / NO_CHANGE action taxonomy
- Upstream traceability constraints (NO_UNSUPPORTED_DETAIL, NO_INVENTED_DEPENDENCY, NO_FORCED_RESOLUTION)
- Self-check block in implementation-plan output

### Improved

- Implementation Planning Reliability via structured change-unit planning
- Treatment Lift on CASE-XBRL-003: +6.17 average score (LIFT_PARTIAL, 3/5 gaps closed)

### Validated

- Cold Validation: PASS
- Regression (CASE-XBRL-001): PASS (score delta 0)
- Treatment Lift: ACCEPTED (LIFT_PARTIAL)

### Release

- Status: `released`
- Validation: `independent_cold_pass`
- Runtime frozen at hash `daedb124…`

## [0.1.0] — Historical

- Development baseline; preserved in version timeline
- Used as control for regression and lift experiments
