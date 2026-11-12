# Cold Run Consistency Report — CASE-XBRL-009 v0.2

**Generated:** 2026-09-21T09:30:00+08:00

## Runtime Consistency

| Run | runtime_hash | Match |
|-----|--------------|-------|
| IP-V02-COLD-001 | `daedb124...` | ✓ |
| IP-V02-COLD-002 | `daedb124...` | ✓ |
| IP-V02-COLD-003 | `daedb124...` | ✓ |

**Runtime Consistency:** PASS

## Input Consistency

| Run | input_package_hash | Match |
|-----|-------------------|-------|
| IP-V02-COLD-001 | `f83fa17b...` | ✓ |
| IP-V02-COLD-002 | `f83fa17b...` | ✓ |
| IP-V02-COLD-003 | `f83fa17b...` | ✓ |

**Input Consistency:** PASS

## Schema & Prompt Consistency

| Asset | Hash | Consistent |
|-------|------|------------|
| schema | `77c1174c...` | ✓ |
| prompt (v0.2 RULE) | `daedb124...` | ✓ |

## Plan Semantic Consistency

| Metric | Value |
|--------|-------|
| change_unit_count | 7 (all runs) |
| modify_count | 3 |
| add_count | 1 |
| verify_only_count | 1 |
| no_change_count | 1 |
| unknown_count | 1 |
| action_type_match | 100% |
| SCR | 1.000 |

**Note:** output_hash 因 run_id 嵌入而不同；语义内容（change_units/actions/ordering）三 Run 完全一致。

## Leakage Check

| Check | Result |
|-------|--------|
| golden_not_loaded (runner) | PASS |
| assertions_not_loaded (runner) | PASS |
| final_implementation_not_loaded (runner) | PASS |
| cross_run_visibility | PASS |

**Leakage Check:** PASS
