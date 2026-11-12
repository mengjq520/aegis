# Planning v0.2 Cold Reselection Ranking — STEP 06-U2

**Evaluated:** 2026-09-21T08:58:00+08:00  
**Policy:** `case-selection-policy-v02.yaml` (frozen, unmodified)  
**Gate:** Total ≥ 85, all sub-gates PASS

## Ranking Formula (Frozen)

| Dimension | Max |
|-----------|-----|
| A — Reality | 20 |
| B — Planning Independence | 20 |
| C — Golden Reliability | 20 |
| D — Temporal Reconstructability | 15 |
| E — Input Completeness | 10 |
| F — Representativeness | 10 |
| G — Evaluability | 5 |
| **TOTAL** | **100** |

## Tie Break Rule (Frozen)

1. Higher Total Score  
2. candidate_id dictionary order (ascending)  
3. deterministic_random seed = `Aegis-XBRL-Planning-V02-Cold-001`

## Ranked Eligible Candidates

| Rank | Case ID | A | B | C | D | E | F | G | **Total** | Gate |
|------|---------|---|---|---|---|---|---|---|-----------|------|
| 1 | **CASE-XBRL-009** | 20 | 20 | 18 | 15 | 7 | 9 | 5 | **94** | PASS |
| 2 | CASE-XBRL-011 | 20 | 20 | 16 | 15 | 8 | 9 | 5 | 93 | PASS |
| 3 | CASE-XBRL-004 | 20 | 20 | 16 | 15 | 8 | 8 | 5 | 92 | PASS |
| 3 | CASE-XBRL-006 | 20 | 20 | 16 | 15 | 7 | 9 | 5 | 92 | PASS |
| 3 | CASE-XBRL-007 | 20 | 20 | 16 | 15 | 8 | 8 | 5 | 92 | PASS |
| 6 | CASE-XBRL-010 | 20 | 20 | 16 | 15 | 7 | 8 | 5 | 91 | PASS |
| 7 | CASE-XBRL-008 | 20 | 20 | 16 | 15 | 7 | 7 | 4 | 89 | PASS |
| 8 | CASE-XBRL-005 | 20 | 20 | 16 | 15 | 7 | 6 | 4 | 88 | PASS |

## Legacy Pool (Not Ranked — INELIGIBLE)

| Pool Ref | Prior Score | Gate |
|----------|-------------|------|
| PCAND-V02-005 | 77 | FAIL (< 85) |
| PCAND-V02-008 | 76 | FAIL |
| PCAND-V02-002 | 75 | FAIL |
| PCAND-V02-003 | 73 | FAIL |
| PCAND-V02-004 | 73 | FAIL |
| PCAND-V02-006 | 73 | FAIL |
| PCAND-V02-007 | 69 | FAIL (also temporal PARTIAL) |

## Scoring Notes (Evidence-Based, No Answer Viewed)

### CASE-XBRL-009 (Selected)

- **C=18:** STRONG accepted result evidence; commit references regression test scope
- **F=9:** Core calculation engine fix — highly representative XBRL report engineering
- **G=5:** unit_test verification scope known from semantic fingerprint
- **E=7:** All upstream RECONSTRUCTABLE; none yet accepted/frozen

### CASE-XBRL-011 (Rank 2)

- **C=16:** MEDIUM acceptance evidence
- **F=9:** Validation rule addition — representative
- Score 93; loses to 009 on Total Score (94 > 93), tie-break not invoked

## Selection

| Field | Value |
|-------|-------|
| Selected Case | CASE-XBRL-009 |
| Selection Score | 94 |
| Ranking Position | 1 |
| Tie Break Used | false |
| Task | T202607210624 |
| Summary | 数据集入参替换逻辑修复（ISETFLINKED 前缀误替换） |
