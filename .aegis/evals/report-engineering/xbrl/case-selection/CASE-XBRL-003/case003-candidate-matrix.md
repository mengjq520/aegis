# CASE-XBRL-003 Candidate Matrix

> Scored per frozen `case-selection-policy.yaml` v1.0 | 未读取最终 Patch 文件内容

| Candidate | Real | Independent | Golden Reliable | Temporal Cutoff | Input Complete | Contamination | Complexity | Representative | Evaluable | Score | Eligible | Exclusion Reason |
|-----------|------|-------------|-----------------|-----------------|----------------|---------------|------------|----------------|-----------|-------|----------|------------------|
| CAND-001 T202608312679-2 | ✅ | ✅ | ✅ 16/20 | ✅ CLEAR | ✅ 7/10 | CLEAN | MEDIUM_HIGH | ✅ 9/10 | ✅ 5/5 | **91** | **YES** | — |
| CAND-002 T202608240953-1 | ✅ | ✅ | ⚠️ 14/20 | ✅ | ⚠️ 6/10 | CLEAN | MEDIUM_HIGH | ⚠️ 7/10 | ⚠️ 3/5 | 77 | NO | Score<85; mapping weak; cross-module |
| CAND-003 T202608261170-1 | ✅ | ✅ | ⚠️ 12/20 | ✅ | ⚠️ 6/10 | CLEAN | MEDIUM | ⚠️ 6/10 | ⚠️ 3/5 | 74 | NO | Score<85; Word format, mapping weak |
| CAND-004 T202608310960-1 | ✅ | ✅ | ⚠️ 13/20 | ✅ | ⚠️ 5/10 | CLEAN | MEDIUM | ⚠️ 6/10 | ⚠️ 4/5 | 74 | NO | Score<85; scope thin |
| CAND-005 T202608240872-1 | ✅ | ✅ | ✅ 15/20 | ✅ | ⚠️ 6/10 | CLEAN | MEDIUM | ⚠️ 7/10 | ⚠️ 4/5 | 78 | NO | Score<85; preview overlap with CASE-002 theme |
| CAND-006 T202608312127-1 | ✅ | ✅ | ⚠️ 13/20 | ✅ | ⚠️ 5/10 | CLEAN | MEDIUM | ⚠️ 6/10 | ⚠️ 4/5 | 73 | NO | Score<85; validation-only focus |
| CAND-007 T202608133494-5 | ✅ | ✅ | ⚠️ 12/20 | ⚠️ PARTIAL | ⚠️ 5/10 | CLEAN | MEDIUM_HIGH | ⚠️ 7/10 | ⚠️ 3/5 | 72 | NO | Score<85; baseline isolation unclear |
| CAND-008 T202609073928-1 | ✅ | ✅ | ⚠️ 14/20 | ✅ | ✅ 7/10 | CLEAN | LOW | ⚠️ 5/10 | ✅ 5/5 | 76 | NO | Score<85; complexity LOW (1 element, 5 lines) |

## Score Breakdown — Winner CAND-001

| Dimension | Score | Max |
|-----------|-------|-----|
| A Reality | 20 | 20 |
| B Independence | 20 | 20 |
| C Golden Reliability | 16 | 20 |
| D Temporal Reconstructability | 14 | 15 |
| E Input Completeness | 7 | 10 |
| F Representativeness | 9 | 10 |
| G Evaluability | 5 | 5 |
| **Total** | **91** | **100** |

## New Capability Coverage (CAND-001 preview — no Golden built)

- Instance inherit workflow (`InstanceInheritService`)
- Tuple-level chapter inherit (tuplePid=6843)
- Control dependency on instance creation chain
- Multi-hop: DTO param → Service → Atom → instance detail
- 与 CASE-001 MODIFY / CASE-002 ADD 均不同的问题族
