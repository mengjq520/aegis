# Planning v0.2 Cold Validation Candidate Matrix — STEP 06-U

**Policy:** IP-V02-COLD-SELECTION-POLICY-v1.0 (frozen 2026-09-20T17:20:00+08:00, before answer review)  
**Gate:** Total ≥ 85 · Reality PASS · Planning Independence PASS · v0.2 Design Independence PASS · Contamination CLEAN · Golden ≥ MEDIUM · Temporal CLEAR

| Candidate | Real | Plan Indep | v0.2 Indep | Golden | Temporal | Input | Repr | Eval | Contam | Score | Eligible | Exclusion |
|-----------|------|------------|------------|--------|----------|-------|------|------|--------|-------|----------|-----------|
| PCAND-V02-001 CASE-XBRL-003 | ✅ | ❌ | ❌ | HIGH | ✅ | 8/10 | 9/10 | 5/5 | CONTAM | — | NO | v0.2 development case |
| PCAND-V02-002 T202608240953-1 | ✅ | ✅ | ✅ | MED | ✅ | 6/10 | 7/10 | 3/5 | CLEAN | 75 | NO | Score<85 |
| PCAND-V02-003 T202608261170-1 | ✅ | ✅ | ✅ | MED | ✅ | 6/10 | 6/10 | 3/5 | CLEAN | 73 | NO | Score<85 |
| PCAND-V02-004 T202608310960-1 | ✅ | ✅ | ✅ | MED | ✅ | 5/10 | 6/10 | 4/5 | CLEAN | 73 | NO | Score<85 |
| PCAND-V02-005 T202608240872-1 | ✅ | ✅ | ✅ | MED | ✅ | 6/10 | 7/10 | 4/5 | CLEAN | **77** | NO | Score<85 |
| PCAND-V02-006 T202608312127-1 | ✅ | ✅ | ✅ | MED | ✅ | 5/10 | 6/10 | 4/5 | CLEAN | 73 | NO | Score<85 |
| PCAND-V02-007 T202608133494-5 | ✅ | ✅ | ✅ | LOW | ⚠️ | 5/10 | 7/10 | 3/5 | CLEAN | 69 | NO | Score<85 |
| PCAND-V02-008 T202609073928-1 | ✅ | ✅ | ✅ | MED | ✅ | 7/10 | 5/10 | 5/5 | CLEAN | 76 | NO | Score<85 |

## Score Breakdown (Highest — Not Eligible)

**PCAND-V02-005:** A=20 + B=20 + C=15 + D=15 + E=6 + F=7 + G=4 = **77**

## Eligible Count

**0** eligible. Highest CLEAN candidate PCAND-V02-005 score 77 < Frozen Gate 85. Tie-break not invoked.

## Excluded Registry Cases (Not in Matrix Scoring)

| Case | Reason |
|------|--------|
| CASE-XBRL-001 | v0.2 Regression Case |
| CASE-XBRL-002 | Planning Development Case |
| CASE-XBRL-003 | v0.1 Cold → v0.2 Development Case |
